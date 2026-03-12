# 📊 {{date}} {{weekday}} 持仓报告

## 📈 今日汇总
总市值：**{{total_market}}万**
总盈亏：**{{total_profit}}万（{{total_profit_pct}}%）**
上涨：**{{up_count}}只** | 下跌：**{{down_count}}只** | 平盘：**{{flat_count}}只**

---

## 🖥️ 持仓明细

| 股票 | 代码 | 现价 | 涨跌 | 成本 | 浮盈亏 |
|------|------|------|------|------|--------|
{{stock_details}}

---

## 💡 操作建议

**🔥 先处理**：{{to_sell}}
**✂️ 该减仓**：{{to_reduce}}
**✅ 继续持有**：{{to_hold}}
**⛔ 先别买**：{{no_buy}}

---

## 📝 今日小结
{{conclusion}}