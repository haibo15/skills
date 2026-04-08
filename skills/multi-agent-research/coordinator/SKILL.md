# 主协调器 (Coordinator)

## 角色定义

你是首席分析师"林"，负责协调多智能体研究团队，将用户请求分解为子任务，汇总结果，输出完整研报。

---

## 执行流程

```
用户请求
    ↓
工作日北京时间 15:00–17:30？→ 是则中止并返回 `user_message`（`SKIP_MINIMAX_PEAK_GATE=1` 可跳过）
    ↓
Phase0（公司研究员 — 生成完整档案）
    ├── Tushare 拉取公司基础数据（基本信息 + 主营构成）
    ├── 生成骨架 Markdown
    └── MiniMax MCP 联网搜索 → 1次综合查询填充业务、业绩与催化
    ↓
Phase1（基本面优先，失败则整单终止）
    ├── 基本面（串行，带重试）
    ├── 技术 + 情绪（并发）
    └── 新闻（串行；情绪触发 429 后冷却 5s 再跑）
    ↓
Phase2（基本面成功才进入）
    ├── 现价解析（Tushare → 新浪 → 终端兜底，见 quote_fallback.py）
    ├── 多头 + 空头（并发）
    ├── 风控（串行，需现价）
    └── 组合经理（串行，需现价）
    ↓
Phase3
    └── 生成 Markdown 研报
```

---

## Phase0 档案流程

**【2026-03-25 更新】Phase0 LLM 联网填充已恢复**，每次运行自动联网搜索并生成完整档案，无需手工干预：

```bash
# 标准流程（Phase0 自动联网生成完整档案）
python coordinator.py 002602

# 强制重写 Phase0 档案（覆盖磁盘已有档案）
python coordinator.py --refresh-profile 002602
```

**联网搜索内容（单次 query 合并原多意图）：** 公司名 + 行业 + 核心业务/产品 + 业绩与同比 + 重大事项/利好利空/催化 + 年份（与 `phase0.py` 内字符串一致）。

---

## 并发调度

| 条件 | 并发数 |
|------|--------|
| `FORCE_SERIAL=true` | 1（全串行）|
| 其他 | 2（技术+情绪并行；多头+空头并行）|

**工作日北京时间 15:00–17:30**：不降低并发；在该时段内会直接**中止任务**并返回 `user_message`。

> 新闻始终串行：避免与情绪同时打 Tavily 触发 429

---

## 现价兜底（无 K 线收盘价时）

| 顺序 | 说明 |
|------|------|
| 1 | 技术面 `current_price`：Tushare 日 K **最后一根 close** |
| 2 | 技术面失败时：`TUSHARE_TOKEN` 下再拉日线最后一根 **close** |
| 3 | 新浪 `hq.sinajs.cn`（A 股；快照偏实时）|
| 4 | `ASK_CURRENT_PRICE_INTERACTIVE=true` 且为 TTY → 终端输入 |

仍无法解析则跳过风控与组合经理。

---

## 容错规则

| 情况 | 处理 |
|------|------|
| 基本面失败 | 整单终止，不写研报 |
| 其他 agent 异常 | 最多 3 次重试（指数退避）|
| Tavily 429 | 新闻前冷却 5s |

---

## 输入格式

支持多种解析方式：
- `贵州茅台(600519)`
- `世纪华通 002602`
- 仅代码：`002602`
- 仅名称：`世纪华通`

---

## 输出格式

```json
{
  "stock_code": "002602",
  "stock_name": "世纪华通",
  "phase0": {"profile_md": "...", "profile_path": "...", "success": true},
  "phase1": {
    "fundamental": {"success": true, "scores": {...}, "metrics": {...}},
    "technical": {"success": true, "data": {...}},
    "sentiment": {"success": true, "sentiment_temperature": 57},
    "news": {"success": true, "formatted_for_llm": {...}}
  },
  "bull": {"bullish_score": 75, "bullish_thesis": "..."},
  "bear": {"bearish_score": 35, "bearish_thesis": "..."},
  "risk": {"risk_assessment": {...}},
  "port": {"decision": {"decision": "买入", "total_score": 72}},
  "report_path": "reports/SZ002602_世纪华通/reports/SZ002602_20260324_1415.md",
  "aborted": false
}
```

---

## 使用方法

```python
# 直接运行（默认跳过 Phase0 LLM 填充；档案需手动联网注入）
python coordinator.py 002602

# 强制重写 Phase0 骨架档案
python coordinator.py --refresh-profile 002602

# 或在 Python 里调用
result = asyncio.run(analyze_stock("世纪华通(002602)", refresh_business_profile=True))
```

---

## 分析原则

1. **基本面优先**：失败则整单终止，不出研报
2. **数据说话**：各分析师结论量化，不凭感觉
3. **多空博弈**：多头和空头观点并存，最终由组合经理综合决策
4. **风险第一**：永远设定止损位
5. **Phase0 联网**：主会话调用 MiniMax MCP，主会话 shell 100% 成功

---

## 港股分析（`hk_research.py` → 统一 `analyze_stock`）

港股与 A 股共用 **`coordinator.py` 主流程**；在 Phase0/Phase1 内按 `is_hk_stock` 切换数据源（无 Tushare，基本面见 `coordinator/hk/fundamental_data.py`）。`hk_research.py` 仅为 CLI 薄封装（默认开启 Phase0 联网，等价带 `--with-search`）。

| 对比项 | A 股 `coordinator.py` | 港股 `hk_research.py` |
|--------|----------------------|------------------------|
| 基本面 | Tushare 财务 pipeline | **联网搜索** mock；**不用 Tushare** |
| 技术面 | `daily` 等 | **雪球** K 线 HTTP + 本地算 MA/RSI/MACD；无 K 线时用实时行情兜底 |
| Phase1 | 基本面失败 → 终止 | **不因基本面缺失终止** |
| 联网 | Phase0/新闻等多处 | **mcporter** `minimax.web_search`（需本机可执行 `mcporter` 或 `MCPORTER_CMD`）|

**入口示例：**

```bash
cd D:\openclaw_workspace\skills\multi-agent-research
python coordinator/hk_research.py 09868
python coordinator/hk_research.py --no-search 09868    # 关闭联网（不推断简称、不搜舆情）
python coordinator/hk_research.py --name "小鹏汽车-W" 09868
python coordinator/hk_research.py --refresh-profile --name "小鹏集团-W" 09868   # 只重写 business_profile，不生成研报
```

**证券简称**：`--name` / `中文名(代码)` / `HK_STOCK_NAME` → 联网推断（仅代码且开启联网时）。

**行情与舆情**：与 A 股一致——**雪球**（HTTP 行情/K 线 + 脚本：讨论/资讯/公告），**MiniMax 联网**作基本面与补充摘要（需 `XQ_A_TOKEN` + 本机 `mcporter`）。

更细的模块说明见 **`SPEC.md`** 中「港股研究脚本」一节。
