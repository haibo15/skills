"""
研报构建：从各 agent 输出组装模板变量、章节 Markdown。

实现拆分为：
- ``report_builder_sections``：业绩预告、多空摘要片段、维度状态、情绪展示、评分条、监控计划
- ``report_builder_vars``：``build_report_vars_dict`` 主流程
"""

from __future__ import annotations

from .report_builder_vars import build_report_vars_dict

__all__ = ["build_report_vars_dict"]
