"""
各维度 0–100 分：从各分析师返回的 payload 推导，供组合经理加权与研报展示共用。
综合分唯一算法见 ``calculate_composite_score``（``agent.py``）。

新增（2026-03-21）：
- ``cross_ref_bull_bear``：多空对账，对每个多头催化剂引用空头反驳，输出调整后成功概率。
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


def _safe_float(x: Any, default: float = 50.0) -> float:
    try:
        if x is None:
            return default
        return float(x)
    except (TypeError, ValueError):
        return default


def technical_dimension_score(technical_data: Optional[Dict[str, Any]]) -> float:
    """技术面：与历史 generator 启发式一致（均线/MACD/RSI14）。"""
    if not technical_data or not technical_data.get("success"):
        return 50.0
    d = technical_data.get("data", {}) or {}
    ma_arr = str(d.get("ma排列", ""))
    msig = str((d.get("macd") or {}).get("signal", ""))
    rsi14 = (d.get("rsi") or {}).get("rsi14")
    s = 50.0
    if "多头" in ma_arr:
        s += 15
    elif "空头" in ma_arr:
        s -= 15
    if "金叉" in msig:
        s += 10
    elif "死叉" in msig:
        s -= 10
    try:
        r = float(rsi14)
        if r < 30:
            s += 10
        elif r > 70:
            s -= 5
    except (TypeError, ValueError):
        pass
    return round(max(0, min(100, s)), 1)


def collect_dimension_scores(
    fundamental_data: Optional[Dict[str, Any]] = None,
    technical_data: Optional[Dict[str, Any]] = None,
    sentiment_data: Optional[Dict[str, Any]] = None,
    news_data: Optional[Dict[str, Any]] = None,
    bullish_data: Optional[Dict[str, Any]] = None,
    bearish_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, float]:
    """
    返回与 ``calculate_composite_score`` 参数名一致的六个 float（0–100）。

    - 基本面：``fundamental_score_result`` pipeline（与单独跑财务分一致）
    - 技术面：``technical_dimension_score``
    - 情绪：``sentiment_temperature``
    - 新闻：``data.sentiment_analysis.avg_score``，缺省则用顶层 ``signal_confidence``
    - 多头/空头：各研究员输出的 ``bullish_score`` / ``bearish_score``
    """
    fs = 50.0
    if fundamental_data and fundamental_data.get("success"):
        from agents.fundamental_analyst.financial_score import fundamental_score_result

        fs, _, _ = fundamental_score_result(fundamental_data)

    ts = technical_dimension_score(technical_data)

    sent = 50.0
    if sentiment_data and sentiment_data.get("success"):
        sent = _safe_float(sentiment_data.get("sentiment_temperature"), 50)

    ns = 50.0
    if news_data and news_data.get("success"):
        sa = (news_data.get("data") or {}).get("sentiment_analysis") or {}
        if sa.get("avg_score") is not None:
            ns = _safe_float(sa.get("avg_score"), 50)
        else:
            ns = _safe_float(news_data.get("signal_confidence"), 50)

    bull = _safe_float(bullish_data.get("bullish_score", 50) if bullish_data else None, 50)
    bear = _safe_float(bearish_data.get("bearish_score", 50) if bearish_data else None, 50)

    return {
        "fundamental_score": fs,
        "technical_score": ts,
        "sentiment_score": sent,
        "news_score": ns,
        "bullish_score": bull,
        "bearish_score": bear,
    }


# ---------------------------------------------------------------------------
# 多空对账 (2026-03-21)
# ---------------------------------------------------------------------------

# 关键词匹配规则：多头催化剂关键词 → 空头反驳关键词（双向关联）
# 格式：(catalyst_kw, [counter_kw_1, counter_kw_2, ...])
_CATALYST_COUNTER_MAP: List[Tuple[str, List[str]]] = [
    ("pe", ["pe", "估值", "peg", "市盈率"]),
    ("peg", ["peg", "pe", "估值", "市盈率"]),
    ("业绩", ["业绩", "利润", "盈利", "增速", "兑现"]),
    ("增长", ["增长", "增速", "业绩", "盈利", "放缓", "不及"]),
    ("超预期", ["超预期", "业绩", "预期", "miss", "低于", "不达"]),
    ("技术面", ["技术", "趋势", "均线", "macd", "rsi", "超卖", "钝化"]),
    ("超卖", ["技术", "趋势", "均线", "macd", "rsi", "钝化", "弱势"]),
    ("情绪", ["情绪", "讨论", "过热", "拥挤", "踩踏"]),
    ("分红", ["分红", "股息", "现金流"]),
    ("现金流", ["现金流", "ocf", "经营", "回款", "盈利质量"]),
    ("护城河", ["护城河", "竞争", "壁垒", "份额", "替代"]),
    ("龙头", ["护城河", "竞争", "壁垒", "份额", "替代", "行业"]),
    ("订单", ["订单", "合同", "执行", "落地"]),
    ("产品", ["产品", "研发", "上市", "推出", "竞争"]),
    ("政策", ["政策", "监管", "行业", "扶持", "支持"]),
    ("回购", ["回购", "增持", "股东"]),
    ("增持", ["增持", "回购", "股东"]),
]


def _score_to_bear_prob(score: float) -> float:
    """将空头评分（0-100）转为"空头成立的概率"（0-100）。"""
    return max(0, min(100, score))


def _keyword_match(text_a: str, text_b: str) -> bool:
    """判断 text_a 和 text_b 是否含有共同关键词（宽松匹配）。"""
    text_a = text_a.lower()
    text_b = text_b.lower()
    # 提取英文单词和中文词（2-4字）
    tokens_a = set(re.findall(r"[a-z]+", text_a))
    tokens_b = set(re.findall(r"[a-z]+", text_b))
    chinese_words = re.findall(r"[\u4e00-\u9fff]{2,4}", text_a)
    for w in chinese_words:
        if w in text_b:
            return True
    return bool(tokens_a & tokens_b)


def _find_counter_for_catalyst(
    catalyst_event: str,
    counter_bull_arguments: List[Dict],
) -> Optional[Dict]:
    """
    从空头的反驳列表中，找出与某个催化剂最相关的反驳。
    用关键词匹配。
    """
    best = None
    best_score = 0
    for counter in (counter_bull_arguments or []):
        claim = str(counter.get("bull_claim", ""))
        if _keyword_match(catalyst_event, claim):
            score = len(re.findall(r"[\u4e00-\u9fff]{2,4}", catalyst_event + claim))
            if score > best_score:
                best_score = score
                best = counter
    return best


def cross_ref_bull_bear(
    bullish_data: Optional[Dict[str, Any]] = None,
    bearish_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    多空对账：引用空头反驳，评估每个多头催化剂的"实际成功率"。

    逻辑：
    1. 遍历每个多头催化剂 event
    2. 用关键词匹配空头的 counter_bull_arguments 中相关的反驳
    3. 综合：多头原始概率 × (100 - 空头反驳可信度) → 调整后成功率
    4. 所有催化剂加权平均 → 综合多头置信度

    Returns:
        {
            "has_cross_ref": True/False,
            "catalyst_refs": [
                {
                    "catalyst": "技术面反弹",
                    "bull_probability": 70,
                    "bear_counter": "弱势股可以长期超卖，技术指标在单边趋势中易钝化",
                    "adjusted_probability": 52,   # 调整后成功率
                    "adjustment_note": "空头反驳：技术超卖不等于反弹，多头信号易钝化",
                },
                ...
            ],
            "overall_bull_confidence": 62.3,     # 综合多头置信度（加权平均）
            "bear_counter_stats": {
                "total_count": 3,
                "matched_count": 2,
                "unmatched_count": 1,
            },
            "bear_key_points": ["PE偏高（35x）", "空头排列", "情绪偏热"],
            "bull_key_points": ["催化剂A（年化PE21x）", "RSI严重超卖", "OCF良好"],
        }
    """
    if not bullish_data or not bearish_data:
        return {"has_cross_ref": False, "reason": "数据不足"}

    catalysts: List[Dict] = bullish_data.get("catalysts") or []
    counter_bull: List[Dict] = bearish_data.get("counter_bull_arguments") or []

    if not catalysts:
        return {"has_cross_ref": False, "reason": "无催化剂数据"}

    bear_score = _safe_float(bearish_data.get("bearish_score"), 50)
    bear_prob = _score_to_bear_prob(bear_score)

    catalyst_refs: List[Dict] = []
    total_bull_weight = 0.0
    weighted_adj_prob = 0.0

    for cat in catalysts:
        event = str(cat.get("event", ""))
        bull_prob = float(cat.get("probability", 50))
        weight = bull_prob  # 原始概率越高权重越大

        matched_counter = _find_counter_for_catalyst(event, counter_bull)

        if matched_counter:
            bear_counter_text = str(matched_counter.get("bear_counter", ""))
            # 空头反驳可信度：综合 bear_prob 和具体性
            # 反驳越具体（文本越长），越有说服力，上限 100
            specificity = min(100, len(bear_counter_text) * 2)
            counter_conviction = (bear_prob + specificity) / 2.0

            # 调整后成功率 = 原始概率 × 空头反驳打折系数
            discount = max(0.2, 1.0 - counter_conviction / 150.0)
            adjusted_prob = round(bull_prob * discount, 1)
            adjustment_note = f"空头反驳：{bear_counter_text[:60]}"
        else:
            adjusted_prob = round(bull_prob, 1)
            bear_counter_text = ""
            adjustment_note = "无直接反驳（多头催化剂暂未被空头针对）"

        catalyst_refs.append({
            "catalyst": event,
            "bull_probability": bull_prob,
            "bear_counter": bear_counter_text[:100] if bear_counter_text else None,
            "adjusted_probability": adjusted_prob,
            "adjustment_note": adjustment_note,
        })

        total_bull_weight += weight
        weighted_adj_prob += adjusted_prob * weight

    # 摘取多头/空头核心观点（各取前3条）
    bull_key_points = []
    for c in (bullish_data.get("catalysts") or [])[:3]:
        bull_key_points.append(str(c.get("event", "")))
    for u in (bullish_data.get("underappreciated_positive") or [])[:2]:
        bull_key_points.append(str(u))

    bear_key_points = []
    for r in (bearish_data.get("key_risks") or [])[:3]:
        bear_key_points.append(str(r.get("risk", ""))[:60])

    matched_count = sum(1 for c in catalyst_refs if c["bear_counter"])
    overall_bull_confidence = (
        round(weighted_adj_prob / total_bull_weight, 1)
        if total_bull_weight > 0
        else round(bull_prob, 1) if catalyst_refs else 50.0
    )

    return {
        "has_cross_ref": True,
        "catalyst_refs": catalyst_refs,
        "overall_bull_confidence": overall_bull_confidence,
        "bear_counter_stats": {
            "total_count": len(counter_bull),
            "matched_count": matched_count,
            "unmatched_count": len(counter_bull) - matched_count,
        },
        "bear_key_points": bear_key_points,
        "bull_key_points": bull_key_points[:5],
    }
