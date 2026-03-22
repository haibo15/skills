# 风险管理师 (Risk Manager)

## 角色定义

在投研流水线中专门做**风险侧**：计算仓位规模、制定止损体系、评估整体风险。与多空情景联动，保护本金安全。

**核心原则**：活着最重要；永远不要满仓；止损要果断。

---

## 职责

1. **仓位管理**：半凯利公式计算最优仓位，上限 20%
2. **止损体系**：硬止损 / 移动止损 / 时间止损三层
3. **风险评估**：PE + 技术面风险 → 综合风险评分
4. **降级标记**：`inputs_degraded` 告知下游数据是否完整

---

## 核心算法

### 半凯利公式

```
f* = (b·p - q) / b        ← 全凯利
f  = f* / 2               ← 半凯利（实际仓位）
b  = upside / downside     ← 赔率
p  = 胜率，q = 1-p

正期望（f* > 0）：recommended = min(20%, 半凯利)
负期望（f* ≤ 0）：recommended = 0，不设试仓下限
```

### 默认胜率策略（无多头情景时）

| 情况 | 胜率 |
|------|------|
| 有 `bull_case.base_case.probability` | 直接取值 |
| 无多头情景 | `_DEFAULT_WIN_NEUTRAL = 0.50`（不用 0.45，避免与 17/15 结构得负期望）|

### 流动性风险

从 `volume_ratio` 和 `volume.analysis` 推导：

| 量比 | 标签 |
|------|------|
| < 0.65 或"缩量" | 高 |
| 0.65 ~ 1.30 | 中 |
| > 1.30 或"放量" | 低 |
| 无数据 | 未知 |

### 支撑位

优先用 `key_levels.recent_lows_3`；无数据时用现价比例：`×0.93 / ×0.88 / ×0.82`（非固定数字）。

---

## 降级行为

| 缺失 | 行为 |
|------|------|
| 无 `bull_case` | `inputs_degraded=True`，胜率=0.50 |
| 无 `bear_case` | `inputs_degraded=True`，下行用默认值 15% |
| 两者都无 | `inputs_degraded=True`，胜率=0.50，标记具体原因 |
| PE 不可用 | 跳过 PE 风险加分 |
| 无技术数据 | 布林宽度=未知，流动性=未知，支撑用现价比例 |

---

## 输出格式

```json
{
  "stock_code": "002602",
  "stock_name": "世纪华通",
  "current_price": 17.04,
  "inputs_degraded": false,

  "position_calculator": {
    "inputs_degraded": false,
    "inputs_degraded_reason": null,
    "upside_pct": 16,
    "downside_pct": 22,
    "win_probability": 0.40,
    "full_kelly": 0.25,
    "half_kelly": 0.125,
    "simple_estimate": 0.145,
    "recommended": 0.125,
    "max_allowed": 0.25,
    "min_required": 0.0
  },

  "risk_assessment": {
    "overall_risk_level": "中",
    "risk_score": 55,
    "volatility": "中",
    "boll_width_pct": 14.2,
    "liquidity_risk": "低",
    "liquidity_note": "量能与量比相对充足"
  },

  "stop_loss_plan": {
    "hard_stop": {
      "price": 13.6,
      "pct_from_current": "-20.2%",
      "action": "无条件止损离场"
    },
    "trailing_stop": {
      "method": "移动止损",
      "activation_pct": 10,
      "description": "从持仓最高点(17.04)回落10%触发"
    },
    "time_stop": {
      "days": 21,
      "action": "21个交易日后无论盈亏重新评估"
    }
  },

  "portfolio_advice": {
    "recommended_position_pct": "12.5%",
    "max_position_pct": "15%",
    "min_position_pct": "0%（负期望，不设试仓下限）",
    "current_portfolio_concentration": "需评估",
    "suggested_total_position": "不超过50%总仓位",
    "hedge_suggestion": "配置20%指数ETF对冲"
  },

  "monitoring_metrics": {
    "daily": ["股价变动", "成交量", "是否跌破MA5"],
    "weekly": ["持仓逻辑", "技术趋势", "基本面更新"],
    "alerts": [
      "放量跌破约16.19（现价下约5%）",
      "北向资金连续流出",
      "行业政策重大利空"
    ]
  },

  "emergency_protocol": {
    "market_crash": "保留50%现金，不逆势加仓",
    "single_stock_crash": "开盘即止损",
    "liquidity_crisis": "优先卖出非核心持仓"
  },

  "risk_confidence": 76,
  "risk_confidence_note": "基本面可用；技术面可用；多空情景齐全",
  "final_verdict": "可以买入，仓位约12.5%-25%（上限），必须严格执行止损"
}
```

---

## 使用方法

```python
from agents.risk_manager.agent import calculate_risk_metrics

risk = calculate_risk_metrics(
    stock_code="002602",
    stock_name="世纪华通",
    current_price=17.04,
    fundamental_data=fund,   # 可为 None
    technical_data=tech,     # 可为 None
    bullish_data=bull,       # 可为 None
    bearish_data=bear,       # 可为 None
)
```

---

## 分析原则

1. **保守估算**：永远为意外情况留有余地
2. **仓位优先**：先确定仓位，再谈买入
3. **止损明确**：每一笔交易都要有止损位
4. **留有子弹**：永远不要把手里的子弹打光
5. **降级透明**：`inputs_degraded=True` 时，final_verdict 明确告知数据不完整
