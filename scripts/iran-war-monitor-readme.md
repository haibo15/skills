# Iran War Monitor - 伊朗战争每日监控

每天早上9点自动查询Polymarket关于伊朗战争的热门预测，并通过飞书发送给你。

## 判断结束条件

满足任一条件即停止监控：
1. 停火概率 ≥ 90%
2. 特朗普宣布胜利（你告诉我）
3. 你手动停止

## 手动控制

### 停止监控
```bash
# 删除状态文件即可停止
del D:\openclaw_workspace\memory\iran-war-monitor-state.json
```

或者直接告诉我"停止伊朗战争监控"

### 查看状态
```bash
type D:\openclaw_workspace\memory\iran-war-monitor-state.json
```

## 设置定时任务（每天9点）

```bash
# Windows任务计划
schtasks /create /tn "Iran War Monitor" /tr "node D:\openclaw_workspace\scripts\iran-war-monitor.js" /sc daily /st 09:00

# 或者用 cron (Git Bash/WSL)
# 0 9 * * * node /d/openclaw_workspace/scripts/iran-war-monitor.js
```

## 测试运行

```bash
node D:\openclaw_workspace\scripts\iran-war-monitor.js
```

## 输出示例

```
🇮🇷 伊朗战争每日简报
━━━━━━━━━━━━━━━━━━

📊 热门预测投票 Top 5:

1. Iran x Israel/US conflict ends by March 31?
   🔴 64%

2. US x Iran ceasefire by March 31?
   🔴 61%
...
```

## 停止方法

告诉我"停止伊朗战争监控"即可。
