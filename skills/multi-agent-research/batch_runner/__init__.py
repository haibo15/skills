"""A股全量批量分析调度器（包）。入口：同级 `batch_runner.py` 或 `python -m batch_runner`。"""

from .cli import main

__all__ = ["main"]
