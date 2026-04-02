# 🐷 多智能体投研报告：{{stock_name}} ({{stock_code}})

> **生成时间：** {{report_date}}
> **股票代码：** 与 `reports/<代码>_<名称>/` 及索引 `reports_index.json` / `index.html` 一致（A 股为 `SH######` / `SZ######`，北交所为 `BJ92xxxx`。）
> **分析框架：** Multi-Agent Research System v1.0
> **免责声明：** 本报告由 AI 自动生成，仅供参考，不构成投资建议。

---

## 📊 综合决策

| 维度 | 评分 | 状态 | 核心结论 |
|------|------|------|----------|
| **综合评分** | **{{overall_score}}/100** | {{decision_emoji}} {{decision}} | — |
| 基本面 | {{fundamental_score}} | {{fundamental_status}} | {{fundamental_summary}} |
| 技术面 | {{technical_score}} | {{technical_status}} | {{technical_summary}} |
| 情绪面 | {{sentiment_score}} | {{sentiment_status}} | {{sentiment_summary}} |
| 新闻面 | {{news_score}} | {{news_status}} | {{news_summary}} |
| 多头 | {{bullish_score}} | — | {{bullish_summary}} |
| 空头 | {{bearish_score}} | — | {{bearish_summary}} |
| 风控 | {{risk_score}} | {{risk_level}} | {{risk_summary}} |

**决策：** {{decision}}（置信度：{{conviction}}）

{{restructuring_warning}}

---

{{#if business_profile_available}}
## 🏢 公司业务档案

> 本报告新闻/多空分析已结合 Phase0 公司业务档案；以下为档案正文，其它章节不重复粘贴全文。

{{business_profile}}

---
{{/if}}

## 🎯 操作方案

| 项目 | 内容 |
|------|------|
| **买入区间** | {{entry_range}} |
| **初始仓位** | {{initial_position}} |
| **加仓计划** | {{add_position}} |
| **最大仓位** | {{max_position}} |
| **止损位** | {{stop_loss}}（{{stop_loss_pct}}） |
| **目标价1** | {{target_1}} |
| **目标价2** | {{target_2}} |
| **持有期** | {{holding_period}} |

---

## ⚠️ 核心风险

{{core_risks_text}}

---

## 📋 分析师详细报告

### 1. 基本面分析 ✅

**评分：** {{fundamental_score}}/100

{{fundamental_report}}

{{tracking_summary}}

{{forecast_section}}

---

### 2. 技术分析 ✅

**评分：** {{technical_score}}/100

{{technical_report}}

---

### 3. 情绪分析 ✅

**评分：** {{sentiment_score}}/100

{{sentiment_report}}

---

### 4. 新闻分析 ✅

**评分：** {{news_score}}/100

{{news_report}}

---

### 5. 多头辩论 ✅

**评分：** {{bullish_score}}/100

{{bullish_report}}

---

### 6. 空头辩论 ✅

**评分：** {{bearish_score}}/100

{{bearish_report}}

---

### 7. 风险管理 ✅

| 项目 | 说明 |
|------|------|
| **多空输入** | {{risk_inputs_degraded_display}} |
| **流动性说明** | {{liquidity_note_display}} |

**评分：** {{risk_score}}/100

{{risk_report}}

---

## 📈 组合经理决策

**综合评分：** {{overall_score}}/100

{{portfolio_report}}

---

## 🔔 后续跟踪

| 周期 | 跟踪事项 |
|------|----------|
| **每日** | {{daily_monitor}} |
| **每周** | {{weekly_monitor}} |
| **每月** | {{monthly_monitor}} |

---

*本报告由多智能体投研框架自动生成 | 仅供参考，不构成投资建议*
