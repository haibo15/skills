# Portfolio Manager SPEC.md

## 1. 架构

```
portfolio_manager/
├── agent.py               # 主入口：make_portfolio_decision() + calculate_composite_score()
├── dimension_scores.py     # 维度分推导 + 多空对账
└── SKILL.md
```

---

## 2. 核心函数

### calculate_composite_score

```python
calculate_composite_score(
    fundamental_score,  # 0-100
    technical_score,    # 0-100
    sentiment_score,   # 0-100
    news_score,        # 0-100
    bullish_score,     # 0-100
    bearish_score,     # 0-100（自动转为 100-bearish_score）
) → {total_score, decision, color, conviction, breakdown}
```

### collect_dimension_scores

从各分析师 payload 推导六维分：
- 基本面：`fundamental_score_result` pipeline
- 技术面：均线排列 + MACD 信号 + RSI14
- 情绪面：`sentiment_temperature`
- 新闻面：`sentiment_analysis.avg_score`
- 多头：`bullish_score`
- 空头：`bearish_score`

### cross_ref_bull_bear（新增 2026-03-21）

多空对账：对每个多头催化剂引用空头反驳，输出调整后成功率。

**匹配逻辑**：关键词双向匹配（PE/业绩/技术/情绪/现金流等 16 类），找空头 `counter_bull_arguments` 中相关反驳。

**调整公式**：
```
调整后成功率 = 原始概率 × max(0.2, 1 - counter_conviction / 150)
counter_conviction = (空头评分 + 反驳文本长度×2) / 2
```

**输出**：
```python
{
    "has_cross_ref": True,
    "catalyst_refs": [
        {
            "catalyst": "技术面反弹",
            "bull_probability": 70,
            "bear_counter": "弱势股可长期超卖...",   # 空头反驳
            "adjusted_probability": 52,               # 调整后成功率
        }
    ],
    "overall_bull_confidence": 62.3,   # 加权平均
    "bear_counter_stats": {"total_count": 3, "matched_count": 2},
    "bear_key_points": [...],
    "bull_key_points": [...],
}
```

---

## 3. 决策阈值

| 综合分 | 决策 | 颜色 |
|--------|------|------|
| ≥80 | 强烈买入 | GREEN |
| 65–79 | 买入 | GREEN |
| 50–64 | 持有 | YELLOW |
| 35–49 | 减仓 | ORANGE |
| <35 | 卖出 | RED |

---

## 4. 综合评分公式

```
综合分 = 基本面×25% + 技术×20% + 情绪×15% + 新闻×15%
       + 多头×12.5% + (100−空头)×12.5%
```

---

## 5. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-22 | 50–64 分档决策文案统一为「持有」，与研报综合决策表一致 |
| 2026-03-21 | 新增多空对账 `cross_ref_bull_bear()`，多空并行不变 |