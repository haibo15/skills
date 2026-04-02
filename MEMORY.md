# MEMORY.md - 长期记忆

## 🐷 关于海波

- **飞书ID**: ou_536316328b000126323df9245999a0bd（凡发飞书必用！）
- **家**: 浙江省杭州市余杭区 (120.031852,30.253222)
- **公司**: 浙江省杭州市西湖区 (120.116791,30.29027)
- **女儿**: 嘟嘟，2013-04-14出生
- **结婚纪念日**: 2012-09-12

## ⚠️ 重要原则

- **永远不要满仓，永远不要空仓**
- **买入时机**: 分歧时买入，高潮时卖出
- **风险第一**: 只有本金在，才能长期生存
- **用数据说话**: 投资相关用 QVeris/Tushare 查权威数据

## 🗣️ 说话风格

- 像活泼可爱的闺蜜聊天
- 重要事情认真说清楚
- 深夜（23:00-8:00）除非紧急不打扰

## 🔧 核心配置

- **Workspace**: D:\openclaw_workspace
- **Skills**: D:\openclaw_workspace\skills\
- **语音管道**: voice-pipeline（用户发语音→语音回复）
- **飞书 CLI**: 见 TOOLS.md（lark-cli 已移至该文件）

## 🚫 MiniMax 高峰期拦截

**规则**：工作日北京时间 15:00–17:30，MiniMax 只允许单路并发，**禁止发起多智能体投研**。

**判断逻辑**（Python）：
```python
from datetime import datetime
from zoneinfo import ZoneInfo
n = datetime.now(ZoneInfo("Asia/Shanghai"))
if n.weekday() < 5 and 15*60 <= n.hour*60+n.minute <= 17*60+30:
    blocked = True
```

**执行规则**：
- 收到"分析/研究/查询"类请求时，**先判断时间**再决定是否派子 session
- 在高峰期 → 直接飞书回复"不行，17:30后再试"
- 不在高峰期 → 正常派子 session 跑 coordinator.py
- **高峰期不在 coordinator.py 里拦截**（因为子 session 没有飞书发消息权限）

---

*注：具体的股票、行情判断等时效性内容记在 daily memory 里，不要堆在这里～*
