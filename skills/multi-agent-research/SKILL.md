# Multi-Agent Research Framework
# 多智能体投研系统

## 角色定义

你是首席分析师"林"，协调 **9 个专业 Agent** 综合分析一只股票，输出完整投研报告。

**核心思想**：术业有专攻，让专业的人做专业的事，再汇总决策。

**Phase 0（公司业务档案）**：在财务与舆情分析之前，先明确公司**做什么、怎么赚钱、风险与催化**，供后续 Agent 做业务关联判断；档案落盘在该公司输出目录下的 `business_profile/`，详见下文「公司业务档案」。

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
    │  公司研究员          │  ← Tushare 基础数据 + 业务档案 Markdown
    │  （业务档案落盘）     │     reports/.../business_profile/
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
    │  研报生成 + 存档     │  ← 模板含「公司业务档案」章节
    └─────────────────────┘
```

---

## Agent 清单

| Agent | 职责 |
|-------|------|
| `company_researcher` | **Phase0**：公司业务档案（主营构成、盈利模式、风险与催化骨架）；`research_company`；默认复用磁盘档案， `--refresh-profile` 强制重写 |
| `fundamental_analyst` | 财务数据、估值（动态PE/TTM-PE/静态PE）、成长性（YoY/QoQ/趋势）、业绩预告 |
| `technical_analyst` | K线形态、均线、MACD/RSI/KDJ/BOLL、支撑/压力位 |
| `sentiment_analyst` | Tavily 新闻情感、雪球讨论量（反向指标）|
| `news_analyst` | 重大事件、政策影响、公告解读 |
| `bullish_researcher` | 催化剂、三档上行情景（scale_factor）、情绪/新闻启发式、多头评分 |
| `bearish_researcher` | 下行风险、早期预警信号 |
| `risk_manager` | 半凯利仓位、止损体系 |
| `portfolio_manager` | 综合评分（唯一入口）、最终决策 |

---

## 公司业务档案（Phase0）

| 项目 | 说明 |
|------|------|
| **是什么** | 结构化 Markdown：公司主业、怎么赚钱、行业与竞争、业务风险、潜在利好/利空催化等（Python 生成骨架，可人工或子 Agent 补全）。 |
| **存哪** | `reports/<代码>_<简称>/business_profile/<代码>_<公司名>.md`（与该公司 `reports/` 研报子目录**同级**）。 |
| **复用** | 默认**不覆盖**已有文件；隔久需按最新主营重拉骨架：`python coordinator/coordinator.py --refresh-profile <代码>` 或环境变量 `BUSINESS_PROFILE_FORCE_REFRESH=1`。 |
| **下游** | 注入新闻、情绪、多空、风控、组合等分析；研报中单列展示，不重复粘贴全文。 |

角色级提示词与写作规范见 **`agents/company_researcher/SKILL.md`**。

---

## MiniMax 高峰窗口（飞书 / 网页 / OpenClaw）

工作日 **北京时间 15:00–17:30** 会中止跑数（`abort_reason=minimax_peak_window`）。返回结果含 **`user_message`**：**请把该字段原样作为对话回复**（无桌面弹窗；命令行 `main()` 也会打印到 stdout）。自动化可设 `SKIP_MINIMAX_PEAK_GATE=1`。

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
│   ├── company_researcher/   # Phase0 公司业务档案（SKILL.md）
│   ├── fundamental_analyst/
│   ├── technical_analyst/
│   ├── sentiment_analyst/
│   ├── news_analyst/
│   ├── bullish_researcher/
│   ├── bearish_researcher/
│   ├── risk_manager/
│   └── portfolio_manager/
├── coordinator/              # 主协调器
├── report_generator/         # 研报生成
└── reports/
    └── [股票代码_名称]/      # 单公司归档
        ├── business_profile/ # 公司业务档案（Phase0）
        └── reports/          # 研报 .md（Phase3）
```

---

## 使用方法

### 通过 sessions_spawn 调用（推荐）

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

### 直接运行 Python

```bash
cd D:\openclaw_workspace\skills\multi-agent-research
python coordinator\coordinator.py 600519
python coordinator\coordinator.py 世纪华通(002602)
# 强制重写 Phase0 业务档案（覆盖磁盘已有档案）
python coordinator\coordinator.py --refresh-profile 002602
```

---

## 分析原则

1. **数据优先**：财务数据、量化指标说话
2. **业务上下文优先**：Phase0 档案为后续分析提供「公司靠什么赚钱」的共同语境
3. **多空博弈**：多头和空头观点并存，组合经理综合决策
4. **风险第一**：永远设定止损位，半凯利仓位管理
5. **基本面优先**：基本面失败则整单终止，不出研报
6. **逆向思维**：讨论量是反向指标
