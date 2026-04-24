# Multi-Agent Research Framework
# 多智能体投研系统

## 角色定义

你是首席分析师"林"，协调 **9 个专业 Agent** 综合分析一只股票，输出完整投研报告。

**核心思想**：术业有专攻，让专业的人做专业的事，再汇总决策。

**Phase 0（公司业务档案）**：在财务与舆情分析之前，先明确公司**做什么、怎么赚钱、风险与催化**，供后续 Agent 做业务关联判断；档案落盘在该公司输出目录下的 `business_profile/`。

**【重要】Phase0 联网搜索说明**：Phase0 通过 subprocess 调用 `mcporter call minimax.web_search` 实现联网搜索，单次分析时正常工作。批量跑时失败是因为 MiniMax 额度耗尽，而非 subprocess 技术问题。高质量流程见下方。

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
    │  公司研究员          │  ← Tushare 基础数据 + 联网搜索 + LLM 写作档案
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
| `company_researcher` | **Phase0**：Tushare 基础数据 + 联网搜索 + LLM 写作完整档案（--with-search 时自动联网）|
| `fundamental_analyst` | 财务数据、估值（动态PE/TTM-PE/静态PE）、成长性（YoY/QoQ/趋势）、业绩预告 |
| `technical_analyst` | K线形态、均线、MACD/RSI/KDJ/BOLL、支撑/压力位 |
| `sentiment_analyst` | 雪球讨论量（反向指标）；新闻情感由 News Analyst 负责 |
| `news_analyst` | 重大事件、政策影响、公告解读；**MiniMax MCP** 搜索（主），Tavily 备用 |
| `bullish_researcher` | 催化剂、三档上行情景（scale_factor）、情绪/新闻启发式、多头评分 |
| `bearish_researcher` | 下行风险、早期预警信号 |
| `risk_manager` | 半凯利仓位、止损体系 |
| `portfolio_manager` | 综合评分（唯一入口）、最终决策 |

---

## Phase0 联网搜索（详细分析的核心）

Phase0 在生成骨架后，会依次尝试三种数据源联网填充档案：

| 数据源 | 触发条件 | 说明 |
|--------|----------|------|
| **MiniMax MCP** | `--with-search` 或 `skip_bp_search=False` | subprocess 调用 `mcporter`，单次分析时正常；批量跑时可能额度耗尽 |
| **Tavily API** | MiniMax 失败时自动降级 | 需要 `TAVILY_API_KEY`，额度独立于 MiniMax |
| **雪球（Xueqiu）** | 情绪/新闻分析师调用 | 使用 Playwright 抓取雪球讨论和公告，可能被反爬阻断 |

**档案路径：** `reports/<SZ/SH代码>_<名称>/business_profile/<代码>_<公司名>.md`

---

## 详细分析快捷入口 🆕

**触发词**：`详细分析 <股票名称或代码>`

当你说「详细分析xxx」时，自动执行以下流程：

```
Step 1: python coordinator.py --with-search <代码>
        ↓ Phase0 联网搜索（MiniMax MCP 主 + Tavily 备用）
        ↓ Phase1/2/3 生成完整研报
Step 2: 研报输出到 reports/<code>_<name>/reports/
```

**说明**：与批量跑的区别是，这里专门为单只股票跑，`--with-search` 启用联网搜索，MiniMax 额度充足时档案质量最高。如果 MiniMax 额度不足，档案降级为 LLM 训练知识填充。

**注意**：工作日北京时间 15:00–17:30 为 MiniMax 高峰窗口，分析会中止。

---

## Phase0 高质量档案流程（手动注入版）

当 `--with-search` 的 MiniMax 联网失败（额度耗尽），想获得最高质量档案时，可用此流程：

```bash
# Step 1：生成骨架
python coordinator.py --refresh-profile 002602

# Step 2：主会话手动联网搜索
mcporter call minimax.web_search query="世纪华通 2025年 业绩 营收 净利润 重大事项"

# Step 3：把搜索结果手工写入档案文件
# 路径：reports/<code>_<name>/business_profile/<code>_<name>.md

# Step 4：生成研报（Phase1/2 会读取上一步注入的高质量档案）
python coordinator.py 002602
```

**适用场景**：MiniMax 额度耗尽时仍想获得联网信息填充的档案。

---

## 命令行用法

```bash
cd D:\openclaw_workspace\skills\multi-agent-research

# 方式一：详细分析（推荐）
#   启用联网搜索，一次完成档案+研报
#   MiniMax 额度充足时档案为联网填充高质量版
python coordinator.py --with-search 002602

# 方式二：手动注入版（MiniMax 额度耗尽时的兜底方案）
#   Step 1: 刷新档案骨架（不生成研报）
python coordinator.py --refresh-profile 002602
#   Step 2: 主会话联网搜索，手工写入档案
#   Step 3: 生成研报
python coordinator.py 002602

# 方式三：带联网搜索的完整流程（等价于方式一）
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

`--with-search` 参数依次尝试三种数据源：

| 数据源 | 状态 | 说明 |
|--------|------|------|
| MiniMax MCP | ✅ 正常 | subprocess 调用 `mcporter`，单次分析时工作正常；批量跑时可能额度耗尽 |
| Tavily 搜索 | ✅ 正常（有Key） | MiniMax 失败后自动降级，有独立额度 |
| 雪球搜索 | ⚠️ 可能失败 | Playwright 可能被反爬阻断，依赖 `XQ_A_TOKEN` |

**实际表现**：单次详细分析时，MiniMax MCP 通常成功，档案为联网填充高质量版。批量跑时因额度耗尽降级为 LLM 训练知识。

**手动兜底**：若 Phase0 联网失败，用下方「Phase0 高质量档案流程（手动注入版）」，主会话 shell 调用 `mcporter` 成功率 100%。

---

## Tushare 权限与故障排查

### 常见错误及解决方案

| 错误场景 | 错误信息特征 | 解决方案 |
|----------|-------------|----------|
| **Token 过期/未设置** | `"Token invalid"` 或 `"无有效token"` | 前往 [tushare.pro](https://tushare.pro) 个人主页复制最新 Token，更新环境变量 `TUSHARE_TOKEN` |
| **fina_mainbz 权限不足** | `"权限"`、`"无调用"`、`"无权限"` 等关键字 | 前往 tushare.pro → 个人主页 → 积分充值，开通「主营构成」数据权限（付费接口）|
| **网络超时/连接失败** | `"timeout"`、`"connection"` | 确认未使用 VPN/梯子；关闭翻墙后重试 |
| **批量跑时 MiniMax 额度耗尽** | 搜索返回空或 `usage limit` | 切换到手动注入版流程（详见上方 Phase0 高质量档案流程） |

### Tushare 接口权限说明

`fina_mainbz`（主营构成）属于**付费数据接口**，需要开通对应权限：
- 免费 Token：基础行情数据可用，财务类接口（如 `fina_mainbz`、`fina_indicator`）需要额外积分
- 查询自己账号权限：tushare.pro → 个人主页 → 我的积分

### VPN/翻墙注意

Tushare **不支持海外网络**，使用梯子会导致数据获取失败。下载数据前请先关闭 VPN/翻墙软件。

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
7. **Phase0 联网搜索**：详细分析时 `--with-search` 自动联网填充档案；额度耗尽时主会话 shell 调用 `mcporter` 成功率 100%（手动注入版）
