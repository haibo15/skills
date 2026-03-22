# 风险管理师 SPEC.md

## 1. 架构

```
risk_manager/
├── agent.py    # calculate_risk_metrics() + 工具函数
└── SKILL.md
```

| 函数 | 职责 |
|------|------|
| `calculate_risk_metrics()` | 入口，组装所有输出 |
| `kelly_formula()` | 半凯利仓位，上限 20% |
| `_liquidity_risk_from_technical()` | 量比 → 低/中/高/未知 |
| `_default_support_levels()` | 无技术数据时现价比例支撑 |
| `_risk_confidence_score()` | 52~92 置信度及理由 |

---

## 2. 核心算法

**半凯利**：`f = min(0.20, max(0, (b·p-q)/b / 2))`；负期望 → recommended=0。

**流动性**：量比 >1.3/放量 → 低；<0.65/缩量 → 高；其余 → 中；无数据 → 未知。

**置信度**：基础 52 + 基本面 12 + 技术面 12 + 多空完整 10 = 最高 92。

**支撑位**：优先 `recent_lows_3[0] × 0.95`；无数据时 `current_price × {0.93, 0.88, 0.82}`（非固定魔法数）。

---

## 3. 接口契约

```python
def calculate_risk_metrics(
    stock_code: str,
    stock_name: str,
    current_price: float,
    fundamental_data: Dict = None,
    technical_data: Dict = None,
    bullish_data: Dict = None,
    bearish_data: Dict = None,
) -> Dict
```

**必须字段**：`stock_code`、`current_price`（无则风控不执行）。

**关键输出字段**：

| 字段 | 下游消费者 |
|------|-----------|
| `position_calculator.recommended` | `portfolio_manager` 仓位建议 |
| `stop_loss_plan.hard_stop.price` | `portfolio_manager` 止损位 |
| `inputs_degraded` | `portfolio_manager` / `report_generator` 降级提示 |
| `final_verdict` | 研报最终风控结论 |

---

## 4. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-22 | 新增 `inputs_degraded` + `inputs_degraded_reason`；中性胜率 0.50 替代 0.45；支撑位从固定改为现价比例；`_liquidity_risk_from_technical` 联动成交量；`risk_confidence_note` 动态理由；alerts 价格动态化 |
| 2026-03-19 | 初版基本框架 |
