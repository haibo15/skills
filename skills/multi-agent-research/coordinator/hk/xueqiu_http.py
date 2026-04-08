"""雪球 HTTP：港股实时行情与 K 线（不经过 Tushare）。

依赖环境变量 ``XQ_A_TOKEN``（与情绪/新闻雪球脚本相同）；无 token 时接口可能失败，由上层降级。
"""

import json
import logging
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from coordinator.hk.symbols import xueqiu_hk_symbol

_logger = logging.getLogger(__name__)

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _cookie_header() -> str:
    tok = os.environ.get("XQ_A_TOKEN", "").strip()
    if not tok:
        return ""
    return f"xq_a_token={tok}; xqat={tok}"


def _json_get(url: str, timeout: float = 25.0) -> Optional[Dict[str, Any]]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": _UA,
            "Referer": "https://xueqiu.com/",
            "Cookie": _cookie_header(),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as e:
        _logger.warning(f"[HK Xueqiu HTTP] GET failed: {url[:80]}… {e}")
        return None


def fetch_hk_quote_xueqiu(stock_code: str) -> Dict[str, Any]:
    """
    雪球 v5 实时行情。返回含 current / percent / chg 等，失败时 success=False。
    """
    sym = xueqiu_hk_symbol(stock_code)
    if not sym:
        return {"success": False, "error": "invalid hk code"}
    url = f"https://stock.xueqiu.com/v5/stock/quote.json?symbol={sym}&extend=detail"
    data = _json_get(url)
    if not data:
        return {"success": False, "error": "http or json"}
    # 结构: { "data": { "market": { "status_id", ... }, "quote": { "current", "percent", "chg", ... } } }
    try:
        q = (data.get("data") or {}).get("quote") or {}
        if not q:
            return {"success": False, "error": "no quote", "raw": data}
        cur = q.get("current")
        return {
            "success": True,
            "symbol": sym,
            "current": float(cur) if cur is not None else None,
            "percent": q.get("percent"),
            "chg": q.get("chg"),
            "volume": q.get("volume"),
            "amount": q.get("amount"),
            "timestamp": q.get("time"),
            "raw_quote": q,
        }
    except (TypeError, ValueError) as e:
        return {"success": False, "error": str(e), "raw": data}


def _one_point(p: Any) -> Optional[Dict[str, Any]]:
    """单根 K：dict 或 [timestamp_ms, vol, open, high, low, close, …]。"""
    if isinstance(p, dict):
        ts = p.get("timestamp") or p.get("time")
        close = p.get("close") or p.get("current") or p.get("avg")
        open_ = p.get("open")
        high = p.get("high")
        low = p.get("low")
        vol = p.get("volume") or p.get("vol") or 0
    elif isinstance(p, (list, tuple)) and len(p) >= 6:
        ts, vol, open_, high, low, close = p[0], p[1], p[2], p[3], p[4], p[5]
    else:
        return None
    try:
        if isinstance(ts, (int, float)) and ts > 1e11:
            trade_date = datetime.utcfromtimestamp(ts / 1000.0).strftime("%Y%m%d")
        elif isinstance(ts, str) and len(ts) >= 8:
            trade_date = re.sub(r"\D", "", ts)[:8]
        else:
            trade_date = datetime.now().strftime("%Y%m%d")
        return {
            "trade_date": trade_date,
            "open": float(open_ or close or 0),
            "high": float(high or close or 0),
            "low": float(low or close or 0),
            "close": float(close or 0),
            "vol": float(vol or 0),
        }
    except (TypeError, ValueError):
        return None


def _chart_points_to_ohlcv(points: List[Any]) -> List[Dict[str, Any]]:
    """将雪球 chartline 等结构转为与日线兼容的 dict 列表。"""
    out: List[Dict[str, Any]] = []
    for p in points:
        row = _one_point(p)
        if row:
            out.append(row)
    return out


def fetch_hk_ohlcv_xueqiu(stock_code: str, days: int = 120) -> List[Dict[str, Any]]:
    """
    拉取港股日 K（用于本地技术指标）。优先 ``/stock/forchartk/stocklist.json``。
    失败返回空列表。
    """
    sym = xueqiu_hk_symbol(stock_code)
    if not sym:
        return []
    end_ms = int(datetime.now().timestamp() * 1000)
    begin_ms = int((datetime.now() - timedelta(days=days + 60)).timestamp() * 1000)
    # 雪球日 K 常用接口（与网页一致）
    url = (
        f"https://xueqiu.com/stock/forchartk/stocklist.json?"
        f"symbol={sym}&begin={begin_ms}&end={end_ms}&period=1day&type=normal"
    )
    data = _json_get(url, timeout=30.0)
    if not data:
        return []
    # 可能键名: chartline / stocklist
    pts = []
    if isinstance(data.get("chartline"), list):
        pts = data["chartline"]
    elif isinstance(data.get("stocklist"), list):
        pts = data["stocklist"]
    elif isinstance(data.get("data"), dict):
        inner = data["data"]
        pts = inner.get("chartline") or inner.get("item") or []
    ohlcv = _chart_points_to_ohlcv(pts if isinstance(pts, list) else [])
    ohlcv.sort(key=lambda r: r.get("trade_date", ""))
    if len(ohlcv) > days:
        ohlcv = ohlcv[-days:]
    return ohlcv
