# Phase3 产出路径与模板 — 实现说明与检查清单

本文对应需求：**每只股票一个文件夹 `{代码}_{名称}`**，其下 `financials/`、`metrics/`、`reports/`、`meta.json`；跑完后更新 `reports/index.md`；研报模板使用 `report_generator/templates/template.md`（或通过 `REPORT_TEMPLATE_PATH` 覆盖）。

## 数据流（唯一入口：协调器）

```
coordinator.analyze_stock / main
  → run_phase1（get_fundamental_data 等）
  → run_phase2
  → file_ops.save_report
       1) _resolve_display_name（优先 Tushare basic_info.name）
       2) _persist_fundamental_archive
            → calculate_key_metrics(fund)
            → StockArchive(stock_code, display_name).save_quarterly_data(...)
              （增量：已存在 metrics 文件则跳过，见 archive.py）
       3) report_generator.generate(...)
            → _report_dir_for_stock → reports/{代码}_{名称}/reports/{代码}_{时间}.md
            → _load_template → report_generator/templates/template.md + build_report_vars_dict
       4) update_index → reports/index.md
```

**不要求**在代码里「写死」某只股票目录名；目录名由 **`basic_info.name`（或 `STOCK_INFO` / 用户输入）+ 代码** 动态组成，与示例 `300596_利安隆` 一致。

## 与需求对照

| 需求 | 实现位置 | 状态 |
|------|----------|------|
| `{代码}_{名称}/financials/{年}_Q{n}.json` | `archive.save_quarterly_data` | ✅ 由 `_persist_fundamental_archive` 调用 |
| `{代码}_{名称}/metrics/{年}_Q{n}_metrics.json` | 同上 | ✅ |
| `{代码}_{名称}/meta.json` | `StockArchive.init_meta` / `save_meta` | ✅ |
| `{代码}_{名称}/reports/{代码}_{时间}.md` | `generator._report_dir_for_stock` | ✅ |
| 生成后更新 `index.md` | `file_ops.update_index` | ✅ |
| `template.md` 参与渲染 | `helpers._load_template` + `_fill_template` | ✅ |
| 模板中「历史/合并」`{{tracking_summary}}` | `report_builder` + `StockArchive.build_tracking_summary` | ✅ 已接好（读本地 metrics） |

## 模板注意事项

- 占位符为 `{{变量名}}`，与 `build_report_vars_dict` 的键一致。
- 若新增章节，需同时改 `report_builder.build_report_vars_dict` 与 `report_generator/templates/template.md`。
- `bar_str`（评分条）已在 vars 中，模板未使用时可忽略或日后加入「评分明细」区。

## 运维提示

- 修改落盘逻辑后请 **提交 git**，避免本机已修复、他机仍用旧 `generator`（根目录扁平 md）。
- 勿在 skill 根目录添加 `fetch_*.py` / 临时 `data/*.csv`；财务 JSON 仅以 `reports/.../financials|metrics` 为准（见 `SKILL.md` 产出规范）。

## 可选后续

- [ ] `index.md` 中「综合评分」是否与组合经理 `port.decision.total_score` 完全一致（当前为 bull/bear 启发式）。
- [ ] 在 CI 或脚本中加一次「试跑 `save_report` mock」防止回归为扁平路径。
