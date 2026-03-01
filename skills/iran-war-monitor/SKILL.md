# Iran War Monitor Cron Skill

This skill runs the Iran War Monitor script and sends results via Feishu.

## What it does

1. Runs the Iran War Monitor script
2. Checks if monitor should stop (ceasefire > 90%, manual stop, etc.)
3. Sends results to Feishu

## How to use

When triggered by cron job with message "运行伊朗战争监控脚本":

1. Run the script:
```bash
node D:\openclaw_workspace\scripts\iran-war-monitor.js
```

2. Parse the output between [FEISHU_MSG_START] and [FEISHU_MSG_END]

3. Send the message to Feishu user

## Stopping the monitor

Tell the user to delete the state file:
```
del D:\openclaw_workspace\memory\iran-war-monitor-state.json
```

Or just tell me "停止伊朗战争监控"
