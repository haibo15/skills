# Coordinator SPEC.md

## 1. 架构（2026-03-24 重构）

```
coordinator/
├── coordinator.py      # 主流程：analyze_stock + main（精简版，175行）
├── hk_research.py      # 港股入口（薄封装，实现见 hk/）
├── hk/                 # 港股子包：tushare、技术面、mcporter、搜索、Phase0/2、pipeline、cli
├── phase0.py           # Phase0：公司研究员 + MiniMax MCP 联网搜索 + LLM填充（默认跳过）
├── phase1.py           # Phase1：基本面 + 技术 + 情绪 + 新闻
├── phase2.py           # Phase2：多头 + 空头 + 风控 + 组合
├── file_ops.py         # 文件操作：parse_stock_input / save_report
├── quote_fallback.py    # Phase2 现价兜底（港股代码 .HK 时拉 hk_daily）
├── retry_policy.py      # 重试策略
├── logging_utils.py     # 日志配置
└── __init__.py
```

### 文件行数

| 文件 | 职责 | 行数 |
|------|------|------|
| `coordinator.py` | 主流程编排（Phase0/1/2 调用 + 整体调度）| ~175 |
| `phase0.py` | 公司研究员 + 联网搜索 + LLM填充（默认跳过）| ~303 |
| `phase1.py` | 基本面 + 技术 + 情绪 + 新闻 | ~161 |
| `phase2.py` | 多头 + 空头 + 风控 + 组合 | ~170 |
| `file_ops.py` | 解析输入 + 研报落盘 + 索引更新 | ~339 |
| `quote_fallback.py` | 风控/组合用现价解析 | ~131 |
| `hk_research.py` | 港股：hk_daily 技术面 + 联网基本面/新闻/情绪 + Phase2 + 研报 | （见脚本） |
| `retry_policy.py` | 重试上下文 + 指数退避 | ~173 |
| `logging_utils.py` | 日志初始化 | ~63 |

---

## 2. 执行流程

```
用户请求
    ↓
parse_stock_input() 解析代码+名称
    ↓
工作日北京时间 15:00–17:30 且未设 SKIP_MINIMAX_PEAK_GATE？→ 中止，返回 user_message
    ↓
get_effective_max_concurrency() → 决定并发数
    ↓
Phase0（公司研究员）
    ├── Tushare 拉取基础数据（基本信息 + 主营构成）
    ├── 生成骨架 Markdown
    └── LLM 填充（默认跳过；高质量流程见下方）
    ↓
Phase1（基本面优先，失败则整单终止）
    ├── 基本面（串行，带重试）
    ├── 技术 + 情绪（max_concurrency=2 时并行）
    └── 新闻（串行，Phase1最后；情绪触发 429 后冷却 5s）
    ↓
Phase2（基本面成功才进入）
    ├── 现价解析（quote_fallback.resolve_current_price）
    ├── 多头 + 空头（max_concurrency=2 时并行）
    ├── 风控（串行，需现价）
    └── 组合经理（串行，需现价）
    ↓
Phase3（仅基本面成功时）
    └── save_report() → 生成 Markdown 研报
```

---

## 3. Phase0 高质量档案流程

由于 Python subprocess 无法继承 MCP daemon 环境，直接在 `phase0.py` 内调用 `mcporter call minimax.web_search` 会失败。
因此 Phase0 LLM 填充**默认跳过**，高质量档案通过以下流程注入：

```
Step 1: python coordinator.py --refresh-profile <code>
        → phase0 生成骨架（0.2s，不浪费 token）

Step 2: 主会话 mcporter call minimax.web_search query="<公司名> 2025年 业绩"
        → 主会话 shell 100% 成功

Step 3: 手工将搜索结果写入档案文件
        → reports/<code>_<name>/business_profile/<code>_<name>.md

Step 4: python coordinator.py <code>
        → Phase1/2 读取高质量档案，生成完整研报
```

---

## 4. 并发调度与 MiniMax 高峰拦截

| 条件 | max_concurrency |
|------|----------------|
| `FORCE_SERIAL=true` | 1 |
| 其他 | 2 |

**工作日北京时间 15:00–17:30**：直接**中止任务**，返回 `user_message`（`abort_reason=minimax_peak_window`）。

**Phase1 内**：技术 + 情绪并行；新闻单独串行（避免与情绪同时打 Tavily 触发 429）
**Phase2 内**：多头 + 空头并行；风控 + 组合串行（均依赖现价）

---

## 5. 容错策略

### 基本面失败 → 整单终止
`get_fundamental_data` 重试用尽仍失败 → 不跑 Phase2/Phase3，不写研报

### 其他 agent → 最多3次重试
- 重试条件：超时 / 连接失败 / HTTP 429/5xx
- 策略：指数退避
- 仅重跑当前节点，不级联重试

### Tavily 429 冷却
- 触发：Phase1 中**情绪或新闻**任一步检测到 Tavily 限流（HTTP 429）
- 动作：新闻跑之前若 `ctx.tavily_429_hits > 0` 则强制冷却 5s（`TAVILY_POST_429_COOLDOWN_SEC` 可配置）
- 原因：避免连续无脑打 Tavily

### Phase0 MiniMax MCP 失败
- Python subprocess 继承不到 MCP daemon，`mcporter call` 直接调用通常失败
- 解法：主会话手动注入高质量数据（见上方流程）

---

## 6. 研报落盘

- 路径：`reports/<SZ/SH代码>_<名称>/reports/<代码>_<时间>.md`
- 同时更新 `reports/reports_index.json` 索引
- 基本面失败时不生成研报（`report_path` 为空）

---

## 7. 港股研究（`hk_research.py` 与 `coordinator.py` 同一套流程）

港股与 A 股共用 **`coordinator.analyze_stock`**：Phase0 → Phase1 → Phase2 → Phase3。  
在 **`phase0.py` / `phase1.py`** 内用 **`is_hk_stock`**（`coordinator/market_kind.py`）分支：

- **Phase0**：不走 Tushare 公司研究员，改为 `coordinator.hk.phases.run_phase0`（mcporter + 业务档案落盘）。
- **Phase1**：基本面仅调用 **`coordinator.hk.fundamental_data`**（联网 mock）；技术 / 情绪 / 新闻走 `hk/technical_bundle.py`、`hk/search_data.py` 等（雪球 + mcporter）。
- **Phase2/3**：与 A 股相同（多头、空头、风控、组合、`save_report`）。

独立脚本 **`coordinator/hk_research.py`** 只负责解析 `--name` / `--no-search` / `--refresh-profile` 并传入 `analyze_stock`（港股默认 `--with-search` 等价：`skip_bp_search=False`）。

- **环境变量**：`HK_STOCK_NAME`；`MCPORTER_CMD`；`XQ_A_TOKEN`（雪球）。

### CLI 摘要

| 参数 | 说明 |
|------|------|
| `--no-search` | 关闭 mcporter 联网（简称推断、基本面/新闻联网摘要等）；雪球 HTTP 与脚本仍可用 |
| `--name <简称>` | 显式证券简称 |
| `--refresh-profile` / `--refresh-bp` | 仅刷新 Phase0 业务档案（强制重写 `business_profile/*.md`），**不生成研报**（与 `coordinator.py` 行为一致） |

默认若 `reports/<HK…>_<简称>/business_profile/*.md` 已存在则 **Phase0 直接复用磁盘档案**（省 token）；需强制重写时用 `--refresh-profile`。

研报中情绪面曾误显示「Tavily 0 条」：港股情绪 payload 已对齐 A 股结构（`data.social_sentiment` / `data.xueqiu_sentiment`），展示为 MiniMax 联网 + 雪球；若仍为「无有效条目」，请查 `mcporter` 日志与 `XQ_A_TOKEN`、Node/Playwright 雪球脚本。

---

## 8. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-04-08 | 新增 `hk_research.py`：港股独立投研入口 |
| 2026-03-20 | 重构拆分：logging/file_ops/retry/coordinator |
| 2026-03-20 | 自适应调度：工作日高峰/非高峰分时段并发控制 |
| 2026-03-20 | Tavily 429 冷却机制，防止限流 |
| 2026-03-21 | 新闻始终串行，避免与情绪同时打 Tavily |
| 2026-03-22 | 429 冷却与 agent 对齐；Phase2 顺序与代码一致 |
| 2026-03-24 | 重构拆分 phase0.py / phase1.py / phase2.py |
| 2026-03-24 | Phase0 LLM 填充默认跳过；主会话 MiniMax MCP 搜索注入高质量档案 |
