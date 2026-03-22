# Multi-Agent 字段流转对照图与依赖风险清单

> 适用范围：`coordinator/coordinator.py` 当前主流程（Phase1 -> Phase2 -> Phase3）
> 目的：明确 8 个 Agent 的输入输出关系，以及关键字段缺失时的降级路径与影响面。
> 最后更新：2026-03-22（新增：news_analyst `formatted_for_llm` 架构；`agents/shared/` 共享模块）

---

## 1. 字段流转对照图

### 1.1 总体流程（按执行顺序）

```text
输入: stock_input
  -> parse_stock_input()
  -> stock_code, stock_name

Phase1:
  fundamental_analyst.get_fundamental_data(stock_code) -> phase1["fundamental"]
  technical_analyst.get_technical_data(stock_code)     -> phase1["technical"]
  sentiment_analyst.get_sentiment_data(stock_code)     -> phase1["sentiment"]
  news_analyst.get_news_data(stock_code)               -> phase1["news"]

Phase2:
  bullish_researcher.analyze_bullish(
    stock_code, stock_name, fund, tech, sent, news
  ) -> bull

  bearish_researcher.analyze_bearish(
    stock_code, stock_name, fund, tech, sent, news
  ) -> bear

  risk_manager.calculate_risk_metrics(
    stock_code, stock_name, current_price, fund, tech, bull, bear
  ) -> risk

  portfolio_manager.make_portfolio_decision(
    stock_code, stock_name, current_price, fund, tech, sent, news, bull, bear, risk
  ) -> port

Phase3:
  save_report(stock_code, stock_name, phase1, bull, bear, risk, port)
```

### 1.2 Agent 输入/输出字段映射（核心字段）

| Agent | 最小输入 | 核心输出 | 下游消费者 |
|---|---|---|---|
| `fundamental_analyst` | `stock_code` | `success`、`data.basic_info`、财务原始数据/估值相关字段 | `bullish` / `bearish` / `risk` / `portfolio` |
| `technical_analyst` | `stock_code` | `data.current_price`、`data.ma排列`、`data.macd.signal`、`data.rsi.rsi14`、`data.key_levels.recent_lows_3` | `bullish` / `bearish` / `risk` / `portfolio` |
| `sentiment_analyst` | `stock_code` | `sentiment_temperature`、`sentiment_label`、`data.social_sentiment`、`data.xueqiu_sentiment` | `bullish` / `bearish` / `portfolio` |
| `news_analyst` | `stock_code` | `success`、`data.news`、`data.announcements`、`formatted_for_llm`（供 LLM 阅读，不做 Python 评分）| `bullish` / `bearish` / `portfolio` / `report` |
| `bullish_researcher` | `fund + tech + sent + news` | `bull_case`（含 `scale_factor`）、`catalysts`、`bullish_score`、`sentiment_context`、`news_context` | `risk` / `portfolio` / `report` |
| `bearish_researcher` | `fund + tech + sent + news` | `bear_case`、`key_risks`、`bearish_score` | `risk` / `portfolio` / `report` |
| `risk_manager` | `current_price + fund + tech + bull + bear` | `inputs_degraded`、`position_calculator`（含 `recommended`、半凯利字段）、`risk_assessment`（含 `liquidity_note`、`boll_width_pct`）、`stop_loss_plan`、`risk_confidence_note` | `portfolio` / `report` |
| `portfolio_manager` | `current_price + fund + tech + sent + news + bull + bear + risk` | `decision`、`trade_plan.position`（含 `risk_applied`、`risk_inputs_degraded`、`sizing_note`）、`summary` | `report`（最终结论） |

---

## 2. 字段依赖风险清单（缺失 -> 降级 -> 影响）

### 2.1 顶层关键字段（协调器层）

| 缺失字段 | 触发点 | 降级行为 | 影响范围 |
|---|---|---|---|
| `stock_code` | `parse_stock_input` 失败 | 无法进入有效分析 | 全链路阻断 |
| `tech.data.current_price` | Phase2 调 `risk` / `portfolio` 前 | 协调器 `resolve_current_price`：Tushare 日线最新收盘（技术面）→ 再拉 Tushare 兜底 → 新浪 → 可选终端；仍失败则跳过风控/组合 | 失去仓位、止损、最终决策 |
| `phase1.fundamental.success=False` | 多空研究员读取基本面 | 回落到默认或空指标路径 | 多空评分可信度下降，连带影响风控/组合 |
| `phase1.technical.success=False` | 多空/风控/组合读取技术面 | 技术信号缺失，使用默认分支 | 止损位、趋势判断、择时建议弱化 |

### 2.2 Fundamental 依赖风险

| 缺失字段 | 主要消费者 | 降级行为 | 结果偏差 |
|---|---|---|---|
| `metrics.eps_annual_est` | `bullish` / `bearish` | 无法重算动态PE，退回 `pe_ttm` 或静态PE | 估值口径可能不一致 |
| `metrics.pe_ttm` 与 `pe` 同时缺失 | `bullish` / `bearish` / `portfolio` | PE 主指标为空，估值判断转为保守描述 | 多空论点与综合评分稳定性下降 |
| `basic_info.industry` | `bearish` | 行业风险走兜底描述 | 行业特异风险不够精准 |
| `basic_info.roe` | `bullish` / `portfolio` | ROE打分降级为默认区间 | 盈利能力维度失真 |

### 2.3 Technical 依赖风险

| 缺失字段 | 主要消费者 | 降级行为 | 结果偏差 |
|---|---|---|---|
| `data.current_price` | `risk` / `portfolio` / 多空情景价 | 无法算仓位、止损、目标价或触发不执行 | 执行层信息缺失（最关键） |
| `data.ma排列` | `bullish` / `bearish` / `portfolio` | 均线趋势加减分失效 | 趋势判断弱化 |
| `data.macd.signal` | `bearish` / `portfolio` | MACD相关加减分失效 | 动量风险识别变弱 |
| `data.rsi.rsi14` | `bullish` / `portfolio` | 超卖/超买修正缺失 | 择时判断偏保守 |
| `data.key_levels.recent_lows_3` | `risk` | 止损位回落到 `current_price * 0.85` | 止损不够贴近结构位 |

### 2.4 Sentiment / News 依赖风险

| 缺失字段 | 主要消费者 | 降级行为 | 结果偏差 |
|---|---|---|---|
| `sentiment_temperature` | `portfolio`（间接）/ 多空叙事 | 评分接近默认值，情绪维度权重失真 | 市场热度判断不敏感 |
| `data.xueqiu_sentiment` | `sentiment` 本体 | 仅保留 Tavily 路径 | 散户拥挤度信号缺失 |
| `news.success=False` 或 `data.news` 空 | 多空/组合 | 新闻评分退回中性假设 | 事件驱动判断钝化 |
| `data.announcements` 空 | 新闻分析 | 未配 `XQ_A_TOKEN` 或雪球公告接口无数据 | 公告催化识别能力下降 |

### 2.5 多空研究员依赖风险

| 缺失字段 | 主要消费者 | 降级行为 | 结果偏差 |
|---|---|---|---|
| `bull.bull_case` | `risk` | `upside_pct` 使用默认值（如 17） | 仓位计算不贴合实际 |
| `bear.bear_case` | `risk` | `downside_pct` 使用默认值（如 15） | 风险暴露可能低估/高估 |
| `bullish_score` 缺失 | `portfolio` | 多头评分退回默认值 | 综合评分分辨率下降 |
| `bearish_score` 缺失 | `portfolio` | 空头评分退回默认值（反向后影响总分） | 风险倾向表达变钝 |

### 2.6 风控与组合依赖风险

| 缺失字段 | 主要消费者 | 降级行为 | 结果偏差 |
|---|---|---|---|
| `risk.position_calculator.recommended` | `portfolio` | 组合经理使用规则化默认仓位 | 资金管理个性化下降 |
| `risk.stop_loss_plan.hard_stop.price` | `portfolio` | 回落到 `current_price * 0.85` | 止损位精度下降 |
| `port.decision` | 报告生成 | 报告缺少最终动作与评分矩阵 | 研报可执行性大幅下降 |
| `port.trade_plan` | 报告生成 | 入场/止损/止盈信息不完整 | 仅剩分析，缺交易方案 |

---

## 3. 建议优先保障的“硬依赖字段”

以下字段建议作为运行健康检查（Health Check）必检项：

1. `phase1.technical.data.current_price`（没有它就很难进入执行层）
2. `phase1.fundamental.success`（多空+风控+组合都依赖）
3. `bull.bull_case` 与 `bear.bear_case`（影响风险收益比）
4. `risk.stop_loss_plan.hard_stop.price`（交易可执行性关键）
5. `port.decision` + `port.trade_plan`（最终报告核心）

---

## 4. 可选：降级标记规范（便于报告透明）

建议在各 Agent 返回中统一增加：

- `degraded: true/false`
- `degrade_reasons: [ ... ]`
- `missing_fields: [ ... ]`

这样在最终研报中可以自动输出“本次分析降级说明”，避免用户误把降级结果当作完整结果。

