# MEMORY.md - 长期记忆

## Workspace位置

- **重要：** Workspace已从C盘移动到D盘
- 路径：`D:\openclaw_workspace`
- 对应的skills也在这里：`D:\openclaw_workspace\skills\`

---

## 2026-03-01 工作记录

### Weather Skill 完善
- 原skill只有文档，没有脚本
- 新增 `scripts/weather.ps1`
- 功能：查询任意城市3天天气预报
- API：Open-Meteo（免费，无需key）
- 测试成功：`powershell -ExecutionPolicy Bypass -File "D:\openclaw_workspace\skills\weather\scripts\weather.ps1" 城市名
