## [ERR-20260305-001] cron任务未指定飞书ID

**Logged**: 2026-03-05T17:10:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
创建每日持仓更新定时任务时，忘记指定飞书用户的ID，导致消息发送失败

### Error
```
delivery.to: undefined (未指定target)
```

### Context
- 命令: openclaw cron add --name "每日持仓更新" --cron "30 16 * * 1-5" --message "..." --channel feishu --announce
- 问题: 没有加 --to 参数指定用户ID

### Suggested Fix
- 修复命令: openclaw cron edit <job-id> --to ou_536316328b000126323df9245999a0bd
- 添加规则: 凡是发送到飞书，都要先检查 target/to 参数是否正确

### Metadata
- Reproducible: yes
- Related Files: AGENTS.md

### Resolution
- **Resolved**: 2026-03-05T17:11:00+08:00
- **Notes**: 已添加规则到AGENTS.md，飞书ID: ou_536316328b000126323df9245999a0bd

---
