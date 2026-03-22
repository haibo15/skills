"""情绪面：过冷偏逆向机会，过热偏拥挤。"""

from typing import Any, Dict, Optional, Tuple


def sentiment_bullish_impact(
    sentiment_data: Optional[Dict],
) -> Tuple[int, Dict[str, Any]]:
    """
    返回 (score_delta, sentiment_context)。
    """
    snap: Dict[str, Any] = {
        "sentiment_temperature": None,
        "sentiment_label": None,
        "ok": False,
    }
    if not sentiment_data or not sentiment_data.get("success"):
        return 0, snap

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

    delta = 0
    if temp <= 35:
        delta += 10
    elif temp <= 45:
        delta += 6
    elif temp <= 58:
        delta += 3
    elif temp >= 72:
        delta -= 4
    elif temp >= 65:
        delta -= 1

    return delta, snap
