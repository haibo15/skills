"""港股技术面：本地 MA / RSI / MACD。"""

from typing import Any, Dict, Optional, Tuple


def calculate_ma(closes: list, period: int) -> list:
    result = []
    for i in range(len(closes)):
        if i < period - 1:
            result.append(None)
        else:
            result.append(round(sum(closes[i - period + 1 : i + 1]) / period, 2))
    return result


def calculate_rsi(closes: list, period: int = 14) -> list:
    """简单移动平均法 RSI，与 closes 等长；前 period 根为 None。"""
    if len(closes) < period + 1:
        return [None] * len(closes)
    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    result: list = [None] * period
    for k in range(period, len(closes)):
        avg_gain = sum(gains[k - period : k]) / period
        avg_loss = sum(losses[k - period : k]) / period
        if avg_loss == 0:
            result.append(100.0)
        else:
            rs = avg_gain / avg_loss
            result.append(round(100 - 100 / (1 + rs), 2))
    return result


def calculate_macd(
    closes: list, fast: int = 12, slow: int = 26, signal: int = 9
) -> Tuple[list, list, list]:
    ema_fast = []
    ema_slow = []
    k = 2 / (fast + 1)
    k2 = 2 / (slow + 1)
    for i, c in enumerate(closes):
        if i == 0:
            ema_fast.append(c)
            ema_slow.append(c)
        else:
            ema_fast.append(c * k + ema_fast[-1] * (1 - k))
            ema_slow.append(c * k2 + ema_slow[-1] * (1 - k2))
    dif = [ef - es for ef, es in zip(ema_fast, ema_slow)]
    dea = []
    k3 = 2 / (signal + 1)
    for i, d in enumerate(dif):
        if i == 0:
            dea.append(d)
        else:
            dea.append(d * k3 + dea[-1] * (1 - k3))
    macd = [round((d2 - d1) * 2, 2) for d1, d2 in zip(dea, dif)]
    return dif, dea, macd


def build_technical_data_minimal(
    current_price: float,
    pct_chg: Optional[float] = None,
) -> Dict[str, Any]:
    """无 K 线时，仅保留现价/涨跌幅供风控与组合使用。"""
    p = float(current_price)
    pc = float(pct_chg) if pct_chg is not None else 0.0
    return {
        "success": True,
        "data": {
            "current_price": p,
            "pct_chg": pc,
            "vol": 0.0,
            "ma": {"ma5": None, "ma10": None, "ma20": None, "ma60": None},
            "ma排列": "数据不足",
            "rsi": {"rsi6": None, "rsi14": None, "signal": "数据不足"},
            "macd": {
                "DIF": None,
                "DEA": None,
                "histogram": None,
                "signal": "数据不足",
            },
            "recent_closes": [p],
            "recent_highs": [p],
            "recent_lows": [p],
            "_source": "雪球行情（无完整K线）",
        },
    }


def build_technical_data(ohlcv: list) -> Dict[str, Any]:
    """从 OHLCV 构建技术分析数据结构"""
    if not ohlcv:
        return {"success": False}

    closes = [float(r["close"]) for r in ohlcv]
    highs = [float(r["high"]) for r in ohlcv]
    lows = [float(r["low"]) for r in ohlcv]

    ma5 = calculate_ma(closes, 5)
    ma10 = calculate_ma(closes, 10)
    ma20 = calculate_ma(closes, 20)
    ma60 = calculate_ma(closes, 60)
    rsi6 = calculate_rsi(closes, 6)
    rsi14 = calculate_rsi(closes, 14)
    dif, dea, macd = calculate_macd(closes)

    latest = ohlcv[-1]
    latest_close = float(latest["close"])
    prev_close = float(ohlcv[-2]["close"]) if len(ohlcv) > 1 else latest_close

    ma排列 = (
        "多头"
        if (
            ma5[-1]
            and ma10[-1]
            and ma20[-1]
            and ma5[-1] > ma10[-1] > ma20[-1]
        )
        else "空头"
        if (
            ma5[-1]
            and ma10[-1]
            and ma20[-1]
            and ma5[-1] < ma10[-1] < ma20[-1]
        )
        else "混乱"
    )

    hist = macd[-1] if macd[-1] is not None else 0
    if hist > 0:
        macd_signal = "红柱（多头）"
    elif hist < 0:
        macd_signal = "绿柱（空头）"
    else:
        macd_signal = "中性"

    return {
        "success": True,
        "data": {
            "current_price": latest_close,
            "pct_chg": round(
                (latest_close - prev_close) / prev_close * 100, 2
            )
            if prev_close
            else 0,
            "vol": float(latest["vol"]),
            "ma": {
                "ma5": ma5[-1],
                "ma10": ma10[-1],
                "ma20": ma20[-1],
                "ma60": ma60[-1] if len(ohlcv) >= 60 else None,
            },
            "ma排列": ma排列,
            "rsi": {
                "rsi6": rsi6[-1] if rsi6[-1] is not None else None,
                "rsi14": rsi14[-1] if rsi14[-1] is not None else None,
                "signal": (
                    f"{rsi14[-1]:.1f}附近中性区"
                    if rsi14[-1] is not None
                    else "中性"
                ),
            },
            "macd": {
                "DIF": dif[-1],
                "DEA": dea[-1],
                "histogram": macd[-1],
                "signal": macd_signal,
            },
            "recent_closes": closes[-20:],
            "recent_highs": highs[-20:],
            "recent_lows": lows[-20:],
        },
    }
