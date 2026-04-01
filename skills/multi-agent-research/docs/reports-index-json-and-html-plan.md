# 研报索引：`reports_index.json` + 静态 HTML（替代 `index.md`）

> **状态**：**阶段性已落地** — `reports_index.json` 可由脚本从当前 `index.md` 生成；`reports/index.html` 已提供（板块筛选 + 搜索）。**尚未**修改 `coordinator/index_ops.py` / `rebuild_index()`：跑任务期间仍会照常写 `index.md`；待任务结束后可把新增内容合并进 JSON，再改为「只写 JSON」并停用 md。  
> **目标**：用 `reports_index.json` 承载「给人看的历史研报索引」，由现有写 `index.md` 的同一逻辑同步维护；再用固定 **HTML 壳** 通过 `fetch` 读 JSON 展示（按市场分板块 + 搜索）。**不再生成 `index.md`**（或仅过渡期保留）。

### 已提供的文件与命令

| 文件 | 说明 |
|------|------|
| `reports/reports_index.json` | 由 `scripts/build_reports_index_from_index_md.py` 从 `index.md` 解析生成 |
| `reports/index.html` | 静态页，`fetch('reports_index.json')`；需在 `reports/` 下起 HTTP 服务后访问 |
| `scripts/build_reports_index_from_index_md.py` | 维护用：更新 md 后重新运行以刷新 JSON |

```bash
# 在技能根目录 multi-agent-research 下
py scripts/build_reports_index_from_index_md.py
```

```bash
# 安装一次：Markdown → HTML（服务端渲染，GitHub 风格样式）
pip install -r scripts/requirements-serve.txt

# 浏览索引 + 点击研报（.md 在浏览器内渲染为 HTML，非下载）
py scripts/serve_reports.py
# 浏览器打开 http://127.0.0.1:8765/index.html
# 样式 CSS 使用仓库内 reports/assets/github-markdown.min.css，无需联网。

# 无 Markdown 库时仍可用，会回退为源码 <pre>；或强制源码：py scripts/serve_reports.py --plain
```

---

## 1. 背景与问题

| 数据源 | 用途 | 历史研报链接 |
|--------|------|----------------|
| `reports/batch_manifest_*.json`（5 个） | 批跑状态、程序标注；每只股票通常一条 `report_path` 等 | **不承载**完整时间线索引 |
| `reports/index.md` | 人读：按股票分组、组内时间倒序、多条链接 | **承载**历史行（与 manifest 互补） |

单文件 `index.md` 行数极大时，编辑器打开卡顿。改为 **JSON + 轻量 HTML** 可避免在 IDE 里打开巨型 Markdown。

---

## 2. 推荐方案（与先前讨论一致）

1. **新增** `reports/reports_index.json`（或拆成多文件，见下文），**结构与当前 `index.md` 所表达的信息等价**（股票维度 + 多条历史记录）。
2. **实现位置**：在**当前维护 `index.md` 的同一代码路径**中，**同时写入** `reports_index.json`（或只写 JSON、不再写 md）。  
   - 增量追加逻辑见：`coordinator/index_ops.py` 中 `update_index()`（每次研报生成后追加一行）。
   - 全量重建逻辑见：`batch_runner/manifest.py` 中 `rebuild_index()`（从磁盘扫描重建索引；实现时需注意与增量语义是否一致，见 §5）。
3. **静态 HTML**：仓库内放 **不随数据变化的壳页面**（如 `reports/index.html` 或 `reports/viewer/index.html`），用 JavaScript `fetch()` 加载：
   - 5 个 `batch_manifest_*.json`（板块/状态，可选）；
   - `reports_index.json`（历史链接与表格字段）。
4. **更新节奏**：batch / 单次研报跑完后更新 **manifest + `reports_index.json`**；**HTML 文件无需重新生成**，浏览器刷新即可。

---

## 3. `reports_index.json` 建议形态（示例）

以下为示意字段，落地时可微调，但应能覆盖当前表格列：

```json
{
  "schema_version": 1,
  "updated_at": "2026-03-30T12:00:00+08:00",
  "entries": [
    {
      "market": "北交所",
      "stock_code_plain": "920964",
      "display_code": "BJ920964",
      "display_name": "润农节水",
      "rows": [
        {
          "time_shanghai": "2026-03-30 10:39",
          "relative_link": "BJ920964_润农节水/reports/BJ920964_20260330_1039.md",
          "overall_score": 50.5,
          "decision": "持有",
          "bull": 53.0,
          "bear": 50.0,
          "risk_level": "中"
        }
      ]
    }
  ]
}
```

要点：

- **`market`**：与五个 manifest 的市场名一致，便于 HTML 分五个 Tab/板块。
- **`rows`**：按时间**倒序**（新在前），与现有 `index.md` 习惯一致。
- **`relative_link`**：相对 `reports/` 的路径，与 `index_ops._relative_path_for_index()` 的语义对齐，便于和现有链接一致。
- 若单文件过大，可拆为 `reports_index_沪市主板.json` 等 5 个文件，HTML 分次 `fetch`（首屏更快）。

---

## 4. 静态 HTML 与「自动更新」

| 问题 | 说明 |
|------|------|
| HTML 要不要每次生成？ | **不必**。壳页面固定；数据更新只改 JSON。 |
| 浏览器 `fetch` 本地文件 | 用 `file://` 打开 HTML 时，多数浏览器对本地 JSON 的 `fetch` **有限制**。推荐：**本地起一个静态服务**（如 `python -m http.server` 在 `reports` 或项目根），或用 VS Code Live Server。 |
| 跨域 | 同目录下相对路径 `fetch('./reports_index.json')` 在同源下无 CORS 问题。 |

---

## 5. 实现时需对齐的两条代码路径

实现前在仓库内确认（路径以技能根为准）：

| 能力 | 文件 | 函数 | 说明 |
|------|------|------|------|
| 增量索引 | `coordinator/index_ops.py` | `update_index()` | 每篇研报生成后追加；需在写 md 的同一分支**并行写 JSON**（或改为只写 JSON）。 |
| 全量重建 | `batch_runner/manifest.py` | `rebuild_index()` | 从各股票目录下 `reports/*.md` 扫描；当前实现偏「每文件夹取最新一条」拼装，与 `index_ops` 的「多历史行」可能不一致——迁移时要统一规则：**重建 JSON 是否应扫描文件夹内全部 md 并排序**，以与历史索引一致。 |

调用链可从 `coordinator/file_ops.py`、`grep update_index` / `rebuild_index` 继续追踪。

---

## 6. JSON 体积与性能

- 全市场数千条、每条数百字节量级，**单 JSON 通常可接受**；若变慢，再按市场拆文件或只保留列表必要字段。
- HTML 侧：前端内存过滤即可；超大时再考虑分页或 Web Worker。

---

## 7. 落地步骤建议（稍后执行）

1. 冻结一版当前 `index.md` 作对照（可选）。
2. 定义 `reports_index.json` 的 `schema_version` 与字段。
3. 在 `update_index()`（及必要时 `rebuild_index()`）中写入 JSON；单元测试或小样本对比 **md 与 json 行数/链接**。
4. 新增静态 `index.html`（搜索框 + 五个板块过滤），联调静态服务访问。
5. 更新 `README.md` / `docs/multi-agent-research-technical.md` 中对「索引」的说明；模板中提及 `index.md` 的文案改为「索引 JSON + HTML」。
6. **停止写入 `index.md`**（或保留开关一段时间），删除/归档巨型 `index.md` 视仓库策略而定。

---

## 8. 相关文件索引（便于检索）

- `coordinator/index_ops.py` — 分组索引追加  
- `batch_runner/manifest.py` — `rebuild_index()` 全量重建 md  
- `reports/batch_manifest_*.json` — 五市场 manifest  
- `report_generator/templates/template.md` — 仍可能提到 `index.md`，后续需改文案  

---

*文档创建：配合「批跑进行中、暂缓改代码」的约定，仅作设计与实现备忘。*
