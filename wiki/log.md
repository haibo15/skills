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

## [2026-04-06 21:00] ingest | 投资学习方法论迁移

**操作**：将 memory/ 下的4个笔记文件迁移到 wiki

**详情**：
- 将冰冰小美投资体系、塔勒布思想、索普投资思想、卡片盒笔记法迁移到 wiki
- 迁移文件：
  - `bingbing-xueqiu.md` → `sources/investment/bingbing-xueqiu.md` + `pages/concepts/investment/冰冰小美投资体系.md`
  - `taleb-notes.md` → `sources/investment/taleb-notes.md` + `pages/concepts/investment/塔勒布思想.md`
  - `thorp-notes.md` → `sources/investment/thorp-notes.md` + `pages/concepts/investment/索普投资思想.md`
  - `feishu-wiki-shonan.md` → `sources/study/zettelkasten-shonan.md` + `pages/concepts/study/卡片盒笔记法(Zettelkasten).md`
- 同步更新 index.md（投资概念 + 学习方法概念页）
- 删除原 memory/ 下的4个文件（已迁移完成）

---

## [2026-04-06 21:07] meta | LLM Wiki 原始文档入库

**操作**：保存 Karpathy LLM Wiki 原始文档

**详情**：
- 新增 `sources/meta/llm-wiki-origin.md`（中文翻译版）
- 原始英文文档：Karpathy 的 gist（https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f）
- 用途：作为 Wiki 建立的理论依据，供后续参考

---

## [2026-04-06 21:14] update | 外部数据源索引更新

**操作**：更新 index.md 中的 wolai 数据源配置

**详情**：
- 区分「标准工作看板父页面」和「标准工作组数据库」
- 数据库：5XpxNbVCvjvFrokaAgjxsB（最常用）
- 父页面：avjxQ3G48QFQvTSNJVnBb（包含数据表格+多个子页面）

---

## [2026-04-06 22:08] meta | LLM Wiki 定位确认

**操作**：明确 Wiki 与 Zettelkasten 的关系

**关键结论**：
- Wiki 基于 **Karpathy LLM Wiki 模式**，非 Zettelkasten
- Zettelkasten 卡片笔记法是 Wiki 的**参考思想**（强调知识网络化积累）
- 两者核心区别：LLM Wiki 由 AI 增量维护，人类负责判断；Zettelkasten 由人类书写卡片
- Wiki 的优势：LLM 不厌倦、不遗漏、能批量处理跨页更新

---

## [2026-04-06 22:16] update | schema.md + log.md 完善

**操作**：更新 schema.md 定位 + 补全 log.md

**schema.md 变更**：
- 新增「Wiki 定位」章节，明确基于 LLM Wiki 模式
- 新增「Wiki vs Zettelkasten」说明
- 新增投资概念概念页（冰冰小美、塔勒布、索普）

**log.md 变更**：
- 补全今日所有操作记录

---

*本文件由小猪自动维护，每次操作后追加条目～*
