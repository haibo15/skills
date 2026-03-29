"""
batch_runner.py — A股全量批量分析调度器（入口）
================================================
实现代码在同级目录 `batch_runner/` 包内。

用法与说明见包内模块文档或 README；示例：

    python batch_runner.py --codes 600519,000858,300750
    python batch_runner.py --pick 50 --manifest 创业板
    python batch_runner.py --manifest 科创板 --all-incomplete
    python batch_runner.py --all
    python batch_runner.py --status
"""

from batch_runner.cli import main

if __name__ == "__main__":
    main()
