# Coordinator SPEC.md

## 1. 架构

```
coordinator/
├── coordinator.py      # 主流程：Phase1 + Phase2 + analyze_stock
├── file_ops.py         # 文件操作：parse_stock_input / save_report
├── quote_fallback.py   # Phase2 现价兜底（技术面 → Tushare → 新浪 → 终端）
├── retry_policy.py     # 重试策略：RetryContext / run_thread_with_retries
├── logging_utils.py    # 日志配置
└── __init__.py
```

### 文件行数

| 文件 | 职责 |
|------|------|
| `coordinator.py` | Phase1/Phase2 编排 + 自适应调度 |
| `file_ops.py` | 解析输入 + 研报落盘 + 索引更新 |
| `quote_fallback.py` | 风控/组合用现价解析 |
| `retry_policy.py` | 重试上下文 + 指数退避 + `_tavily_429` 软失败打标 |
| `logging_utils.py` | 日志初始化 |

---

## 2. 执行流程

```
用户请求
    ↓
parse_stock_input() 解析代码+名称
    ↓
工作日北京时间 15:00–17:30 且未设 SKIP_MINIMAX_PEAK_GATE？→ 中止，返回 `user_message`
    ↓
get_effective_max_concurrency() → 决定并发数
    ↓
Phase1（基本面优先，失败则整单终止）
    ├── 基本面（串行，带重试）
    ├── 技术 + 情绪（max_concurrency=2 时并行）
    └── 新闻（串行，Phase1最后；Tavily 429后冷却5s）
    ↓
Phase2（基本面成功才进入）
    ├── 现价解析（``quote_fallback.resolve_current_price``，风控/组合依赖）
    ├── 多头 + 空头（max_concurrency=2 时并行）
    ├── 风控（串行，需现价）
    └── 组合经理（串行，需现价）
    ↓
Phase3（仅基本面成功时）
    └── save_report() → 生成 Markdown 研报
```

---

## 3. 并发调度与 MiniMax 高峰拦截

| 条件 | max_concurrency |
|------|----------------|
| `FORCE_SERIAL=true` | 1 |
| 其他 | 2 |

**工作日北京时间 15:00–17:30**：不修改 max_concurrency；在 `analyze_stock` 开头**直接中止**，返回 `user_message`（`abort_reason=minimax_peak_window`）。飞书/网页等应展示该字段。自动化可设 `SKIP_MINIMAX_PEAK_GATE=1` 或 `ALLOW_PEAK_RESEARCH=1`。

**Phase1 内**：技术 + 情绪并行；新闻单独串行（避免与情绪同时打 Tavily 触发 429）
**Phase2 内**：先解析现价，再多头 + 空头并行；风控 + 组合串行（均依赖现价）

---

## 4. 容错策略

### 基本面失败 → 整单终止
`get_fundamental_data` 重试用尽仍失败 → 不跑 Phase2/Phase3，不写研报

### 其他 agent → 最多3次重试
- 重试条件：超时 / 连接失败 / HTTP 429/5xx
- 策略：指数退避
- 仅重跑当前节点，不级联重试

### Tavily 429 冷却
- 触发条件：Phase1 中 **情绪或新闻** 任一步检测到 Tavily 限流（HTTP 429 或错误串中含 429 / rate limit）。下层可在返回 dict 上设 `_tavily_429=True`（软失败仍返回），`run_thread_with_retries` 记入 `RetryContext`；**技术面不调 Tavily**，不触发本条。
- 动作：新闻跑之前若 `ctx.tavily_429_hits > 0` 则强制冷却 5s（`TAVILY_POST_429_COOLDOWN_SEC` 可配置）
- 原因：避免连续无脑打 Tavily

---

## 5. 研报落盘

- 路径：`reports/<SZ/SH代码>_<名称>/reports/<代码>_<时间>.md`
- 同时更新 `reports/index.md` 索引
- 基本面失败时不生成研报（`report_path` 为空）

---

## 6. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-20 | 重构拆分：logging/file_ops/retry/coordinator |
| 2026-03-20 | 自适应调度：工作日高峰/非高峰分时段并发控制 |
| 2026-03-20 | Tavily 429 冷却机制，防止限流 |
| 2026-03-21 | 新闻始终串行，避免与情绪同时打 Tavily |
| 2026-03-22 | 429 冷却与 agent 对齐：`_tavily_429` 软打标；SPEC 补 `quote_fallback`；Phase2 顺序与代码一致 |
