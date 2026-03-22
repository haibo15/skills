"""
基本面分析师 (Fundamental Analyst)
===================================
模块划分 (2026-03-20 重构, 2026-03-21 calculator 再拆分):
- agent.py: 主入口 main()
- data_fetcher.py: Tushare 数据获取
- calculator.py: 聚合导出（兼容旧 import）
- key_metrics.py / financial_score.py / report_formats.py / calculator_enrichment.py
- industry_percentile.py: 同行业估值分位
- metrics.py: 底层工具函数

使用方式:
    from agents.fundamental_analyst.agent import main
    from agents.fundamental_analyst import get_fundamental_data
"""

from .agent import main
from .data_fetcher import get_fundamental_data
from .calculator import (
    calculate_financial_score,
    calculate_key_metrics,
    format_express,
    format_forecast,
)

__all__ = [
    "main",
    "get_fundamental_data",
    "calculate_key_metrics",
    "calculate_financial_score",
    "format_forecast",
    "format_express",
]
