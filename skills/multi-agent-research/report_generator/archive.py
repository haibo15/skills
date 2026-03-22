"""
股票历史数据存档模块 (Stock Archive)
====================================
每次分析后将基本面数据持久化到磁盘，实现历史追踪和增量更新。

更新 (2026-03-20):
- 新增模块：从 Tushare 获取数据后自动存档
- 支持增量更新：只存档新季度，不重复覆盖
- 支持历史加载：直接读磁盘获取近8期季度数据

实现拆分为：
- ``archive_paths``：reports 目录与个股文件夹
- ``archive_periods``：季度标识解析
- ``archive_news``：新闻快照写入与保留策略
- ``archive_metrics_compute``：历史季度指标计算
- ``stock_archive``：``StockArchive`` 类

目录结构:
    reports/
      SZ002602_世纪华通/
        meta.json
        financials/
          2025_Q3.json
        metrics/
          2025_Q3_metrics.json
        reports/
        news/
"""

from report_generator.archive_news import save_news_snapshot
from report_generator.stock_archive import StockArchive

__all__ = ["StockArchive", "save_news_snapshot"]
