# 新闻分析师增强 — 制作计划

**状态**：已实现（v1）  
**创建日期**：2026-03-21  
**范围**：公告粗粒度、Tavily 多查询合并去重、雪球「资讯」、分时间窗口；**不包含**打分体系重构。

---

## 目标

| 序号 | 内容 | 说明 |
|------|------|------|
| 1 | 雪球公告 | 脚本 `xueqiu_announcements.js`，**标题级**粗粒度分析（已移除 Tushare `anns_d`） |
| 2 | Tavily | 多轮查询 + 合并去重，**提升覆盖面**；实现复杂度低（纯 Python，无新依赖） |
| 3 | 雪球资讯 | **独立脚本** `agents/news_analyst/scripts/xueqiu_news.js`，与情绪脚本共用 `XQ_A_TOKEN` + Playwright 思路，不复用讨论流接口 |
| 4 | 时间窗口 | **分源配置**：公告 / Tavily / 雪球各自 `days`，不统一为单一 `days` |
| 5 | 打分 | **延后**（本计划不实现） |

---

## 实现要点

### 1. 公告（雪球）

- 使用 `xueqiu_announcements.js` + `announcement_days` 过滤；`data.announcements` 为 `{title, url, ann_date, source: xueqiu}`。
- 已移除 Tushare `anns_d`。

### 2. Tavily 多查询与去重

- **查询模板**：在现有「公司名 + 股票 + 新闻 + 年」基础上，增加变体（如 `公司名 公告 业绩`、`代码 A股` 等），避免只命中第一条关键词。
- **合并**：每轮 `max_results` 取满后 extend 到总列表。
- **去重**：
  - 优先按 **URL**（Tavily 返回的 `url`）；
  - 无 URL 时按 **规范化标题**（去空白、截断）字符串去重。
- **上限**：合并后 cap（如 40 条）防止体量过大。

### 3. 雪球「资讯」脚本

- **路径**：`agents/news_analyst/scripts/xueqiu_news.js` + `package.json`（依赖与情绪脚本一致：`playwright-extra`、`stealth`）。
- **环境变量**：`XQ_A_TOKEN`（与情绪分析师相同）。
- **策略**：
  1. 在已登录 Cookie 的浏览器上下文中，对雪球个股接口发起 `fetch`（与 `xueqiu_search.js` 同源），优先使用 **`source=news`** 的 `symbol/search/status.json`；若结构异常再 **DOM 兜底**（打开个股页 → 点击「资讯」→ 抽取列表）。
  2. 输出 JSON：`items[]`（`title`, `text`, `time`, `url` 若有）、`fetch_error`。
- **过滤**：按 **`xueqiu_days`** 截断（在 Python 侧或脚本内用时间戳过滤）。

### 4. 分时间窗口（Python API）

- `get_news_data(..., announcement_days=60, tavily_days=30, xueqiu_days=14)`（默认值可再调）。
- 返回结构里写明各源：`windows: { announcement_days, tavily_days, xueqiu_days }`，便于下游与 SKILL 描述一致。

### 5. 数据落盘与 `agent.py`

- `result["data"]["xueqiu_news"]`：列表或错误信息。
- Tavily 结果写入 `data["news"]`（已去重合并）。
- **情感分析**：仍沿用现有 `analyze_news_sentiment`（雪球资讯可并入 `news` 文本池或单独字段；为减少行为变更，先**并入 Tavily 新闻列表**参与同一套关键词统计，或单独字段仅展示 —— 实现时以「最小改动」为准：先单独字段 + 可选合并）。

---

## 验收

- [x] `agent.py` 可跑通；无 Tavily / 无雪球 Token 时优雅降级。
- [x] Tavily 多查询合并去重（默认 cap 40）。
- [x] `xueqiu_news.js` + `XQ_A_TOKEN` 拉取资讯（`api_news` 或 `api_all_filtered` 等 mode）。
- [x] 返回中含 `windows`（`announcement_days` / `tavily_days` / `xueqiu_days`）。

---

## 风险与依赖

- 雪球 WAF 与页面改版：脚本需与情绪脚本一样依赖 **有效 Cookie**；若接口变更，需更新 `xueqiu_news.js` 中的 URL 或 DOM 选择器。
- Node 依赖：在 `agents/news_analyst/scripts` 执行 `npm install` 后方可运行资讯脚本。

---

## 新闻轻量存档（补充）

- 路径：`reports/{代码}_{名称}/news/news_YYYYMMDD_HHMM.json`（与 `financials/` 并列；A 股 `{代码}` 为 `SH######`/`SZ######`）。
- 内容：`items[]` 含 `date`、`channel`（announcement/tavily/xueqiu）、`title`、`snippet`、`url`。
- 保留：`NEWS_SNAPSHOT_MAX_AGE_DAYS`（默认 7）、`NEWS_SNAPSHOT_MAX_FILES`（默认 10）；`NEWS_SNAPSHOT_DISABLE=1` 关闭。
- 实现：`report_generator.archive.save_news_snapshot` + `get_news_data(persist_snapshot=...)`。

## 后续（不在本计划）

- 多源加权打分、时间衰减、去重「同一条新闻」跨公告与媒体。
