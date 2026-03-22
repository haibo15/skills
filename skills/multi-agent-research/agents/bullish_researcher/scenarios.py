"""上行情景缩放、三档目标价、多头摘要与建议。"""

from typing import Any, Dict, Optional, Tuple


def upside_scale_factor(
    pe_main: Optional[float],
    sentiment_temp: Optional[float],
    news_positive_hits: int,
    news_negative_hits: int,
) -> float:
    """
    综合 PE、情绪、新闻利好/利空密度，缩放三档涨幅（约 0.82～1.28）。
    与空头 risk_scale_factor 对称：低 PE / 情绪过冷 / 利好标题 → 上行空间上调；
    高 PE / 情绪过热 / 利空标题 → 收敛。
    """
    sf = 1.0
    if pe_main is not None:
        if pe_main < 15:
            sf += 0.10
        elif pe_main < 22:
            sf += 0.06
        elif pe_main < 30:
            sf += 0.03
        elif pe_main >= 55:
            sf -= 0.10
        elif pe_main >= 45:
            sf -= 0.05
    if sentiment_temp is not None:
        if sentiment_temp <= 35:
            sf += 0.06
        elif sentiment_temp <= 45:
            sf += 0.03
        elif sentiment_temp >= 72:
            sf -= 0.06
        elif sentiment_temp >= 65:
            sf -= 0.03
    sf += min(0.10, news_positive_hits * 0.025)
    sf -= min(0.12, news_negative_hits * 0.03)
    return max(0.82, min(1.28, sf))


def build_bull_case(
    current_price: float,
    pe_main: Optional[float],
    sentiment_temp: Optional[float],
    news_positive_hits: int,
    news_negative_hits: int,
) -> Dict[str, Any]:
    sf = upside_scale_factor(
        pe_main, sentiment_temp, news_positive_hits, news_negative_hits
    )
    u_opt = int(round(45 * sf))
    u_base = int(round(17 * sf))
    u_cons = max(1, int(round(3 * sf)))

    u_opt = min(55, max(22, u_opt))
    u_base = min(28, max(8, u_base))
    u_cons = min(8, max(1, u_cons))

    p_opt = 20
    p_base = 45
    p_cons = 35
    if sentiment_temp is not None and sentiment_temp <= 38:
        p_opt += 4
        p_base -= 2
        p_cons -= 2
    if news_positive_hits >= 3:
        p_opt += 2
        p_base -= 2
    if news_negative_hits >= 2:
        p_opt = max(12, p_opt - 6)
        p_base += 4
        p_cons += 2
    # 保证和为 100
    total = p_opt + p_base + p_cons
    if total != 100:
        p_base += 100 - total

    return {
        "upside_scenario": {
            "target_price": round(current_price * (1 + u_opt / 100.0), 2),
            "upside_pct": u_opt,
            "probability": p_opt,
            "trigger": "催化剂兑现+行业/估值修复+情绪修复",
        },
        "base_case": {
            "target_price": round(current_price * (1 + u_base / 100.0), 2),
            "upside_pct": u_base,
            "probability": p_base,
            "trigger": "估值修复+业绩增长兑现",
        },
        "conservative_case": {
            "target_price": round(current_price * (1 + u_cons / 100.0), 2),
            "upside_pct": u_cons,
            "probability": p_cons,
            "trigger": "维持现状、小幅修复",
        },
        "scale_factor": round(sf, 3),
    }


def build_summary_recommendation(
    bullish_score: int,
    pe_main: Optional[float],
    sentiment_snap: Dict[str, Any],
    news_payload: Dict[str, Any],
) -> Tuple[str, str]:
    st = sentiment_snap.get("sentiment_temperature")
    st_lab = sentiment_snap.get("sentiment_label") or ""
    ph = int(news_payload.get("positive_hits") or 0)
    nh = int(news_payload.get("negative_hits") or 0)

    parts = [f"多头综合分{bullish_score}/100。"]
    if pe_main is not None:
        parts.append(f"主力PE约{pe_main:.1f}。")
    if st is not None and sentiment_snap.get("ok"):
        parts.append(f"情绪温度约{st}（{st_lab or '—'}）。")
    if ph or nh:
        parts.append(f"标题级利好线索约{ph}处、利空线索约{nh}处。")

    if bullish_score >= 72:
        tone = "估值与赔率结构相对有利，上行叙事占优"
    elif bullish_score >= 55:
        tone = "机会与风险并存，宜跟随催化剂与数据验证"
    elif bullish_score >= 42:
        tone = "多头论据一般，需更多证据支撑"
    else:
        tone = "多头论据偏弱，不宜过度乐观"

    summary = "".join(parts) + tone + "。"

    if bullish_score >= 68:
        rec = "可积极跟踪：分批布局，止损与仓位纪律优先"
    elif bullish_score >= 52:
        rec = "中性偏多：小仓试错或等待回调，严格止损"
    elif bullish_score >= 40:
        rec = "谨慎：观望或极轻仓，等待基本面或情绪拐点"
    else:
        rec = "多头信号不强：结合空头与风控结论综合决策，不宜单押做多叙事"

    return summary, rec
