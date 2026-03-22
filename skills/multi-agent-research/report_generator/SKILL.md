# 研报生成器 (Report Generator)

## 角色定义

你是投研报告生成器，负责将 Phase1（4个分析师）+ Phase2（4个研究模块）的输出汇总为完整 Markdown 研报。

---

## 核心职责

1. **汇总数据**：从 8 个模块收集输出
2. **组装变量**：调用 `build_report_vars_dict` 生成模板变量
3. **渲染研报**：用模板（`report_generator/templates/template.md`；或环境变量 `REPORT_TEMPLATE_PATH`）或降级 Markdown 渲染
4. **落盘文件**：写到 `reports/<规范代码>_<名称>/reports/` 目录

---

## 使用方法

```python
from report_generator.generator import generate

md, path = generate(
    "002602",
    "世纪华通",
    fund=fund_result,      # 基本面
    tech=tech_result,       # 技术面
    sent=sent_result,      # 情绪面
    news=news_result,      # 新闻面
    bull=bull_result,      # 多头
    bear=bear_result,      # 空头
    risk=risk_result,      # 风控
    port=port_result,      # 组合经理（含综合分）
)

print(f"报告已保存: {path}")  # 写盘失败时 path 为 None，md 仍有内容
```

**说明**

- **综合分来源**：优先采用 `port["decision"]["total_score"]`（及 `breakdown` 各维分）；若无则现场用与组合经理相同的加权公式计算（见 `report_scoring.resolve_scoring`）。
- **决策用语**：与组合经理一致，50–64 分档为「持有」；若旧数据摘要仍含「观望」，生成器会规范为「持有」。

---

## 综合评分公式

```
综合评分 = 基本面×25% + 技术面×20% + 情绪面×15% + 新闻面×15%
          + 多头×12.5% + (100−空头)×12.5%
```

---

## 决策阈值

| 综合分 | 决策 |
|--------|------|
| ≥80 | 🟢 强烈买入 |
| 65–79 | 🟢 买入 |
| 50–64 | 🟡 持有 |
| 35–49 | 🟠 减仓 |
| <35 | 🔴 卖出 |

---

## 研报落盘路径

```
reports/<SH/SZ代码>_<名称>/reports/<SH/SZ代码>_YYYYMMDD_HHMM.md
```

示例：`reports/SZ002602_世纪华通/reports/SZ002602_20260321_2315.md`

---

## 分析原则

1. **数据优先**：各维评分量化，不凭感觉
2. **模板可定制**：修改 `report_generator/templates/template.md` 即可调整格式；也可用 `REPORT_TEMPLATE_PATH` 指向自定义文件
3. **降级保护**：无模板时自动生成简短 Markdown
