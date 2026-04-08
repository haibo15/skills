"""
投资组合经理 (Portfolio Manager)
==============================
综合所有分析师意见，做出最终决策，输出完整操作方案。

使用方法：
    sessions_spawn(
        runtime="subagent",
        task="使用组合经理角色，基于以下数据做出最终决策：{all_data}",
        env={}
    )
"""

import sys
import io
from typing import Dict, Any, Optional
from datetime import datetime

from .dimension_scores import collect_dimension_scores, cross_ref_bull_bear


# 评分权重配置
WEIGHTS = {
    "fundamental": 0.25,
    "technical": 0.20,
    "sentiment": 0.15,
    "news": 0.15,
    "bullish": 0.125,
    "bearish": 0.125
}


def calculate_composite_score(
    fundamental_score: float = 50,
    technical_score: float = 50,
    sentiment_score: float = 50,
    news_score: float = 50,
    bullish_score: float = 50,
    bearish_score: float = 50
) -> Dict:
    """
    计算综合评分
    
    Args:
        fundamental_score: 基本面评分 0-100
        technical_score: 技术面评分 0-100
        sentiment_score: 情绪面评分 0-100
        news_score: 新闻面评分 0-100
        bullish_score: 多头评分 0-100
        bearish_score: 空头评分（会反向计算）
    """
    # 空头评分取反向（分数越高代表空头越不强烈，即多头）
    bearish_adjusted = 100 - bearish_score
    
    total_score = (
        fundamental_score * WEIGHTS["fundamental"] +
        technical_score * WEIGHTS["technical"] +
        sentiment_score * WEIGHTS["sentiment"] +
        news_score * WEIGHTS["news"] +
        bullish_score * WEIGHTS["bullish"] +
        bearish_adjusted * WEIGHTS["bearish"]
    )
    
    # 决策阈值
    if total_score >= 80:
        decision = "强烈买入"
        color = "GREEN"
        conviction = "高"
    elif total_score >= 65:
        decision = "买入"
        color = "GREEN"
        conviction = "中"
    elif total_score >= 50:
        decision = "持有"
        color = "YELLOW"
        conviction = "中"
    elif total_score >= 35:
        decision = "减仓"
        color = "ORANGE"
        conviction = "中"
    else:
        decision = "卖出"
        color = "RED"
        conviction = "高"
    
    return {
        "total_score": round(total_score, 1),
        "decision": decision,
        "color": color,
        "conviction": conviction,
        "breakdown": {
            "fundamental": {"score": fundamental_score, "weight": WEIGHTS["fundamental"], "contribution": round(fundamental_score * WEIGHTS["fundamental"], 1)},
            "technical": {"score": technical_score, "weight": WEIGHTS["technical"], "contribution": round(technical_score * WEIGHTS["technical"], 1)},
            "sentiment": {"score": sentiment_score, "weight": WEIGHTS["sentiment"], "contribution": round(sentiment_score * WEIGHTS["sentiment"], 1)},
            "news": {"score": news_score, "weight": WEIGHTS["news"], "contribution": round(news_score * WEIGHTS["news"], 1)},
            "bullish": {"score": bullish_score, "weight": WEIGHTS["bullish"], "contribution": round(bullish_score * WEIGHTS["bullish"], 1)},
            "bearish": {"score": bearish_score, "adjusted": bearish_adjusted, "weight": WEIGHTS["bearish"], "contribution": round(bearish_adjusted * WEIGHTS["bearish"], 1)}
        }
    }


def make_portfolio_decision(
    stock_code: str,
    stock_name: str,
    current_price: float,
    fundamental_data: Dict = None,
    technical_data: Dict = None,
    sentiment_data: Dict = None,
    news_data: Dict = None,
    bullish_data: Dict = None,
    bearish_data: Dict = None,
    risk_data: Dict = None,
    business_profile_md: str = "",
) -> Dict:
    """
    投资组合决策
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        current_price: 当前价格
        fundamental_data: 基本面数据
        technical_data: 技术面数据
        sentiment_data: 情绪面数据
        news_data: 新闻面数据
        bullish_data: 多头数据
        bearish_data: 空头数据
        risk_data: 风控数据
        business_profile_md: Phase0 公司业务档案（监测与风险提醒）
    """
    _px = float(current_price) if current_price is not None else 0.0
    # 现价缺失时避免除零；展示仍用真实 _px（可为 0）
    _safe_px = _px if _px > 0 else 1.0

    result = {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "current_price": _px,
        "report_date": datetime.now().strftime("%Y-%m-%d"),
        "report_time": datetime.now().strftime("%H:%M")
    }
    
    # 各维度分：与各分析师数据一致（见 dimension_scores）
    scores_kw = collect_dimension_scores(
        fundamental_data,
        technical_data,
        sentiment_data,
        news_data,
        bullish_data,
        bearish_data,
    )
    result["dimension_scores"] = scores_kw

    # 计算综合评分（唯一加权入口）
    decision = calculate_composite_score(**scores_kw)
    
    result["decision"] = decision

    # 止损价：优先风控输出，否则默认 -15% 近似
    pos_calc: Dict[str, Any] = {}
    risk_applied = bool(risk_data and risk_data.get("position_calculator") is not None)
    if risk_data:
        pos_calc = risk_data.get("position_calculator", {}) or {}
        stop_loss = risk_data.get("stop_loss_plan", {}) or {}
        hard_stop = stop_loss.get("hard_stop") or {}
    else:
        hard_stop = {}
    if not hard_stop.get("price"):
        hard_stop = {"price": round(_safe_px * 0.85, 2)}

    # 根据评分决定仓位档位（意愿区间）
    if decision["color"] == "GREEN" and decision["total_score"] >= 80:
        entry_pct = 10
        max_pct = 15
    elif decision["color"] == "GREEN":
        entry_pct = 5
        max_pct = 10
    elif decision["color"] == "YELLOW":
        entry_pct = 3
        max_pct = 5
    else:
        entry_pct = 0
        max_pct = 0

    entry_before_risk = entry_pct
    max_before_risk = max_pct

    # 风控半凯利：与评分档位取较小值，避免「评分给满、风控给低」时仍以高仓展示
    risk_rec_pct: Optional[float] = None
    risk_max_pct: Optional[float] = None
    if risk_applied and pos_calc:
        try:
            rc = pos_calc.get("recommended")
            if rc is not None:
                risk_rec_pct = float(rc) * 100.0
        except (TypeError, ValueError):
            risk_rec_pct = None
        try:
            mx = pos_calc.get("max_allowed")
            if mx is not None:
                risk_max_pct = float(mx) * 100.0
        except (TypeError, ValueError):
            risk_max_pct = None

        if decision["color"] in ("GREEN", "YELLOW") and risk_rec_pct is not None:
            entry_pct = min(entry_pct, int(round(risk_rec_pct)))
            if risk_max_pct is not None:
                max_pct = min(max_pct, int(round(risk_max_pct)))
            if max_pct < entry_pct:
                max_pct = entry_pct

    risk_inputs_degraded = bool(risk_data.get("inputs_degraded")) if risk_data else False

    sizing_note: Optional[str] = None
    if decision["color"] in ("GREEN", "YELLOW"):
        if risk_applied and risk_rec_pct is not None:
            sizing_note = "评分档位与风控半凯利已取较低仓位"
            if risk_inputs_degraded:
                sizing_note += "（风控侧多空情景不完整，半凯利为参考）"
        elif risk_applied and risk_rec_pct is None:
            sizing_note = "已跑风控但缺少 recommended，仓位仅按评分档位"
        else:
            sizing_note = "未执行风控半凯利对齐，仓位仅按评分档位（无 risk 或缺少现价）"

    result["trade_plan"] = {
        "decision_summary": f"{decision['decision']}（评分{decision['total_score']}，置信度{decision['conviction']}）",
        "position": {
            "initial_pct": entry_pct,
            "score_tier_initial_pct": entry_before_risk,
            "score_tier_max_total_pct": max_before_risk,
            "risk_applied": risk_applied,
            "risk_inputs_degraded": risk_inputs_degraded if risk_applied else None,
            "risk_recommended_pct": round(risk_rec_pct, 1) if risk_rec_pct is not None else None,
            "risk_max_allowed_pct": round(risk_max_pct, 1) if risk_max_pct is not None else None,
            "sizing_note": sizing_note,
            "add_on_drop": f"+3%在{hard_stop.get('price', _safe_px*0.85)}" if decision["color"] != "RED" else "0",
            "max_total_pct": max_pct
        },
        "entry_zones": {
            "primary": f"{_safe_px * 0.98:.2f} - {_safe_px * 1.02:.2f}",
            "secondary": f"{hard_stop.get('price', _safe_px*0.85)}下方不入场"
        },
        "stop_loss": {
            "level": hard_stop.get('price', round(_safe_px * 0.85, 2)),
            "pct": f"-{round((1 - hard_stop.get('price', _safe_px*0.85)/_safe_px)*100, 1)}%",
            "action": "触价无条件止损"
        },
        "exit_targets": {
            "target_1": round(_safe_px * 1.12, 2),
            "target_1_pct": "+12%",
            "target_2": round(_safe_px * 1.20, 2),
            "target_2_pct": "+20%"
        },
        "time_window": "1-3个月" if decision["color"] != "RED" else "N/A"
    }
    
    # 风险警示
    result["risk_alerts"] = [
        "跌破关键支撑位立即止损",
        "行业政策重大利空立即评估",
        "连续亏损3次后暂停策略"
    ]
    
    # 监控计划
    result["monitoring_plan"] = {
        "daily": ["股价变动", "成交量", "北向资金"],
        "weekly": ["持仓逻辑复核", "技术趋势检查"],
        "monthly": ["行业动态", "持仓复盘"]
    }
    
    # 多空辩论总结（含对账）
    xref = cross_ref_bull_bear(bullish_data, bearish_data)
    result["bull_vs_bear_cross_ref"] = xref

    # 生成对账摘要文字
    if xref.get("has_cross_ref"):
        refs = xref.get("catalyst_refs", [])
        adj_probs = [r["adjusted_probability"] for r in refs]
        avg_adj = round(sum(adj_probs) / len(adj_probs), 1) if adj_probs else None

        catalyst_lines = []
        for r in refs:
            if r["bear_counter"]:
                catalyst_lines.append(
                    f"• {r['catalyst']}：多头概率{r['bull_probability']}%→空头调整后{r['adjusted_probability']}%"
                    f"（反驳：{r['bear_counter'][:40]}...）"
                )
            else:
                catalyst_lines.append(
                    f"• {r['catalyst']}：{r['bull_probability']}%【空头暂无直接反驳】"
                )

        bull_vs_bear_text = (
            f"多空对账完成：{len(refs)}个催化剂中{xref['bear_counter_stats']['matched_count']}个有反驳。"
            + (f"调整后综合多头置信度：{xref['overall_bull_confidence']}%。" if avg_adj else "")
        )
    else:
        catalyst_lines = []
        bull_vs_bear_text = "多空对账：数据不足，未进行对账。"

    result["bull_vs_bear_summary"] = {
        "bull_key_point": bullish_data.get("overall_summary", "有机会") if bullish_data else "待分析",
        "bear_key_point": bearish_data.get("overall_summary", "有风险") if bearish_data else "待分析",
        "final_tiebreaker": "风控优先，等待更好时机" if decision["color"] == "YELLOW" else "顺势而为",
        "cross_ref_note": bull_vs_bear_text,
        "catalyst_detail": catalyst_lines,
        "overall_bull_confidence": xref.get("overall_bull_confidence"),
        "bear_key_points": xref.get("bear_key_points", []),
        "bull_key_points": xref.get("bull_key_points", []),
    }
    
    # 总结（无 risk 时不要写「已与半凯利取低」，避免误导）
    pos_line = f"建议仓位{entry_pct}%"
    if risk_applied and risk_rec_pct is not None and decision["color"] in ("GREEN", "YELLOW"):
        pos_line += f"（评分档位{entry_before_risk}%，风控半凯利约{risk_rec_pct:.0f}%，已取较低值）"
    elif not risk_applied and decision["color"] in ("GREEN", "YELLOW"):
        pos_line += "（仓位仅按评分档位；未与风控半凯利对齐）"

    result["summary"] = (
        f"综合评分{decision['total_score']}分，"
        f"评级为{decision['decision']}。"
        f"{pos_line}，"
        f"止损位{hard_stop.get('price', round(_safe_px * 0.85, 2))}，"
        f"目标价{result['trade_plan']['exit_targets']['target_1']}。"
    )
    
    result["disclaimer"] = "本报告仅供参考，不构成投资建议。股市有风险，投资需谨慎。"

    result["business_profile_available"] = bool(business_profile_md and business_profile_md.strip())
    if result["business_profile_available"]:
        mp = result.get("monitoring_plan") or {}
        weekly = list(mp.get("weekly") or [])
        weekly.append("业务档案中的催化与利空清单")
        mp["weekly"] = weekly
        result["monitoring_plan"] = mp
        ra = list(result.get("risk_alerts") or [])
        ra.append("关注业务档案列示的主业与政策风险")
        result["risk_alerts"] = ra
    
    return result


def main(stock_code: str, stock_name: str = "", current_price: float = None):
    """测试主函数"""
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    print("=" * 70)
    print(f"[PORTFOLIO MANAGER] 组合经理启动: {stock_name}({stock_code})")
    print("=" * 70)
    
    if current_price is None:
        current_price = 17.04
    
    result = make_portfolio_decision(stock_code, stock_name, current_price)
    
    dec = result["decision"]
    print(f"\n[决策]")
    print(f"  综合评分: {dec['total_score']}/100")
    print(f"  决策: {dec['decision']} ({dec['color']})")
    print(f"  置信度: {dec['conviction']}")
    
    print(f"\n[评分明细]")
    for key, val in dec["breakdown"].items():
        print(f"  {key}: {val['score']} x {val['weight']} = {val['contribution']}")
    
    plan = result["trade_plan"]
    print(f"\n[交易计划]")
    print(f"  {plan['decision_summary']}")
    print(f"  建议仓位: {plan['position']['initial_pct']}%")
    print(f"  最大仓位: {plan['position']['max_total_pct']}%")
    print(f"  止损位: {plan['stop_loss']['level']}")
    print(f"  目标价1: {plan['exit_targets']['target_1']} ({plan['exit_targets']['target_1_pct']})")
    print(f"  目标价2: {plan['exit_targets']['target_2']} ({plan['exit_targets']['target_2_pct']})")
    
    print(f"\n[总结]")
    print(f"  {result['summary']}")
    
    print(f"\n{'=' * 70}")
    
    return result


if __name__ == "__main__":
    stock_code = sys.argv[1] if len(sys.argv) > 1 else "002602"
    stock_name = sys.argv[2] if len(sys.argv) > 2 else "世纪华通"
    price = float(sys.argv[3]) if len(sys.argv) > 3 else 17.04
    main(stock_code, stock_name, price)
