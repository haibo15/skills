"""
协调器 (Coordinator)
=====================
模块划分 (2026-03-24 重构):

- coordinator.py: 主入口 (analyze_stock / main) — 175行，精简
- phase0.py: Phase 0 — 公司研究员 + 联网搜索 + LLM填充
- phase1.py: Phase 1 — 基本面 + 技术 + 情绪 + 新闻
- phase2.py: Phase 2 — 多头 + 空头 + 风控 + 组合
- logging_utils.py: 日志配置
- file_ops.py: 文件操作
- quote_fallback.py: 行情兜底
- retry_policy.py: 重试策略

使用方式:
    from coordinator.coordinator import main, analyze_stock
    from coordinator.phase0 import run_phase0
    from coordinator.phase1 import run_phase1
    from coordinator.phase2 import run_phase2
"""
