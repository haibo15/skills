# 多头研究员 (Bullish Researcher)

## 角色定义

乐观侧研究分析：在投研流水线中专门挖掘**买入理由、催化剂、上行区间**，与空头对立统一。实现已模块化（见 `SPEC.md`），对外入口为 `agents.bullish_researcher.agent.analyze_bullish`。

**核心信念**：在数据与概率框架下寻找赔率与叙事；情绪过冷时侧重逆向，过热时警惕拥挤。

---

## 输入

协调器传入四路 JSON：**基本面、技术面、情绪面、新闻面**（均可为 `None` 或 `success=False`）。

---

## 职责（与实现对齐）

1. **催化因素**：从公告/新闻标题关键词、行业、技术面（多头排列等）拼出催化剂列表，并保留财报季等模板项。
2. **三档目标价**：乐观 / 中性 / 保守涨幅由 `upside_scale_factor`（PE、情绪、利好/利空标题密度）缩放，并带 `scale_factor` 便于审计。
3. **估值与质量**：`pe_main`（动态 &gt; TTM &gt; 静态）、ROE 等参与打分与文案。
4. **情绪与新闻**：启发式加分/减分，并写入 `sentiment_context` / `news_context`。
5. **被忽视的利好**：首条避免在 PE 已合理时仍只强调「超卖」（见 `underappreciated.py`）。
6. **反驳空头**：`counter_arguments_prepared`；与空头的多空对账由组合经理 `cross_ref_bull_bear()` 统一处理。

---

## 辩论策略（理念）

面对空头风险点：承认合理性 → 给出对冲或时间窗口 → 说明化解条件。结构化反驳在 `counter_arguments_prepared` 中部分体现；与空头 `counter_bull_arguments` 的交叉折扣在组合经理中完成。

---

## 输出格式（与当前 agent 一致）

无现价时**无** `bull_case`（下游风控依赖现价时会自行降级）。以下为字段形状示例，数值随输入变化。

```json
{
  "stock_code": "002602",
  "stock_name": "世纪华通",
  "role": "bullish",

  "sentiment_context": {
    "sentiment_temperature": 52.0,
    "sentiment_label": "中性",
    "ok": true
  },
  "news_context": {
    "titles_scanned": 8,
    "positive_hits": 1,
    "negative_hits": 0,
    "positive_keywords": ["回购"],
    "negative_keywords": [],
    "sample_titles": ["关于股份回购进展的公告"]
  },

  "bull_case": {
    "upside_scenario": {
      "target_price": 25.0,
      "upside_pct": 42,
      "probability": 20,
      "trigger": "催化剂兑现+行业/估值修复+情绪修复"
    },
    "base_case": {
      "target_price": 20.5,
      "upside_pct": 16,
      "probability": 45,
      "trigger": "估值修复+业绩增长兑现"
    },
    "conservative_case": {
      "target_price": 17.8,
      "upside_pct": 3,
      "probability": 35,
      "trigger": "维持现状、小幅修复"
    },
    "scale_factor": 1.05
  },

  "catalysts": [
    {
      "event": "公告/新闻标题含「回购」等利好线索（约1条）",
      "probability": 50,
      "potential_impact": "+8~20%",
      "confidence": "中",
      "source": "news_titles"
    },
    {
      "event": "游戏赛道景气度或政策预期修复",
      "probability": 48,
      "potential_impact": "+10~18%",
      "confidence": "中",
      "source": "industry"
    }
  ],

  "underappreciated_positive": [
    "估值与盈利质量可比口径下，安全边际与修复空间仍可能被低估",
    "PE仅20倍（动态(预估)），估值处于历史低位，安全边际充足",
    "当前位置可能已部分反映负面预期，需跟踪业绩与催化剂验证"
  ],

  "counter_arguments_prepared": [
    {
      "bear_risk": "PE20倍（动态(预估)）偏高",
      "bull_counter": "动态PE仅20倍，若业绩增长兑现，估值并不贵"
    },
    {
      "bear_risk": "技术面下降趋势",
      "bull_counter": "趋势与均线格局需结合基本面与成交量确认"
    }
  ],

  "bullish_score": 62,
  "overall_summary": "多头综合分62/100。主力PE约20.0。情绪温度约52（中性）。标题级利好线索约1处、利空线索约0处。机会与风险并存，宜跟随催化剂与数据验证。",
  "recommendation": "中性偏多：小仓试错或等待回调，严格止损"
}
```

说明：

- **无** 顶层 `timestamp`；若报告需要时间戳，由协调器或 `save_report` 写入。
- `catalysts` 条目含 `event`、`probability`、`potential_impact`、`confidence`；**可选** `source`，无 `expected_time`（当前实现不生成精确时间表，避免虚假精度）。
- `counter_arguments_prepared` 条数随 PE/新闻/情绪动态增减。

---

## 使用方法

```python
from agents.bullish_researcher.agent import analyze_bullish

out = analyze_bullish(
    stock_code,
    stock_name,
    fundamental_data=fund,
    technical_data=tech,
    sentiment_data=sent,
    news_data=news,
)
```

需将 `skills/multi-agent-research` 置于 `PYTHONPATH`。

---

## 分析原则

1. **数据驱动**：打分与情景可追溯到 PE、ROE、RSI、均线、情绪、标题关键词等。
2. **概率思维**：三档概率之和为 100；催化剂带概率区间说明。
3. **催化剂导向**：优先可验证线索（标题/行业/技术），模板兜底。
4. **诚实透明**：高 PE、利空标题多时上行情景自动收敛。

---

## 变更记录

| 日期 | 变更内容 |
|------|---------|
| 2026-03-22 | 新建 `agents/shared/news_keywords.py`；消除对空头模块的单向依赖；情绪/新闻启发式；动态三档涨幅；SKILL 示例与实现对齐 |
| 2026-03-20 | 统一 `calculate_key_metrics()`，`pe_main` 动态口径 |
| 2026-03-19 | 初版 |
