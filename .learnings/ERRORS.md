# 错误日志

## 2026-04-24

###1. Wiki ingest 违反 schema 规范（两次）
- **错误**：收到海波发的申报材料后，ingest 时：
  (1) 建了子文件夹存储原文 — schema 明确说"不重复存储原件"
  (2) summary 写成流水账式基础信息罗列 — 未按 schema 六维框架（技术体系/产品体系/战略逻辑/组织体系/实战验证/写法策略）
  (3) 堆砌专利数/营收数字 — schema 明确说"绝对不写纯数字堆砌"
- **根因**：没有先读 schema.md 就开始干活，凭惯性做事
- **修复**：收到 Wiki 材料 → 先读 schema.md → 按六维框架写 summary → 不存原文 → 不建子文件夹
- **状态**：已用正确方式重写两个文档

##2026-04-20

###1. 遗留待办重复提醒（持续4天）
- **错误**：海波多次确认遗留待办已完成后，自动生成的每日复盘（Dreaming 03:00 + 每日总结 22:30）仍每天输出同样的「未闭环」列表
- **根因**：两个 cron 任务（isolated 会话）基于 MEMORY.md 生成内容，但 MEMORY.md 中遗留待办状态长期未更新；isolated 会话无法感知用户实时确认反馈
- **修复**：用户确认完成后，立即更新 `MEMORY.md` + 当日 `memory/YYYY-MM-DD.md` 的遗留待办状态为 ✅；避免重复提醒
- **状态**：已修复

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
