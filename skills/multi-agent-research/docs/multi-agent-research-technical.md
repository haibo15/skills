# 多智能体投研框架 — 关键技术点

> 最后更新：2026-03-22
> 维护者参考；与 SKILL.md / SPEC.md 配套

---

## 1. 架构概览

```
用户请求 → Coordinator（自适应并发）→ Phase1 → Phase2 → Phase3 → 研报
                │                              │         │
                │         ┌────────────────────┘         │
                │         ↓                               │
                │   ┌─────────┬──────────┐               │
                │   │技术+情绪│ 新闻(串行)│  ← Phase1   │
                │   └─────────┴──────────┘               │
                │         ┌────────────────────┘         │
                │         ↓                               │
                │   ┌─────────┬──────────┐               │
                │   │ 多头+空头│ 风控+组合 │  ← Phase2   │
                │   └─────────┴──────────┘               │
                │                    ↓                    │
                │              研报生成  ← Phase3         │
                └───────────────────────────────────────  │
                                                    ↓     │
                                              reports/   │
                                            {代码}_{名称}/
```

**Python 做脏活**：数据获取、指标计算全在 Python/Tushare，输出结构化 JSON。
**宿主的 LLM 做判断**：Coordinator 汇总数据后，由 LLM 生成研报。

---

## 2. 并发调度与 MiniMax 高峰拦截

```python
# coordinator.py
def get_effective_max_concurrency() -> int:
    if FORCE_SERIAL: return 1
    return 2

# 工作日北京时间 15:00–17:30：analyze_stock 开头中止，返回 user_message（abort_reason=minimax_peak_window）
# 环境变量 SKIP_MINIMAX_PEAK_GATE=1 可跳过拦截
```

**Phase1 调度（max_concurrency=2 时）：**

```
基本面（串行，带重试）→ 技术 + 情绪（并行）→ 新闻（串行；Tavily 429 后冷却5s再跑）
```

**Phase2 调度（max_concurrency=2 时）：**

```
多头 + 空头（并行）→ 风控（串行）→ 组合经理（串行）
```

**Tavily 429 冷却**：情绪/技术触发 429 后，新闻前额外等 5s，避免叠加。

---

## 3. Tushare 股票代码格式

```python
def format_ts_code(code: str) -> str:
    if code.startswith(('6', '9')):   return code + '.SH'  # 上交所
    elif code.startswith(('0','1','3')): return code + '.SZ'  # 深交所
    return code  # 港股（0700.HK）、美股直接用
```

| 代码 | Tushare 格式 | 说明 |
|------|-------------|------|
| 600519 | 600519.SH | 上交所 |
| 000858 | 000858.SZ | 深交所主板 |
| 002602 | 002602.SZ | 中小板 |
| 300001 | 300001.SZ | 创业板 |
| 0700.HK | 0700.HK | 港股直接 |

---

## 4. 动态 PE 预估算法

**本质**：用最新季度 EPS 线性外推全年。

```python
q_eps  = latest['basic_eps']    # 季度 EPS（元/股）
q_type = latest['end_type']     # 1=Q1 2=Q2(中报) 3=Q3 4=Q4(年报)

if   q_type == 1: eps_annual = q_eps * 4       # Q1×4
elif q_type == 2: eps_annual = q_eps * 2       # Q2×2（中报）
elif q_type == 3: eps_annual = q_eps * 4/3     # Q3×4/3
else:               eps_annual = q_eps          # Q4 直接用年报

dyn_pe = close / eps_annual
```

**主力 PE 优先级**：`pe_dynamic_calc` > `pe_ttm` > 静态 `pe`。

---

## 5. 累计值转当季值

Tushare 季报 Q1/Q2/Q3 返回累计值，需转当季才能算 QoQ：

```python
# 当季值 = 累计值 - 上季累计值
for i, row in enumerate(quarterly_data):
    if row['end_type'] == '4':          # 年报直接保留
        singles.append(row)
    elif i > 0:
        prev = quarterly_data[i - 1]
        for field in ['revenue', 'netprofit', 'eps', 'roe']:
            row[field] = row[field] - prev.get(field, 0)
        singles.append(row)
```

---

## 6. 估值字段区分（重要）

| 字段 | 含义 | 备注 |
|------|------|------|
| `pe` | 静态市盈率 | 用去年年报 EPS，历史数据 |
| `pe_ttm` | 滚动 TTM-PE | **主力指标**，近 4 季真实 EPS |
| `pb` | 市净率 | — |
| `ps_ttm` / `dv_ttm` | 市销率/股息率 | 可能为空 |

---

## 7. 落盘路径规范

```
reports/
├── reports_index.json                # 研报索引数据（每次分析 / 全量 rebuild 更新）
├── index.html                        # 索引浏览页（配合 serve_reports.py）
└── {代码}_{名称}/
    ├── meta.json                     # 股票基本信息（name/code/industry）
    ├── financials/                   # 原始财务数据（季度）
    │   └── {年}_Q{n}.json
    ├── metrics/                     # 计算指标（YoY/QoQ/估值）
    │   └── {年}_Q{n}_metrics.json
    └── reports/
        └── {代码}_{时间}.md          # 单次研报

# archive.py 增量逻辑：只存档新季度，已存在则跳过
```

---

## 8. 多空对账机制

空头**不直接引用**多头 catalysts，保持独立工作。多空对账统一在**组合经理**的 `cross_ref_bull_bear()` 中完成：

```python
# portfolio_manager/dimension_scores.py
def cross_ref_bull_bear(bull_data, bear_data) -> Dict:
    # 16类关键词，匹配 counter_bull_arguments 与 catalysts
    # 调整后成功率 = 原始概率 × max(0.2, 1 - counter_conviction/150)
```

共享依赖移至 `agents/shared/`（如 `news_keywords.py`），消除多空单向依赖。

---

## 9. 新闻分析师架构（2026-03-21 重大变更）

**不再在 Python 中调用 LLM 打分**。架构变更：

```
旧：Python 脚本 → 调用 MiniMax API → 返回评分
新：Python 脚本 → 返回结构化 JSON → Coordinator LLM 做分析判断
```

`news_analyst.get_news_data()` 现在返回：
- `formatted_for_llm`：供 LLM 直接阅读的格式化文本
- `summary_text` / `announcements_text` / `news_text` / `xueqiu_news_text`
- `scoring_prompt`：分析指令

---

## 10. Windows 编码处理

```python
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
```

> ⚠️ 模块级重定向会导致 import 链异常。应在入口文件使用，不在 agent.py 中使用。
