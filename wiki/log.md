# Wiki Log — 知识库操作日志

> 格式：`## [日期] 操作类型 | 标题`
> 示例：`## [2026-04-06] ingest | 初始化 Wiki 结构`

---

## [2026-04-08] restructure | 实体页迁移至研报系统

**操作**：restructure

**背景**：研报系统（skills/multi-agent-research/reports/）已包含 5400+ 个 A 股公司的完整 business_profile研报，完全可以作为实体页使用，无需在 wiki/pages/entities/companies/ 维护重复的空骨架。

**具体操作**：
1. 删除 wiki/pages/entities/companies/ 下 6 个空骨架文件：002602_世纪华通、09868_小鹏集团、300277_汽轮科技、300596_利安隆、513050_中概互联、601101_昊华能源
2. 新建 wiki/pages/entities/研报总览.md，作为研报系统的入口说明页
3. 更新 wiki/index.md，移除旧的实体页列表，改为链接至研报总览
4. 更新 scripts/wiki_lint.py：
   - 修复代码前缀问题（深市 SZ/沪市 SH）
   - 实体页来源从 wiki/pages/entities 改为 reports 目录
   - 缺口检查改为持仓个股是否有 business_profile

**结论**：研报系统 = 实体页仓库，wiki 只负责概念页 + 研究笔记 + 来源资料。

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

## [2026-04-07 14:25] migrate | Claude Code 源码学习迁移至 Wiki

**操作**：将 learnings 目录下的 Claude Code 源码学习笔记迁移到 Wiki

**详情**：
- learnings 目录仅有 Claude Code 相关内容（5个文件），决定整体迁移
- 新增 `sources/study/claude-code-source/` 存放原始笔记：
  - 00-索引.md
  - 11-目录结构详解.md
  - 12-记忆系统.md
  - 13-Dream自动记忆整合.md
  - 14-ForkedAgent模式.md
- 新增 `pages/concepts/tech/Claude-Code架构分析.md` 精华总结页
- 更新 index.md（添加技术概念页入口）
- 飞书文档 C5JJwuWWdipaW1kr8x8cx8QTn4f 保留（综合性报告备份）

**注意**：
- 01-10 详细笔记原文件已丢失，未能迁移
- 15-17 待学内容未完成

---

## [2026-04-07 22:57] update | schema.md 新增自动摘要和 Lint 规范

**操作**：
- 新增「1.5 自动摘要（AutoSummary）」规范
  - 定义摘要页格式（type: summary）
  - 存放位置：`pages/summaries/[类型]/`
  - 摘要生成原则：忠实原文、结构化、关联已有、标注疑问
- 新增「3. Lint 健康检查」规范
  - 矛盾检查（Contradiction）：同一实体不同页面的说法一致性
  - 过时检查（Staleness）：超过3个月未更新的内容
  - 孤儿页检查（Orphan）：没有被引用的页面
  - 缺口检查（Gap）：重要实体/概念缺少页面
- 更新「1. Ingest」接收方式：支持本地文件路径、URL、飞书文件、雪球链接

**背景**：根据 Karpathy LLM Wiki 原文章节，对应补充了我们缺失的自动摘要和 Lint 功能。

---

## [2026-04-07 23:18] setup | 创建飞书 Wiki 知识库

**操作**：在飞书创建「小猪知识库」Wiki 空间

**详情**：
- 飞书空间 ID：`7626037646791297986`
- 空间地址：https://www.feishu.cn/wiki/wikcnCKNBkBUDWPcrfLiMieLeqh
- 创建根目录结构：
  - 📚 知识库总览
  - 📈 投资相关（含持仓公司、大V研究、投资概念）
  - 📖 学习相关（含 Claude Code 源码学习）
  - 💼 工作相关
  - 📋 自动摘要（含投资摘要、学习摘要、工作摘要）

---

## [2026-04-07 23:25] ingest | 自动摘要生成

**操作**：根据已有内容生成首批自动摘要

**详情**：
- 生成摘要：持仓公司总览、世纪华通、犹怜草木君、一只羊满仓、Claude Code 源码学习、投资概念
- 摘要格式：type: summary + source + tags + created + 摘要 + 关键发现 + 关联 + 待验证
- 全部放入 `pages/summaries/[类型]/`

---

## [2026-04-07 23:57] update | 飞书 Wiki 结构整理

**操作**：整理飞书 Wiki 目录结构，解决重复和空目录问题

**详情**：
- 删除重复的子节点
- 创建缺失的「工作摘要」子目录
- 确认所有摘要放入对应分类子目录
- 确认根目录4个一级节点平级
- 同步更新本地 index.md（添加飞书 Wiki 入口）

*本文件由小猪自动维护，每次操作后追加条目～*
