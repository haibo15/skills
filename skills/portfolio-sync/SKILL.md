---
name: portfolio-sync
description: 股票持仓更新与同步工具。支持两种模式：1）用户直接给出持仓；2）从飞书表格读取持仓。优先使用最终持仓模式。
---

# Portfolio Sync - 持仓同步工具

## 触发条件

当用户说以下任一指令时，调用此 skill：
- "更新股票持仓"
- "同步持仓"
- "刷新持仓"
- "从飞书同步持仓"

## 数据源

**支持两种模式：**

### 模式1：用户直接给出（默认）
用户直接给出持仓列表

### 模式2：从飞书表格读取
从飞书多维表格读取持仓数据：
- 表格链接：https://my.feishu.cn/sheets/LN4hs7ll9hKVnKtP08jcHLVDnYb
- App Token: HpDybMU2raowEbs0UIuczC7hnUh
- Table ID: tbluCfU7LxOBFLKM

## 读取逻辑

1. 调用飞书 API 读取表格数据
2. 解析字段：
   - 股票代码
   - 股票名称
   - 股数
   - 成本价
   - 更新日期

## 同步规则

### 核心规则
1. 读取飞书表格的**最新持仓**
2. 覆盖更新 `D:\openclaw_workspace\portfolio.md`
3. 同步到：
   - `D:\openclaw_workspace\skills\xueqiu-summary\portfolio.json`
   - `D:\openclaw_workspace\skills\stock-monitor\watchlist.json`

### 保留规则
- **飞书表格有的股票 → 更新**
- **飞书表格没有的股票 → 视为清仓（删除）**

## 执行流程

### 步骤1：读取飞书表格
调用飞书 API 获取表格数据

### 步骤2：解析数据
提取字段：
- 股票代码
- 股票名称
- 股数
- 成本价
- 更新日期

### 步骤3：写入 portfolio.md
覆盖更新总账文件

### 步骤4：同步到 xueqiu-summary
从 portfolio.md 生成并写入 portfolio.json

### 步骤5：同步到 stock-monitor
从 portfolio.md 生成并写入 watchlist.json

### 步骤6：回复用户
回复本次同步结果

## 代码规则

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

## 输出示例

```text
✅ 已从飞书表格同步持仓

共同步 11 只股票：
- 华能国际 600011.SH 3900股 成本7.008
- 世纪华通 002602.SZ 36800股 成本20.206
...

已同步：
- portfolio.md
- xueqiu-summary/portfolio.json
- stock-monitor/watchlist.json
```
