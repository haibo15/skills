---
name: portfolio-sync
description: 股票持仓更新与同步工具。优先使用最终持仓模式：当用户说“更新股票持仓”并给出更新后的持仓列表时，只更新用户明确提到的标的；未说明清仓的原持仓保持不动。完成后再同步到 xueqiu-summary 和 stock-monitor。
---

# Portfolio Sync - 持仓同步工具

##触发条件

当用户说以下任一指令时，调用此 skill：
- "更新股票持仓"
- "同步持仓"
- "刷新持仓"

## 推荐模式

**默认采用：最终持仓模式**

原因：
- 成交明细模式需要推算新成本，容易出错
- 最终持仓模式最稳，用户直接给出更新后的结果

##规则

### 核心规则
1. 用户给我**最终持仓**
2. 我先更新 `D:\openclaw_workspace\portfolio.md`
3. 再同步到：
 - `D:\openclaw_workspace\skills\xueqiu-summary\portfolio.json`
 - `D:\openclaw_workspace\skills\stock-monitor\watchlist.json`

### 保留规则
- **只更新用户明确提到的股票**
- **如果用户没有明确说某只股票清仓，就不动原持仓**
- **如果用户明确说清仓某股票，才从持仓中删除**

## 数据源

**主数据源**: `D:\openclaw_workspace\portfolio.md`

## 同步目标

| Skill | 配置文件 | 路径 |
|-------|---------|------|
| xueqiu-summary | portfolio.json | `D:\openclaw_workspace\skills\xueqiu-summary\portfolio.json` |
| stock-monitor | watchlist.json | `D:\openclaw_workspace\skills\stock-monitor\watchlist.json` |

## 执行流程

### 步骤1：接收用户输入
优先接收这种格式：
- `华能国际3900股 成本7.008`
- `小鹏汽车-W200股 成本63.831`
- `清仓 中概互联`

### 步骤2：读取现有 portfolio.md
先读取当前总持仓，作为基线。

### 步骤3：局部更新 portfolio.md
- 用户提到的股票 → 更新为用户给出的最新持仓
- 用户明确说清仓 → 删除该股票
- 用户没提到的股票 → 保持不变

### 步骤4：同步到 xueqiu-summary
从更新后的 `portfolio.md`生成并写入 `portfolio.json`。

### 步骤5：同步到 stock-monitor
从更新后的 `portfolio.md`生成并写入 `watchlist.json`。

### 步骤6：回复用户
回复本次：
- 更新了哪些股票
- 清仓了哪些股票
- 保留未动哪些股票（如有必要）
- 已同步哪些文件

##代码规则

| 市场 | xueqiu symbol | xueqiu market | stock-monitor market |
|------|---------------|---------------|---------------------|
| A股上海 | SH+代码 | A | sh |
| A股深圳 | SZ+代码 | A | sz |
| 港股 | 数字代码 | HK | hk |
| 美股 | 字母代码 | US | us |

## ETF识别

名称含 "ETF" 的标的需要设置 `"type": "etf"`，alerts 阈值不同：
- `change_pct_above`:2.0
- `change_pct_below`: -2.0
- `volume_surge`:1.8

## 推荐输入格式

### 最终持仓模式（推荐）
- `更新股票持仓：华能国际3900股 成本7.008；小鹏汽车-W200股 成本63.831`
- `更新股票持仓：券商ETF40000股 成本1.11`
- `更新股票持仓：清仓 中概互联`

## 输出示例

```text
✅ 已更新持仓并完成同步

本次更新：
- 华能国际 →3900股，成本7.008
- 小鹏汽车-W →200股，成本63.831

未提及持仓保持不变。

已同步：
- portfolio.md
- xueqiu-summary/portfolio.json
- stock-monitor/watchlist.json
```
