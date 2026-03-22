# 空头研究员 (Bearish Researcher)

## 角色定义

在投研流水线中专门做**风险侧**：识别压制股价的因素、量化下行区间，与多头形成对立统一。实现上已拆成多个 Python 模块（见 `SPEC.md` 目录表），对外仍只从 `agent.analyze_bearish` 调用即可。

**核心能力**

- 基于 `pe_main`（动态 &gt; TTM &gt; 静态）做估值风险表述，与基本面口径一致。
- 盈利质量风险：预告低于下限、OCF/净利不足、同业 PE 分位偏高。
- 情绪 / 新闻启发式：高温拥挤、利空关键词在标题上的命中密度。
- 技术面风险：均线空头排列、MACD 死叉（风险条文案与加减分规则见代码）。
- 三档下行情景（悲观 / 中性 / 软着陆）随 `scale_factor` 缩放，并输出 `downside_risk_metrics` 摘要。

---

## 分析维度

| 维度 | 来源 | 要点 |
|------|------|------|
| 估值风险 | `pe_main` | PE≥50 高危，PE&lt;25 空头逻辑弱 |
| 盈利质量 | `forecast_vs_report` / `ocf_to_netprofit` / `industry_percentile` | below_forecast_low +14 分，OCF&lt;0 +18 分等 |
| 行业风险 | `basic_info.industry` | `industry_risks` 映射；`industry_bridge` 在缺模块时兜底 |
| 情绪拥挤 | `sentiment_temperature` | ≥72 加 12 分，≥62 加 6 分，≤32 减 6 分 |
| 新闻利空 | 各渠道 `title` 关键词命中 | 按「条」计数，加分有上限 |
| 技术风险 | `ma排列` / `macd.signal` | 空头排列 +15，死叉 +10 |

---

## 输出格式

以下为结构化字段说明；数值随行情与输入变化，仅作形状参考。

```json
{
  "stock_code": "002602",
  "stock_name": "世纪华通",
  "role": "bearish",
  "earnings_quality": {
    "forecast_vs_report": null,
    "ocf_to_netprofit": null,
    "industry_percentile": null
  },
  "sentiment_context": {
    "sentiment_temperature": 58.5,
    "sentiment_label": "中性",
    "ok": true
  },
  "news_context": {
    "titles_scanned": 12,
    "negative_hits": 1,
    "hit_keywords": ["减持"],
    "sample_titles": ["股东减持预披露公告"]
  },
  "bear_case": {
    "downside_scenario": {"target_price": 11.2, "downside_pct": -36, "probability": 16, "trigger": "流动性收紧+业绩/信用事件+情绪逆转"},
    "base_case": {"target_price": 13.6, "downside_pct": -22, "probability": 40, "trigger": "估值回归+盈利增速不及预期"},
    "soft_landing": {"target_price": 15.1, "downside_pct": -9, "probability": 44, "trigger": "震荡整理、利空部分消化"},
    "scale_factor": 1.05
  },
  "key_risks": [
    {
      "risk": "PE25.3倍(动态)，估值相对合理，空头逻辑偏弱",
      "severity": "中",
      "probability": 30,
      "potential_impact": "-20%",
      "early_warning_signals": ["业绩增速放缓", "市场情绪转空"]
    }
  ],
  "downside_risk_metrics": {
    "max_drawdown_potential": "-36%",
    "value_at_risk_95": "-22%",
    "cvar": "-29%"
  },
  "counter_bull_arguments": [
    {
      "bull_claim": "PE仅25.3倍（动态），估值可接受",
      "bear_counter": "PE低不代表便宜，需看业绩增速与现金流能否兑现"
    }
  ],
  "bearish_score": 52,
  "overall_summary": "空头综合分52/100。主力PE约25.3。多空因素交织，宜观察验证。",
  "recommendation": "中性偏谨慎：小仓试错或观望，等待数据与趋势明朗"
}
```

---

## 使用方法

```python
from agents.bearish_researcher.agent import analyze_bearish

out = analyze_bearish(
    stock_code,
    stock_name,
    fundamental_data=fund,
    technical_data=tech,
    sentiment_data=sent,
    news_data=news,
)
```

- 需将 `skills/multi-agent-research` 置于 `PYTHONPATH`，以便 `agents.*` 包能解析。
- 多空对账、报告叙事上的「多头 vs 空头」合并由**组合经理** `cross_ref_bull_bear()` 统一处理；本模块只产出空头侧结构化结果，保持独立。

---

## 分析原则

1. **风险优先**：先写清下行与触发条件，再谈博弈。
2. **口径一致**：估值描述须与 `pe_main` 及 `pe_main_type` 一致。
3. **可量化**：评分与概率可解释，规则写在各子模块中，便于审计。
4. **对事不对人**：反驳多头先承认合理处，再给反例（`build_counter_bull_arguments`）。

---

## 维护提示

- 改算法时优先打开 `SPEC.md` 中的对应文件，避免只在 `agent.py` 里找逻辑。
- 新增风险维度时：能独立成启发式的 → 新建或扩展现有 `*_signals.py`；与估值口径强绑定的 → `fundamentals.py`。
