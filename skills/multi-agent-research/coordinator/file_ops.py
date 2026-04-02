"""
Coordinator - 文件操作（兼容层）
================================
对外仍从 `coordinator.file_ops` 导入；实现已按功能拆分到子模块。

- paths: 技能根目录与 reports 路径
- stock_input: 股票解析、stock_list 缓存、显示名解析
- index_ops: reports/reports_index.json（由 update_index / 全量 rebuild 维护）
- manifest_ops: batch_manifest_*.json
- report_persistence: 研报生成、存档、索引/manifest 联动
- json_utils: 安全读 JSON
"""

from coordinator.index_ops import update_index
from coordinator.json_utils import load_json_safe as _load_json
from coordinator.manifest_ops import update_manifest_for_stock
from coordinator.report_persistence import save_report
from coordinator.stock_input import (
    STOCK_INFO,
    _resolve_display_name,
    parse_stock_input,
)

__all__ = [
    "STOCK_INFO",
    "_load_json",
    "_resolve_display_name",
    "parse_stock_input",
    "save_report",
    "update_index",
    "update_manifest_for_stock",
]
