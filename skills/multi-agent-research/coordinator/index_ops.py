"""
研报索引：写入 reports/reports_index.json（原 index.md 已弃用）。

增量更新见 coordinator.reports_index_json.update_reports_index；
全量重建见 batch_runner.manifest.rebuild_index → rebuild_reports_index_from_disk。
"""

from coordinator.reports_index_json import update_reports_index

# 兼容 report_persistence / file_ops 等处的 update_index 导入名
update_index = update_reports_index
