"""港股研究子模块（由 ``hk_research.py`` 入口调用）。"""

from coordinator.hk.pipeline import analyze_hk_stock, main

__all__ = ["analyze_hk_stock", "main"]
