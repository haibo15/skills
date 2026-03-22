# 多头研究员 SPEC.md

面向维护者与二次开发：目录、算法要点、对外接口。

---

## 1. 目录与模块

```
agents/
├── shared/
│   └── news_keywords.py    # NEWS_NEGATIVE_KEYWORDS + collect_news_titles()（多空共用）
bullish_researcher/
├── agent.py                # analyze_bullish()、CLI main()
├── fundamentals.py          # get_fundamental_metrics（与空头主力 PE 口径一致）
├── news_signals.py          # news_bullish_signals（从 shared.news_keywords 导入）
├── sentiment_signals.py     # sentiment_bullish_impact
├── scenarios.py             # upside_scale_factor、build_bull_case、build_summary_recommendation
├── underappreciated.py      # build_underappreciated_positive
├── catalysts_builder.py     # build_catalysts
├── SKILL.md
└── SPEC.md
```

---

## 2. 核心算法

**pe_main**：同 `fundamentals.get_fundamental_metrics`（动态 &gt; TTM &gt; 静态）。

**情绪**（`sentiment_bullish_impact`）：偏冷（≤35）加分多，过热（≥72）略减分，与空头「拥挤」叙事对称。

**新闻**（`news_bullish_signals`）：

- 利好关键词命中 → 加分（有上限）；利空关键词与 `shared.news_keywords` 一致 → 减分。
- `news_context`：`titles_scanned`、`positive_hits`、`negative_hits`、关键词列表等。

**三档情景**（`build_bull_case`）：

- `upside_scale_factor` 综合 PE、情绪、利好/利空条数，约 **0.82～1.28**。
- 乐观/中性/保守涨幅由基准约 **45% / 17% / 3%** 乘以因子后取整并夹逼；概率可在情绪/新闻下微调，**总和 100**。

**催化剂**（`build_catalysts`）：优先标题线索 → 行业 → 技术面（多头排列提高概率）→ 财报季模板；利空多时可选一条逆向「消化」类。

**摘要/建议**（`build_summary_recommendation`）：按 `bullish_score` 与 PE/情绪/新闻摘要分段。

**underappreciated**：首条在 PE&lt;35 时走估值叙事，不默认「超卖」；仅 RSI 明显超卖时用技术反弹叙事。

---

## 3. 接口契约

```python
def analyze_bullish(
    stock_code: str,
    stock_name: str,
    fundamental_data: Dict = None,
    technical_data: Dict = None,
    sentiment_data: Dict = None,
    news_data: Dict = None,
) -> Dict
```

- 输出含 `sentiment_context`、`news_context`（与空头侧字段风格一致，便于报告与调试）。
- `bull_case` 含 `scale_factor`；无 `current_price` 时无 `bull_case`（与协调器/风控对现价依赖一致）。
- `bullish_score`：**0～100**。
- `catalysts` 项可含额外键 `source`：`news_titles` / `industry` / `technical` / `template` / `contrarian`。

---

## 4. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-22 | 新建 `agents/shared/news_keywords.py`；多头/空头的 `NEWS_NEGATIVE_KEYWORDS` + `collect_news_titles` 移至 shared，消除单向依赖 |
| 2026-03-22 | 情绪/新闻启发式；动态三档涨幅；催化剂与摘要模块化；与空头对称的 scale 思路 |
