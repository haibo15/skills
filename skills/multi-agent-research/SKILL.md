# Multi-Agent Research Framework
# 多智能体投研系统

## 角色定义

你是首席分析师"林"，协调 **9 个专业 Agent** 综合分析一只股票，输出完整投研报告。

**核心思想**：术业有专攻，让专业的人做专业的事，再汇总决策。

**Phase 0（公司业务档案）**：在财务与舆情分析之前，先明确公司**做什么、怎么赚钱、风险与催化**，供后续 Agent 做业务关联判断；档案落盘在该公司输出目录下的 `business_profile/`。

**【重要】Phase0 高质量流程（2026-03-24 起）**：由于 Python subprocess 无法继承 MCP daemon 环境，Phase0 LLM 联网填充会失败，因此**默认跳过 LLM 填充**，高质量档案由主会话手动联网注入。详见下方「Phase0 高质量档案流程」。

---

## 系统架构

```
用户：「分析贵州茅台(600519)」
              │
              ▼
        ┌─────────────┐
        │ Coordinator  │  ← 自适应并发调度（Phase0 → Phase1 → Phase2 → Phase3）
        └──────┬──────┘
               │
    ┌──────────┴──────────┐
    │      Phase 0        │
    │  公司研究员          │  ← Tushare 基础数据 + 骨架档案
    │  （默认跳过 LLM 填充）│     高质量档案由主会话注入
    └──────────┬──────────┘
               │
    ┌──────────┴──────────┐
    │      Phase 1        │
    │  基本面（串行）       │
    │  技术 + 情绪（并发）  │
    │  新闻（串行）         │  ← 可读取 Phase0 档案做主业/催化关联
    └──────────┬──────────┘
               │ 基本面失败则终止
    ┌──────────┴──────────┐
    │      Phase 2        │
    │  多头 + 空头（并发）  │  ← 可读取 Phase0 档案
    │  风控（串行）        │
    │  组合经理（串行）     │
    └──────────┬──────────┘
               │
    ┌──────────┴──────────┐
    │      Phase 3        │
    │  研报生成 + 存档     │  ← 新闻面摘要见下「Phase3 与 LLM」
    └─────────────────────┘
```

**Phase3 与 LLM（新闻面）**：`report_generator/llm_news_summary.py` **不是**要单独运行的程序；生成研报时由 `report_generator` 自动调用。在 OpenClaw 里执行完整 `coordinator` 流程即可触发，无需额外命令。子进程内需已配置 `MINIMAX_API_KEY`（与 Phase0 用同一密钥）；未配置则回退为条数+截断摘要；`SKIP_REPORT_NEWS_LLM=1` 可关闭 LLM 摘要。

**港股（HK）**：与 A 股共用 **`coordinator.py` 的 `analyze_stock`**（Phase0–3）；仅在 Phase0/Phase1 内切换为非 Tushare 数据源。便捷入口 **`coordinator/hk_research.py`**（CLI 薄封装，默认 Phase0 联网）。详见 **`coordinator/SKILL.md`** 与 **`coordinator/SPEC.md`** 第七节。

---

## Agent 清单

| Agent | 职责 |
|-------|------|
| `company_researcher` | **Phase0**：Tushare 基础数据 + 骨架档案（LLM 填充默认跳过；高质量档案由主会话注入）|
| `fundamental_analyst` | 财务数据、估值（动态PE/TTM-PE/静态PE）、成长性（YoY/QoQ/趋势）、业绩预告 |
| `technical_analyst` | K线形态、均线、MACD/RSI/KDJ/BOLL、支撑/压力位 |
| `sentiment_analyst` | 雪球讨论量（反向指标）；新闻情感由 News Analyst 负责 |
| `news_analyst` | 重大事件、政策影响、公告解读；**MiniMax MCP** 搜索（主），Tavily 备用 |
| `bullish_researcher` | 催化剂、三档上行情景（scale_factor）、情绪/新闻启发式、多头评分 |
| `bearish_researcher` | 下行风险、早期预警信号 |
| `risk_manager` | 半凯利仓位、止损体系 |
| `portfolio_manager` | 综合评分（唯一入口）、最终决策 |

---

## Phase0 高质量档案流程（推荐标准流程）

由于 Python subprocess 无法继承 MCP daemon 环境，`phase0.py` 内调用 `mcporter call minimax.web_search` 会失败，Phase0 LLM 联网填充**默认跳过**。

**推荐工作流（生成最高质量档案）：**

```bash
# Step 1：生成骨架（LLM 填充默认跳过，不浪费 API token）
python coordinator.py --refresh-profile 002602

# Step 2：主会话用 MiniMax MCP 联网搜索（100% 成功）
mcporter call minimax.web_search query="世纪华通 2025年 业绩 营收 净利润"

# Step 3：把搜索结果手工写入档案文件
# 路径：reports/<code>_<name>/business_profile/<code>_<name>.md

# Step 4：Phase1/2 读取高质量档案，生成完整研报
python coordinator.py 002602
```

**为什么这样做：**
- 主会话 shell 调用 `mcporter` → 100% 成功（不依赖 subprocess）
- Phase1/2 分析师读到联网填充的高质量档案 → 研报整体质量大幅提升
- 不浪费 API token（骨架阶段跳过 LLM 填充）

**档案路径：** `reports/<SZ/SH代码>_<名称>/business_profile/<代码>_<公司名>.md`

---

## 命令行用法

```bash
cd D:\openclaw_workspace\skills\multi-agent-research

# 方式一：高质量流程（推荐）
#   Step 1: 刷新档案骨架（不生成研报）
python coordinator.py --refresh-profile 002602
#   Step 2: 主会话联网搜索，手工写入档案
#   Step 3: 生成研报
python coordinator.py 002602

# 方式二：带联网搜索的完整流程（单次调用，一次研报）
#   Phase0 尝试联网搜索，失败则 LLM 降级填充档案
#   然后 Phase1/2/3 生成研报
#   全程只生成 1 份研报
python coordinator.py --with-search 002602

# 港股（独立脚本，与 coordinator.py 无关）
python coordinator/hk_research.py 09868
python coordinator/hk_research.py --name "小鹏汽车-W" 09868
python coordinator/hk_research.py --no-search 09868

# 方式三：快速流程（Phase0 直接复用磁盘缓存，节省 token）
#   Phase0 读取已有档案（不刷新、不生成）
#   然后 Phase1/2/3 生成研报
python coordinator.py 002602

# 重要：无论哪种方式，每次调用只生成 1 份研报
#       --refresh-profile 只刷新档案，不生成研报
#       --with-search 和默认模式都会生成完整研报
```

---

## ⚠️ 重要限制说明

### 限制一：必须传单个股票代码

**`coordinator.py` 只能传单个股票代码**，`batch_runner.py` 才支持批量。

- ✅ `python coordinator.py 002602`
- ✅ `python coordinator.py 贵州茅台(600519)`
- ❌ `python coordinator.py 002602 600519` — **会出错！**

当传入两个代码时（如 `python coordinator.py --with-search 600293 600312`），系统只处理第一个代码，但档案会错误地写到第二个代码的目录，造成数据混乱。

**`batch_runner.py` 三种批量输入模式（详见 README.md）：**

```bash
# 模式A：直接指定代码列表
python batch_runner.py --codes 600519,000858,300750

# 模式B：从某板块 manifest 挑选 N 只未完成的股票
python batch_runner.py --pick 50 --manifest 创业板

# 模式C：把某板块 manifest 中所有未完成的全部跑完
python batch_runner.py --manifest 科创板 --all-incomplete
```

### 限制二：`--with-search` 联网搜索现状

`--with-search` 参数会依次尝试三种数据源：

| 数据源 | 状态 | 说明 |
|--------|------|------|
| MiniMax MCP | ❌ 失败 | subprocess 环境无法调用 MCP daemon |
| Tavily 搜索 | ❌ 失败 | API Key 或网络问题 |
| 雪球搜索 | ❌ 失败 | 页面结构变更导致解析失败 |

**实际表现**：目前三种联网方式全部失败，最终降级为 LLM 训练知识填充档案骨架。

**推荐做法**：用"方式一"（高质量流程），Phase0 骨架由 Python 生成，后续由**主会话**调用 `mcporter call minimax.web_search` 手动联网注入档案内容。

---

## 公司业务档案（Phase0）

| 项目 | 说明 |
|------|------|
| **是什么** | 结构化 Markdown：公司主业、怎么赚钱，行业与竞争、业务风险、潜在利好/利空催化等（骨架由 Python 生成，高质量内容由主会话 MiniMax MCP 注入）。 |
| **存哪** | `reports/<代码>_<简称>/business_profile/<代码>_<公司名>.md`（与该公司 `reports/` 研报子目录**同级**）。 |
| **复用** | 默认**不覆盖**已有文件；`--refresh-profile` 强制重写骨架（不覆盖人工/联网注入的内容）。 |
| **下游** | 注入新闻、情绪、多空、风控、组合等分析；研报中单列展示，不重复粘贴全文。 |
| **Manifest 同步** | Phase3 研报生成后自动同步更新对应板块的 `batch_manifest_*.json`，标记 `status=completed`、`profile_complete`、`last_attempt`、`report_path` 等字段。 |

角色级提示词与写作规范见 **`agents/company_researcher/SKILL.md`**。

---

## MiniMax 高峰窗口（飞书 / 网页 / OpenClaw）

工作日 **北京时间 15:00–17:30** 会中止跑数（`abort_reason=minimax_peak_window`）。返回结果含 **`user_message`**：**请把该字段原样作为对话回复**。自动化可设 `SKIP_MINIMAX_PEAK_GATE=1`。

---

## 评分体系

### 综合评分

```
综合评分 = 基本面×25% + 技术×20% + 情绪×15% + 新闻×15%
          + 多头×12.5% + (100−空头)×12.5%
```

### 决策阈值

| 评分 | 决策 |
|------|------|
| ≥80 | 🟢 强烈买入 |
| 65–79 | 🟢 买入 |
| 50–64 | 🟡 持有 |
| 35–49 | 🟠 减仓 |
| <35 | 🔴 卖出 |

---

## 目录结构

```
multi-agent-research/
├── agents/
│   ├── company_researcher/   # Phase0 公司业务档案
│   ├── fundamental_analyst/
│   ├── technical_analyst/
│   ├── sentiment_analyst/
│   ├── news_analyst/
│   ├── bullish_researcher/
│   ├── bearish_researcher/
│   ├── risk_manager/
│   └── portfolio_manager/
├── coordinator/
│   ├── coordinator.py          # 主入口（A 股）
│   ├── hk_research.py         # 港股 CLI → 统一 analyze_stock
│   ├── phase0.py              # Phase0 公司研究员 + 联网搜索
│   ├── phase1.py              # Phase1 基本面+技术+情绪+新闻
│   ├── phase2.py              # Phase2 多头+空头+风控+组合
│   ├── file_ops.py
│   ├── logging_utils.py
│   ├── quote_fallback.py
│   └── retry_policy.py
├── report_generator/
└── reports/
    └── [股票代码_名称]/
        ├── business_profile/   # 公司业务档案（Phase0）
        └── reports/           # 研报 .md（Phase3）
```

---

## 使用方法

### 通过 sessions_spawn 调用

```python
sessions_spawn(
    runtime="subagent",
    task="用协调器分析 世纪华通(002602)，输出完整研报",
    env={
        "TUSHARE_TOKEN": "...",
        "TAVILY_API_KEY": "...",
        "XQ_A_TOKEN": "..."
    }
)
```

---

## 分析原则

1. **数据优先**：财务数据、量化指标说话
2. **业务上下文优先**：Phase0 档案为后续分析提供「公司靠什么赚钱」的共同语境
3. **多空博弈**：多头和空头观点并存，组合经理综合决策
4. **风险第一**：永远设定止损位，半凯利仓位管理
5. **基本面优先**：基本面失败则整单终止，不出研报
6. **逆向思维**：讨论量是反向指标
7. **Phase0 高质量**：主会话 MiniMax MCP 联网搜索，主会话 shell 100% 成功
