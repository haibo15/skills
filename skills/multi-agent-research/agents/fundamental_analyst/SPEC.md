# 基本面分析师 SPEC.md

## 1. 架构说明

```
agent.py（主入口）
    ├── data_fetcher.py     # Tushare API 调用，获取原始数据
    ├── calculator.py      # 聚合入口，export 各子模块
    ├── key_metrics.py     # 计算核心指标（估值/成长性/ROE/趋势）
    ├── financial_score.py  # 综合评分（成长35% + 盈利30% + 估值25% + 质量10%）
    ├── calculator_enrichment.py  # 现金流/负债/预告快报对齐
    ├── report_formats.py   # 预告/快报格式化
    ├── metrics.py          # 工具函数（累计转单季/YoY/QoQ/趋势/PE年化）
    ├── industry_percentile.py  # 同行业估值粗分位
    └── __init__.py         # 导出
```

### 文件行数

| 文件 | 职责 | 行数 |
|------|------|------|
| `agent.py` | 主入口，调用 fetcher + calculator | ~130 |
| `data_fetcher.py` | Tushare 数据获取 | ~280 |
| `calculator.py` | 聚合导出 | ~50 |
| `key_metrics.py` | 核心指标计算 | ~180 |
| `financial_score.py` | 综合评分 | ~270 |
| `calculator_enrichment.py` | 现金流/负债/对齐 | ~200 |
| `report_formats.py` | 预告/快报格式化 | ~130 |
| `metrics.py` | 工具函数 | ~300 |
| `industry_percentile.py` | 同业分位 | ~200 |

---

## 2. 核心算法

### 2.1 动态 PE 预估

```
动态PE = 当前股价 ÷ 年化预估EPS
年化EPS = 报告期累计 basic_eps × 系数（end_type 判断）
```

| end_type | 含义 | 系数 |
|----------|------|------|
| 1 | Q1 累计 | ×4 |
| 2 | 中报（Q1+Q2 累计） | ×2 |
| 3 | 三季报（Q1+Q2+Q3 累计） | ×4/3 |
| 4 | 年报 | ×1 |

**前提**：`basic_eps` 是报告期**累计值**，系数假设各期业绩分布与历史可比（有季节性则偏差大）。

### 2.2 累计值转当季值

Tushare `income` 季度数据（Q1/Q2/Q3）是**累计值**，不能直接用于 QoQ/Yoy。

```
Q1当季 = Q1累计
Q2当季 = Q2累计 - Q1累计
Q3当季 = Q3累计 - Q2累计
Q4当季 = 年报全年 - Q3累计
```

### 2.3 同行业估值分位

1. 取标的最近交易日 `trade_date`
2. `daily_basic(trade_date=当日)` 全市场截面
3. `stock_basic(list_status=L)` 取 ts_code → industry 映射
4. 筛同业（industry 相同，PE_TTM>0，PB>0）
5. 计算标的在同业中的 PE_TTM 分位、PB 分位

跳过：港股/美股（.HK/.US）、银行/保险/证券/多元金融、同业不足5家。

---

## 3. 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-19 | 初始版本，动态PE预估落地 |
| 2026-03-20 | 成长性分析（YoY/QoQ/趋势）完整落地；三档PE体系统一 |
| 2026-03-21 | 综合分 = 成长35%+盈利30%+估值25%+质量10%；预告/快报对齐；同业分位修正估值 |
