# Report Generator SPEC.md

## 1. 架构

```
report_generator/
├── generator.py               # 入口：generate() → 渲染模板 + 写文件
├── report_builder_vars.py     # 模板变量组装（build_report_vars_dict）
├── report_builder_sections.py # 章节片段（预告/风险列表/情绪展示/评分条）
├── report_builder.py          # 兼容导出（re-export build_report_vars_dict）
├── report_scoring.py          # 综合分解析（resolve_scoring）
├── helpers.py                 # 模板加载/规范代码/safe填充
├── time_utils.py              # now_shanghai()
├── stock_archive.py            # 历史财务存档（StockArchive 类）
├── archive.py / archive_*.py   # 存档子模块
└── archive_periods.py          # 季度分期
```

### 文件行数

| 文件 | 职责 |
|------|------|
| `generator.py` | 入口，读模板，渲染，写文件 |
| `report_builder_vars.py` | 组装所有模板变量 |
| `report_builder_sections.py` | 预告/风险/情绪/评分条等片段 |
| `report_scoring.py` | 综合分解析（优先 port 传入，否则现场算）|
| `stock_archive.py` | 历史财务存档（协调器侧）|
| `helpers.py` | 模板加载/规范代码/\_fill_template |

---

## 2. 执行流程

```
generate(stock_code, stock_name, fund, tech, ...)
    ↓
build_report_vars_dict(...)      # 组装所有模板变量
    ├── resolve_scoring()         # 综合分（优先 port.total_score，否则现场算）
    ├── build_forecast_section()  # 业绩预告
    ├── build_sentiment_display() # 情绪展示（Tavily + 雪球）
    ├── build_core_risks_text()  # 风险列表
    └── build_tracking_summary()  # 历史追踪摘要
    ↓
_fill_template(template, vars)   # 渲染
    ↓
写文件 → reports/<规范代码>_<名称>/reports/<规范代码>_YYYYMMDD_HHMM.md
```

---

## 3. 规范代码（目录命名）

| 市场 | 格式 | 示例 |
|------|------|------|
| A股上交所 | `SH` + 代码 | `SH600519` |
| A股深交所 | `SZ` + 代码 | `SZ002602` |
| 港股 | `xxx.HK` | `00700.HK` |
| 美股 | `xxx.US` | `TSLA.US` |

---

## 4. 综合评分公式

```
综合评分 = 基本面×25% + 技术面×20% + 情绪面×15% + 新闻面×15%
          + 多头×12.5% + (100−空头)×12.5%
```

**决策优先级**：`port["decision"]["total_score"]`（Phase2 已算好）> 现场计算

---

## 5. 决策阈值

| 综合分 | 决策 |
|--------|------|
| ≥80 | 🟢 强烈买入 |
| 65–79 | 🟢 买入 |
| 50–64 | 🟡 持有 |
| 35–49 | 🟠 减仓 |
| <35 | 🔴 卖出 |

---

## 6. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-20 | 首次重构拆分 |
| 2026-03-21 | resolve_scoring 优先采用 port.total_score；情绪展示改为 Tavily+雪球 |
