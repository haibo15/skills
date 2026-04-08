"""
港股研究脚本 (hk_research.py)
===============================
薄入口：解析港股常用 CLI 后，调用与 A 股相同的 ``coordinator.analyze_stock``；
仅 Phase0/Phase1 在协调器内根据 ``is_hk_stock`` 分支（无 Tushare，基本面见 ``coordinator.hk.fundamental_data``）。

等价于手动执行::

    python coordinator/coordinator.py --with-search "小鹏集团-W(09868)"

（港股默认开启 Phase0 联网；``--no-search`` 对应 ``phase1_no_mcp`` + ``skip_bp_search``。）
"""

import os
import sys

_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)
sys.path.insert(0, _BASE_DIR)

from coordinator.hk.cli import parse_hk_cli

__all__ = ["main"]


def main() -> None:
    import asyncio

    from coordinator.coordinator import analyze_stock

    argv = sys.argv[1:]
    if not argv:
        print(
            """
Usage: python hk_research.py [options] <code 或 名称(代码)>
  --name <简称>          证券简称
  --no-search            关闭 mcporter 联网（Phase0/基本面/舆情/新闻摘要）
  --refresh-profile      只刷新 Phase0 业务档案，不生成研报
  示例: python hk_research.py --name "小鹏集团-W" 09868
"""
        )
        sys.exit(1)

    stock, with_search, name_override, refresh_profile, profile_only = parse_hk_cli(
        argv
    )

    if name_override:
        tail = stock.strip().split()
        code = tail[-1] if tail else stock.strip()
        stock_input = f"{name_override}({code})"
    else:
        stock_input = stock

    async def _run():
        return await analyze_stock(
            stock_input,
            save=not profile_only,
            refresh_business_profile=refresh_profile if refresh_profile else None,
            skip_bp_search=not with_search,
            phase1_no_mcp=not with_search,
            profile_only=profile_only,
        )

    result = asyncio.run(_run())
    if not result:
        sys.exit(1)
    print("\n" + "=" * 60)
    if result.get("profile_only"):
        print(f"业务档案：{result.get('stock_name')} ({result.get('stock_code')})")
        pp = (result.get("phase0") or {}).get("profile_path") or ""
        print(f"路径：{pp}")
    else:
        print(f"完成：{result.get('stock_name')} ({result.get('stock_code')})")
        print(f"研报：{result.get('report_path')}")
    print("=" * 60)


if __name__ == "__main__":
    main()
