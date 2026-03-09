# 错误日志

##2026-03-09

###1. stock-monitor 在 Windows PowerShell 下直接运行失败
- **错误**：`python monitor.py` 命中 WindowsApps 的 `python.exe` 别名，命令直接退出；改用 `py monitor.py` 后，脚本又因控制台默认 `gbk` 编码在输出 emoji 时触发 `UnicodeEncodeError`
- **影响**：股票监控脚本可能无法按计划输出预警，cron/自动任务容易静默失败
- **修复**：运行时使用 `py`，并设置 `PYTHONIOENCODING=utf-8`。验证可用命令：`$env:PYTHONIOENCODING='utf-8'; py monitor.py`
- **状态**：已识别，待固化到自动任务/脚本启动方式

##2026-03-06

###1. 飞书推送未指定用户ID
- **错误**：cron job触发时没有指定飞书用户ID
- **影响**：消息可能发送失败或发错地方
- **修复**：需要在 cron job 中添加目标用户，或使用默认推送逻辑
- **状态**：待修复
