"""
报告生成器 (Report Generator)
=================================
模块划分:
- generator.py: 入口 ``generate()``
- report_builder.py / report_builder_vars.py / report_builder_sections.py: 模板变量与各章节文本
- report_scoring.py: ``resolve_scoring`` 综合分（与组合经理一致）
- helpers.py: safe / eval / 模板加载

使用方式:
    from report_generator.generator import generate
"""
