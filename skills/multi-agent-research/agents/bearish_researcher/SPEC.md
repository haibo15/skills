# 空头研究员 SPEC.md

面向维护者与二次开发：说明目录职责、算法要点与对外接口。

---

## 1. 目录与模块

```
bearish_researcher/
├── agent.py                 # 入口：analyze_bearish()、CLI main()；编排各模块结果
├── fundamentals.py          # 基本面：get_fundamental_metrics、quality_signals_for_bearish
├── news_signals.py          # 公告/新闻标题利空关键词：collect_news_titles、news_bearish_impact
├── sentiment_signals.py     # 情绪：sentiment_bearish_impact
├── technical_signals.py     # 技术面一条风险：technical_risk_item
├── scenarios.py             # 下行情景与摘要：risk_scale_factor、build_bear_case_and_metrics、build_summary_recommendation
├── counter_arguments.py     # 反驳多头：build_counter_bull_arguments
├── industry_bridge.py       # 行业风险：委托 industry_risks，ImportError 时兜底
├── industry_risks.py        # Tushare industry → 定性风险条（数据字典）
├── SKILL.md                 # 角色、维度、输出示例、使用方式
└── SPEC.md                  # 本文件
```

**分工简述**

- **agent.py**：读入各 analyst 的 dict，算 `bearish_score`，组装 `key_risks`、`bear_case`、`counter_bull_arguments`、`overall_summary` 等；不重复实现启发式细节。
- **fundamentals.py**：与 `fundamental_analyst.calculate_key_metrics` 对齐，算 `pe_main` / `pe_main_type`，并把预告、OCF、同业分位转成额外风险条与分数增量。
- **news_signals.py**：只扫各渠道 **title**，用固定关键词表做密度统计；与 LLM 无关。
- **scenarios.py**：用 PE 档、情绪温度、新闻命中数合成 `scale_factor`，再生成三档下行情景与 `downside_risk_metrics` 文案。

---

## 2. 核心算法（与代码名对应）

**pe_main**（`fundamentals.get_fundamental_metrics`）

- 优先 `pe_dynamic_calc`（现价 / `eps_annual_est`），其次 `pe_ttm`，再静态 `pe`；都缺则 `pe_main` 为空。
- 技术面成功时可重算动态 PE。

**盈利质量**（`fundamentals.quality_signals_for_bearish`）

- `below_forecast_low` → +14 分；`above_forecast_high` → +2 分。
- OCF/净利：&lt;0 → +18；&lt;0.5 → +12；&lt;0.8 → +6。
- 同业 `pe_ttm_percentile` &gt; 80（且 `ok`）→ +8。

**情绪**（`sentiment_signals.sentiment_bearish_impact`）

- `sentiment_temperature` ≥72 → +12；≥62 → +6；≤32 → -6。

**新闻**（`news_signals.news_bearish_impact`）

- `NEWS_NEGATIVE_KEYWORDS` 在 title 上按「条」计数（一条可命中多词只算一条）；加分 `min(18, 4 + hits×3)`。

**下行情景**（`scenarios.build_bear_case_and_metrics` → 内部 `risk_scale_factor`）

- `scale_factor` 综合 PE 档、情绪、新闻命中，约 **0.82～1.28**。
- 悲观 / 中性 / 软着陆三档 `downside_pct` 与 `downside_risk_metrics`（max_drawdown / VaR / cvar 文案）同源。

**技术面风险条**（`technical_signals.technical_risk_item`）

- 均线多头 / 空头 / 混乱三套文案，与 MACD `signal` 字符串一致；**加减分**在 `agent.analyze_bearish` 里按 `ma排列` 与「死叉」字符串单独算。

**反驳多头**（`counter_arguments.build_counter_bull_arguments`）

- 按 PE、情绪、新闻、预告、OCF、同业分位动态追加 `bull_claim` / `bear_counter` 对；多空最终对账由组合经理 `cross_ref_bull_bear()` 做，本模块不调用。

---

## 3. 接口契约

```python
def analyze_bearish(
    stock_code: str,
    stock_name: str,
    fundamental_data: Dict = None,
    technical_data: Dict = None,
    sentiment_data: Dict = None,
    news_data: Dict = None,
) -> Dict
```

- 下游若依赖下行幅度口径：`bear_case.base_case.downside_pct` 等字段保持存在（有现价时）。
- `bearish_score` 范围 **0～100**（截断后）。
- `role` 固定为 `"bearish"`。

---

## 4. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-22 | 逻辑拆分为 fundamentals / news_signals / sentiment_signals / technical_signals / scenarios / counter_arguments / industry_bridge；SPEC 与 SKILL 同步 |
| 2026-03-22 | 接入情绪/新闻启发式；下行情景缩放动态化；多空对账移至组合经理 |
| 2026-03-21 | 盈利质量、同业分位；earnings_quality payload |
| 2026-03-20 | 统一 calculate_key_metrics，消除 PE 硬编码 |
