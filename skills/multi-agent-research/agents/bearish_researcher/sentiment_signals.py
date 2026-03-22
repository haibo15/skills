"""情绪面拥挤与反转等空头信号。"""

from typing import Any, Dict, List, Optional, Tuple


def sentiment_bearish_impact(
    sentiment_data: Optional[Dict],
) -> Tuple[List[Dict], int, Dict[str, Any]]:
    """
    情绪偏高 → 拥挤与反转风险（空头加分）；情绪过冷 → 部分利空或已计价（略减分）。
    """
    snap: Dict[str, Any] = {
        "sentiment_temperature": None,
        "sentiment_label": None,
        "ok": False,
    }
    if not sentiment_data or not sentiment_data.get("success"):
        return [], 0, snap

    try:
        temp = float(sentiment_data.get("sentiment_temperature", 50))
    except (TypeError, ValueError):
        temp = 50.0
    label = sentiment_data.get("sentiment_label") or ""
    snap = {
        "sentiment_temperature": round(temp, 1),
        "sentiment_label": label,
        "ok": True,
    }

    extra: List[Dict] = []
    delta = 0

    if temp >= 72:
        extra.append(
            {
                "risk": f"综合情绪温度约{temp:.0f}（{label or '偏热'}），交易偏拥挤，利好兑现后回撤风险上升",
                "severity": "中高",
                "probability": 55,
                "potential_impact": "-18%",
                "early_warning_signals": ["情绪过热", "缩量上涨或放量滞涨"],
            }
        )
        delta += 12
    elif temp >= 62:
        extra.append(
            {
                "risk": f"情绪温度偏高（约{temp:.0f}），短期波动与踩踏风险需关注",
                "severity": "中",
                "probability": 48,
                "potential_impact": "-12%",
                "early_warning_signals": ["情绪继续升温", "融资余额快速上升"],
            }
        )
        delta += 6

    if temp <= 32:
        extra.append(
            {
                "risk": f"情绪温度偏低（约{temp:.0f}），悲观预期或已部分反映在价格中，追空需谨慎",
                "severity": "低",
                "probability": 40,
                "potential_impact": "-8%",
                "early_warning_signals": ["情绪极度低迷后的反抽"],
            }
        )
        delta -= 6

    return extra, delta, snap
