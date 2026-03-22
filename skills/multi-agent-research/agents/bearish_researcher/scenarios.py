"""下行情景缩放、悲观/中性/软着陆构建与摘要建议。"""

from typing import Any, Dict, Optional, Tuple


def risk_scale_factor(
    pe_main: Optional[float],
    sentiment_temp: Optional[float],
    news_hits: int,
) -> float:
    """综合 PE、情绪、新闻利空密度，缩放下行幅度（约 0.82～1.28）。"""
    rf = 1.0
    if pe_main is not None:
        if pe_main >= 70:
            rf += 0.18
        elif pe_main >= 50:
            rf += 0.12
        elif pe_main >= 35:
            rf += 0.06
        elif pe_main < 18:
            rf -= 0.06
    if sentiment_temp is not None:
        if sentiment_temp >= 72:
            rf += 0.08
        elif sentiment_temp >= 62:
            rf += 0.04
        elif sentiment_temp <= 32:
            rf -= 0.06
    if news_hits >= 4:
        rf += 0.10
    elif news_hits >= 2:
        rf += 0.05
    return max(0.82, min(1.28, rf))


def build_bear_case_and_metrics(
    current_price: float,
    pe_main: Optional[float],
    sentiment_temp: Optional[float],
    news_negative_hits: int,
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    rf = risk_scale_factor(pe_main, sentiment_temp, news_negative_hits)
    pess = max(-50, min(-26, int(round(-38 * rf))))
    base = max(-36, min(-16, int(round(-22 * rf))))
    soft = max(-14, min(-5, int(round(-9 * rf))))

    p_pess = int(round(15 + (rf - 1.0) * 20))
    p_pess = min(22, max(10, p_pess))
    p_base = 40
    p_soft = 100 - p_pess - p_base
    if p_soft < 28:
        p_soft = 28
        p_pess = min(p_pess, 18)
        p_base = 100 - p_pess - p_soft

    bear_case = {
        "downside_scenario": {
            "target_price": round(current_price * (1 + pess / 100.0), 2),
            "downside_pct": pess,
            "probability": p_pess,
            "trigger": "流动性收紧+业绩/信用事件+情绪逆转",
        },
        "base_case": {
            "target_price": round(current_price * (1 + base / 100.0), 2),
            "downside_pct": base,
            "probability": p_base,
            "trigger": "估值回归+盈利增速不及预期",
        },
        "soft_landing": {
            "target_price": round(current_price * (1 + soft / 100.0), 2),
            "downside_pct": soft,
            "probability": p_soft,
            "trigger": "震荡整理、利空部分消化",
        },
        "scale_factor": round(rf, 3),
    }
    tail = int(round((pess + base) / 2))
    metrics = {
        "max_drawdown_potential": f"{pess}%",
        "value_at_risk_95": f"{base}%",
        "cvar": f"{tail}%",
    }
    return bear_case, metrics


def build_summary_recommendation(
    bearish_score: int,
    pe_main: Optional[float],
    sentiment_snap: Dict[str, Any],
    news_hits: int,
) -> Tuple[str, str]:
    st = sentiment_snap.get("sentiment_temperature")
    st_lab = sentiment_snap.get("sentiment_label") or ""
    parts = [f"空头综合分{bearish_score}/100。"]
    if pe_main is not None:
        parts.append(f"主力PE约{pe_main:.1f}。")
    if st is not None and sentiment_snap.get("ok"):
        parts.append(f"情绪温度约{st}（{st_lab or '—'}）。")
    if news_hits > 0:
        parts.append(f"新闻/公告标题利空关键词约{news_hits}处。")

    if bearish_score >= 75:
        tone = "下行风险与估值/情绪压力较突出"
    elif bearish_score >= 55:
        tone = "风险与机遇并存，偏谨慎"
    elif bearish_score >= 40:
        tone = "多空因素交织，宜观察验证"
    else:
        tone = "空头论据相对有限，不宜过度悲观"

    summary = "".join(parts) + tone + "。"
    if bearish_score >= 65:
        rec = "风险偏高：控制仓位，设好止损，避免追高"
    elif bearish_score >= 45:
        rec = "中性偏谨慎：小仓试错或观望，等待数据与趋势明朗"
    else:
        rec = "空头信号不强：可结合多头与风控结论综合决策，不宜单押做空叙事"

    return summary, rec
