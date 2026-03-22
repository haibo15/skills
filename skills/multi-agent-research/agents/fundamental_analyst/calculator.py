"""
基本面分析师 - 指标计算（聚合入口）

实现已拆分为：
- ``key_metrics`` — ``calculate_key_metrics``
- ``financial_score`` — ``calculate_financial_score`` / ``score_fundamental_from_fund`` / ``fundamental_score_result``
- ``report_formats`` — ``format_forecast`` / ``format_express``
- ``calculator_enrichment`` — 现金流/负债、预告快报对齐等

本文件保留同名导出，兼容 ``from .calculator import ...``。
"""

from .calculator_enrichment import enrich_auxiliary_metrics
from .financial_score import (
    calculate_financial_score,
    fundamental_score_result,
    score_fundamental_from_fund,
)
from .key_metrics import calculate_key_metrics
from .report_formats import format_express, format_forecast

__all__ = [
    "calculate_key_metrics",
    "calculate_financial_score",
    "fundamental_score_result",
    "score_fundamental_from_fund",
    "format_forecast",
    "format_express",
    "enrich_auxiliary_metrics",
]
