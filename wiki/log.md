# Wiki Log — 知识库操作日志

> 格式：`## [日期] 操作类型 | 标题`
> 示例：`## [2026-04-06] ingest | 初始化 Wiki 结构`

---

## [2026-04-06] setup | 初始化 LLM Wiki

**操作**：setup
**内容**：按照 Karpathy LLM Wiki 模式，为海波搭建个性化知识库

**详情**：
- 创建完整目录结构（sources/ + pages/）
- 写入 schema.md（维护规范）
- 写入 index.md（内容索引）
- 写入 log.md（日志）
- 写入 README.md（入口说明）
- 从 portfolio.md 迁移持仓数据
- 创建持仓总览页：pages/entities/individuals/海波持仓.md
- 创建公司骨架页：
  - pages/entities/companies/002602_世纪华通.md
  - pages/entities/companies/513050_中概互联.md
  - pages/entities/companies/300596_利安隆.md

**变更 [2026-04-06]**：
- 决定删除独立的「海波持仓.md」副本，改为直接引用 portfolio.md（单一数据源原则）

**变更 [2026-04-06]**：
- 根据截图更新 portfolio.md（A股+港股全部持仓，共9只）
- 同步更新 xueqiu-summary/portfolio.json
- 同步更新 stock-monitor/watchlist.json
- 新增建：601101_昊华能源.md、09868_小鹏集团.md
- 更新：002602_世纪华通.md（成本/股数变更）
- 更新：index.md

**工作文档结构 [2026-04-06]**：
- 从海波百度网盘目录树掌握了完整的工作文档结构
- 实际位置：`D:\BaiduSyncdisk`
- Wiki 映射：`wiki/sources/work/`（已建立相同目录结构）
- 重点：01项目申报（含8个子类）、05证明材料、06汇报材料、07标准等
- 明天上班后海波会发送具体文件进行 ingest

**下一步**：
- [ ] 海波上班后接收工作文档并 ingest
- [ ] 补充各公司骨架页的核心投资逻辑
- [ ] 将 output/ 下的研报整理到 sources/investment/reports/
- [ ] 将 stock-monitor 规则整理到 pages/concepts/investment/
- [ ] 告诉小猪第一篇要 ingest 的文档

---

*本文件由小猪自动维护，每次操作后追加条目～*
