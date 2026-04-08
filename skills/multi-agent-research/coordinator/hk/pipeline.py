"""港股流程已并入 ``coordinator.coordinator.analyze_stock``（``is_hk_stock`` 分支）。

本模块仅保留向后兼容的异步封装，新代码请直接调用 ``analyze_stock``。
"""

from __future__ import annotations

import logging
from typing import Dict, Optional

_logger = logging.getLogger(__name__)


def analyze_hk_stock(
    stock_input: str,
    with_search: bool = True,
    *,
    name_override: Optional[str] = None,
    refresh_profile: bool = False,
    profile_only: bool = False,
) -> Dict:
    """兼容旧入口：委托统一协调器。"""
    import asyncio

    from coordinator.coordinator import analyze_stock

    if name_override:
        tail = stock_input.strip().split()
        code = tail[-1] if tail else stock_input.strip()
        inp = f"{name_override}({code})"
    else:
        inp = stock_input

    async def _run():
        return await analyze_stock(
            inp,
            save=not profile_only,
            refresh_business_profile=refresh_profile if refresh_profile else None,
            skip_bp_search=not with_search,
            phase1_no_mcp=not with_search,
            profile_only=profile_only,
        )

    return asyncio.run(_run())


def main(
    stock_input: str,
    with_search: bool = True,
    *,
    name_override: Optional[str] = None,
    refresh_profile: bool = False,
    profile_only: bool = False,
):
    """同步入口（兼容）。"""
    try:
        result = analyze_hk_stock(
            stock_input,
            with_search=with_search,
            name_override=name_override,
            refresh_profile=refresh_profile,
            profile_only=profile_only,
        )
        print("\n" + "=" * 60)
        if result.get("profile_only"):
            print(f"业务档案：{result.get('stock_name')} ({result.get('stock_code')})")
            pp = (result.get("phase0") or {}).get("profile_path") or ""
            print(f"路径：{pp}")
        else:
            print(f"港股研究完成：{result.get('stock_name')} ({result.get('stock_code')})")
            print(f"研报路径：{result.get('report_path')}")
        print("=" * 60)
        return result
    except Exception as e:
        _logger.error(f"[ERROR] 港股研究异常: {e}")
        import traceback

        traceback.print_exc()
        raise
