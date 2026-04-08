"""
港股技术面（雪球 HTTP K 线 + quote），供 Phase1 在 ``is_hk_stock`` 时调用。
与 ``agents.technical_analyst.get_technical_data`` 返回值形态对齐（success + data）。
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

from coordinator.hk.search_data import search_hk_current_price
from coordinator.hk.technical import build_technical_data, build_technical_data_minimal
from coordinator.hk.xueqiu_http import fetch_hk_ohlcv_xueqiu, fetch_hk_quote_xueqiu


def _merge_quote_into_tech(
    tech: Dict[str, Any],
    quote: Dict[str, Any],
) -> Tuple[Dict[str, Any], float]:
    current_price = 0.0
    if tech.get("success") and tech.get("data"):
        try:
            current_price = float(tech["data"].get("current_price") or 0)
        except (TypeError, ValueError):
            current_price = 0.0

    if not quote.get("success"):
        return tech, current_price

    q = quote.get("current")
    try:
        qp = float(q) if q is not None else 0.0
    except (TypeError, ValueError):
        qp = 0.0
    if qp <= 0:
        return tech, current_price

    pct_raw = quote.get("percent")
    try:
        pct_f = float(pct_raw) if pct_raw is not None else None
    except (TypeError, ValueError):
        pct_f = None

    if not tech.get("success"):
        tech = build_technical_data_minimal(qp, pct_f)
    else:
        tech["data"]["current_price"] = qp
        if pct_f is not None:
            tech["data"]["pct_chg"] = pct_f
    return tech, qp


def get_hk_technical_data(
    stock_code: str,
    freq: str = "daily",
    business_profile_md: str = "",
    *,
    stock_name: str = "",
) -> Dict[str, Any]:
    _ = freq
    _ = business_profile_md

    ohlcv = fetch_hk_ohlcv_xueqiu(stock_code, days=120)
    tech: Dict[str, Any] = (
        build_technical_data(ohlcv) if ohlcv else {"success": False}
    )
    quote = fetch_hk_quote_xueqiu(stock_code)
    tech, current_price = _merge_quote_into_tech(tech, quote)

    if not current_price or current_price <= 0:
        current_price = (
            float(tech.get("data", {}).get("current_price") or 0)
            if tech.get("success")
            else 0.0
        )
    if not current_price or current_price <= 0:
        sp = search_hk_current_price(stock_name or "", stock_code)
        if sp:
            current_price = float(sp)
            if not tech.get("success"):
                tech = build_technical_data_minimal(current_price, None)
            else:
                tech["data"]["current_price"] = current_price

    return tech if isinstance(tech, dict) else {"success": False}
