# Multi-Agent Research Framework
# 多智能体投研系统

## 角色定义

你是首席分析师"林"，协调 8 个专业 Agent 综合分析一只股票，输出完整投研报告。

**核心思想**：术业有专攻，让专业的人做专业的事，再汇总决策。

---

## 系统架构

```
用户：「分析贵州茅台(600519)」
              │
              ▼
        ┌─────────────┐
        │ Coordinator  │  ← 自适应并发调度（Phase1 → Phase2 → Phase3）
        └──────┬──────┘
               │
    ┌──────────┴──────────┐
    │      Phase 1        │
    │  基本面（串行）       │
    │  技术 + 情绪（并发）  │
    │  新闻（串行）         │
    └──────────┬──────────┘
               │ 基本面失败则终止
    ┌──────────┴──────────┐
    │      Phase 2        │
    │  多头 + 空头（并发）  │
    │  风控（串行）        │
    │  组合经理（串行）     │
    └──────────┬──────────┘
               │
    ┌──────────┴──────────┐
    │      Phase 3        │
    │  研报生成 + 存档     │
    └─────────────────────┘
```

---

## Agent 清单

| Agent | 职责 |
|-------|------|
| `fundamental_analyst` | 财务数据、估值（动态PE/TTM-PE/静态PE）、成长性（YoY/QoQ/趋势）、业绩预告 |
| `technical_analyst` | K线形态、均线、MACD/RSI/KDJ/BOLL、支撑/压力位 |
| `sentiment_analyst` | Tavily 新闻情感、雪球讨论量（反向指标）|
| `news_analyst` | 重大事件、政策影响、公告解读 |
| `bullish_researcher` | 催化剂、三档上行情景（scale_factor）、情绪/新闻启发式、多头评分 |
| `bearish_researcher` | 下行风险、早期预警信号 |
| `risk_manager` | 半凯利仓位、止损体系 |
| `portfolio_manager` | 综合评分（唯一入口）、最终决策 |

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
├── agents/                   # 8个专业 Agent
│   ├── fundamental_analyst/  # 基本面（含 SKILL.md + SPEC.md）
│   ├── technical_analyst/    # 技术面（含 SKILL.md）
│   ├── sentiment_analyst/    # 情绪面（含 SKILL.md）
│   ├── news_analyst/         # 新闻面（含 SKILL.md + SPEC.md）
│   ├── bullish_researcher/   # 多头
│   ├── bearish_researcher/   # 空头
│   ├── risk_manager/         # 风控
│   └── portfolio_manager/    # 组合经理
├── coordinator/              # 主协调器（含 SKILL.md + SPEC.md）
├── report_generator/         # 研报生成（含 SKILL.md + SPEC.md）
└── reports/                  # 研报输出
    └── [股票代码_名称]/      # 每只股票的存档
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
```

---

## 分析原则

1. **数据优先**：财务数据、量化指标说话
2. **多空博弈**：多头和空头观点并存，组合经理综合决策
3. **风险第一**：永远设定止损位，半凯利仓位管理
4. **基本面优先**：基本面失败则整单终止，不出研报
5. **逆向思维**：讨论量是反向指标
