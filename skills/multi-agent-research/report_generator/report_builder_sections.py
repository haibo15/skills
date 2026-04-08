"""
研报章节与展示用 Markdown 片段：业绩预告、多空风险、情绪条、评分条等。
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from .helpers import safe


def build_forecast_section(forecast_info: Optional[Dict[str, Any]]) -> str:
    """构建业绩预告 markdown 文本"""
    if not forecast_info or not forecast_info.get("has_forecast"):
        return ""

    f = forecast_info
    signal_map = {
        "positive": "✅ 正面预告",
        "negative": "⚠️ 负面预告",
        "neutral": "— 中性预告",
    }
    signal_label = signal_map.get(f.get("type_signal", ""), "—")
    last_np = f.get("last_net_profit")
    last_str = f"{last_np:.2f}亿" if last_np is not None else "—"

    return f"""### 业绩预告

| 项目 | 内容 |
|------|------|
| **报告期** | {safe(f.get("period"))} |
| **公告日期** | {safe(f.get("ann_date"))} |
| **预告类型** | {safe(f.get("type"))}（{signal_label}） |
| **净利润预告** | {safe(f.get("np_range"))}（去年同期: {last_str}） |

**变动原因：** {safe(f.get("reason"))}"""


def build_core_risks_text(bear: Optional[Dict]) -> str:
    """核心风险文本（模板 core_risks_text）"""
    _risks = bear.get("key_risks", []) if bear else []
    _risk_items = []
    for _r in (_risks[:5] if _risks else []):
        ew_signals = _r.get("early_warning_signals", ["无"])
        ew_text = ew_signals[0] if ew_signals else "无"
        _risk_items.append(
            f"- **{safe(_r.get('risk'), '未知风险')}**"
            f" — 概率：{safe(_r.get('probability'), '?')}%"
            f" | 影响：{safe(_r.get('impact'), '?')}%"
            f" | 信号：{ew_text}"
        )
    return "\n".join(_risk_items) if _risk_items else "暂无明确风险记录。"


def build_catalysts_text(bull: Optional[Dict]) -> str:
    """多头催化剂文本"""
    _cats = bull.get("catalysts", []) if bull else []
    _cats_items = []
    for _i, _c in enumerate(_cats[:5], 1):
        _cats_items.append(
            f"{_i}. **{safe(_c.get('event'), '事件')}**"
            f" — 概率：{safe(_c.get('probability'), '?')}%"
            f" | 潜在涨幅：{safe(_c.get('potential_impact'), '?')}"
        )
    return "\n".join(_cats_items) if _cats_items else "暂无明确催化剂记录。"


def build_dimension_statuses(
    fs: float,
    ts_s: float,
    sent_s: float,
    news_s: float,
    zt: Any,
    dt: Any,
    rlvl: Any,
    rlvl_cn: str,
) -> Dict[str, str]:
    """各维度状态文案（zt/dt 已废弃，保留参数以兼容旧调用）"""
    return {
        "fs_status": "✅ 良好" if fs >= 70 else ("❌ 偏差" if fs < 50 else "⚠️ 一般"),
        "ts_status": "✅ 偏多" if ts_s >= 65 else ("❌ 偏空" if ts_s <= 35 else "⚠️ 中性"),
        "sent_status": "🔥 过热" if sent_s > 65 else ("🧊 冷淡" if sent_s < 40 else "➡️ 中性"),
        "news_status": "📰 偏多" if news_s >= 60 else ("📉 偏空" if news_s <= 40 else "➡️ 中性"),
        "zt_eval": "—",
        "dt_eval": "—",
    }


def build_sentiment_display(
    sent: Optional[Dict[str, Any]],
    sent_s: float,
) -> Tuple[str, str, str, str]:
    """
    情绪面展示：Tavily + 雪球（与旧版 300596 研报一致），不再使用涨跌停家数。

    Returns:
        data_line: 「**数据来源：** …」一行
        table_summary: 综合决策表「核心结论」短句
        temp_line: 「**情绪温度：** …」一行（含中文标签）
        footer_en: 「情绪面评分：…」后的英文短句
    """
    stemp = safe(sent.get("sentiment_temperature", sent_s) if sent else sent_s, sent_s)
    label_zh = (sent.get("sentiment_label") if sent else None) or "中性"

    if not sent:
        return (
            "**数据来源：** —",
            "无情绪数据",
            f"**情绪温度：** {stemp}/100（{label_zh}）",
            f"No sentiment payload ({stemp}/100).",
        )

    data = sent.get("data") or {}
    soc = data.get("social_sentiment") or {}
    xq = data.get("xueqiu_sentiment") or {}

    tv_n = int(soc.get("item_count") or 0)
    tv_p = int(soc.get("positive_count") or 0)
    tv_neg = int(soc.get("negative_count") or 0)
    tv_neu = int(soc.get("neutral_count") or 0)
    soc_src = (soc.get("source") or "").lower()

    if tv_n > 0:
        detail = f"{tv_n}篇/{tv_p}正/{tv_neg}负/{tv_neu}中"
        if soc_src in ("minimax_mcp", "minimax_web_search", "minimax_web"):
            tv_part = f"MiniMax联网（{detail}）"
        elif soc_src == "tavily":
            tv_part = f"Tavily 新闻（{detail}）"
        else:
            tv_part = f"联网舆情（{detail}）"
    else:
        if soc_src in ("minimax_mcp", "minimax_web_search", "minimax_web"):
            tv_part = "MiniMax联网无有效条目"
        elif soc_src == "tavily":
            tv_part = "Tavily 无有效条目"
        elif soc_src == "none":
            tv_part = "联网舆情未获取"
        else:
            tv_part = "联网无有效条目"

    xq_temp = xq.get("sentiment_temperature")
    if xq_temp is not None:
        xp = int(xq.get("positive_count") or 0)
        xneg = int(xq.get("negative_count") or 0)
        xneu = int(xq.get("neutral_count") or 0)
        posts = int(xq.get("posts_analyzed") or 0)
        likes = int(xq.get("total_likes") or 0)
        xq_part = f"雪球讨论（{posts}帖/{xp}偏多/{xneg}空头/{xneu}中性/{likes}点赞）"
    else:
        fe = (xq.get("fetch_error") or "").strip()
        if fe and len(fe) > 100:
            fe = fe[:97] + "..."
        xq_part = "雪球未获取" + (f"（{fe}）" if fe else "")

    data_line = f"**数据来源：** {tv_part} + {xq_part}"

    if soc_src in ("minimax_mcp", "minimax_web_search", "minimax_web"):
        net_prefix = "MiniMax联网"
    elif soc_src == "tavily":
        net_prefix = "Tavily"
    else:
        net_prefix = "联网"

    if xq_temp is not None:
        posts = int(xq.get("posts_analyzed") or 0)
        likes = int(xq.get("total_likes") or 0)
        table_summary = f"{net_prefix} {tv_n}条+雪球{posts}帖({likes}赞)"
    else:
        table_summary = f"{net_prefix} {tv_n}条（雪球未获取）"

    temp_line = f"**情绪温度：** {stemp}/100（{label_zh}）"

    if stemp >= 65:
        footer_en = f"Market sentiment warm / positive ({stemp}/100)."
    elif stemp >= 55:
        footer_en = f"Market sentiment moderately positive ({stemp}/100)."
    elif stemp >= 45:
        footer_en = f"Market sentiment neutral ({stemp}/100)."
    elif stemp >= 35:
        footer_en = f"Market sentiment cautious ({stemp}/100)."
    else:
        footer_en = f"Market sentiment weak / fearful ({stemp}/100)."

    return data_line, table_summary, temp_line, footer_en


def build_bar_str(
    fs: float,
    ts_s: float,
    sent_s: float,
    news_s: float,
    bull_s: float,
    bear_s: float,
    overall: float,
) -> str:
    """模板用评分条（█/░）"""

    def b(s: float) -> str:
        filled = max(0, min(10, int(s) // 10))
        return "█" * filled + "░" * (10 - filled)

    rows = [
        (fs, "基本面", "25.0%"),
        (ts_s, "技术面", "20.0%"),
        (sent_s, "情绪面", "15.0%"),
        (news_s, "新闻面", "15.0%"),
        (bull_s, "多头", "12.5%"),
        (100 - bear_s, "空头", "12.5%"),
    ]
    parts = []
    for score, label, weight in rows:
        parts.append(f"| {b(score)} | {score} | {label} | {weight} |")
    parts.append(
        f"| **{b(overall)}** | **{overall}** | **综合** | **100%** |"
    )
    return "\n".join(parts)


def build_monitoring_plan() -> Dict[str, str]:
    return {
        "daily_mon": "股价变动、成交量、主力资金流向",
        "weekly_mon": "持仓逻辑复核、技术面复核",
        "monthly_mon": "季报跟踪、组合再平衡",
    }
