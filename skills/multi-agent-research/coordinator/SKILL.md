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
Phase0（公司研究员 — 生成骨架档案）
    ├── Tushare 拉取公司基础数据（基本信息 + 主营构成）
    └── 生成骨架 Markdown（默认跳过 LLM 填充；高质量流程见下方）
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

## Phase0 高质量档案流程（推荐）

由于 Python subprocess 无法继承 MCP daemon 环境，Phase0 LLM 联网填充会失败。
**推荐工作流**（生成最高质量档案）：

```bash
# Step 1：生成骨架（LLM 填充默认跳过）
python coordinator.py --refresh-profile 002602

# Step 2：主会话用 MiniMax MCP 联网搜索
mcporter call minimax.web_search query="世纪华通 2025年 业绩 营收 净利润"

# Step 3：把搜索结果手工写入档案文件
# 路径：reports/<代码>_<公司名>/business_profile/<代码>_<公司名>.md

# Step 4：Phase1/2 读取高质量档案，生成完整研报
python coordinator.py 002602
```

**说明：**
- `SKIP_PHASE0_LLM_FILL` 默认为 `"1"`（跳过 LLM 填充）
- 主会话 shell 调用 `mcporter call minimax.web_search` 100% 成功（不依赖 subprocess）
- Phase1/2 分析师读取高质量档案，研报整体质量大幅提升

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
