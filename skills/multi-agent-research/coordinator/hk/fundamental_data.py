"""
港股基本面数据（独立模块）
========================
不使用 Tushare；由 Phase1 在 ``is_hk_stock`` 时唯一调用，与 A 股 ``get_fundamental_data`` 并列。

签名与 Phase1 约定：``(stock_code, business_profile_md)``，名称在内部用 ``stock_name`` 参数由 Phase1 注入
（通过闭包包装，见 ``phase1.py`` 内 ``_hk_fundamental_call``）。
"""

from __future__ import annotations

from typing import Any, Dict


def get_hk_fundamental_data(
    stock_code: str,
    stock_name: str,
    business_profile_md: str = "",
) -> Dict[str, Any]:
    """
    联网 mock 财务摘要；``business_profile_md`` 预留与 A 股一致，当前未注入模型。
    """
    _ = business_profile_md
    from coordinator.hk.search_data import search_hk_fundamental

    return search_hk_fundamental(stock_name, stock_code)


def get_hk_fundamental_data_minimal(stock_code: str, stock_name: str) -> Dict[str, Any]:
    """``--no-search`` / 关闭 MCP 时占位，保持 success 以继续 Phase2（与旧港股脚本行为一致）。"""
    return {
        "success": True,
        "data": {
            "basic_info": {
                "name": stock_name,
                "code": stock_code,
                "market": "港股",
                "source": "占位（未联网）",
            },
        },
    }
