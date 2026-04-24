# LEARNINGS.md

记录纠正、知识差距、最佳实践

## 格式

```markdown
## [LRN-YYYYMMDD-XXX] category

**Logged**: ISO-8601 timestamp
**Priority**: low | medium | high | critical
**Status**: pending
**Area**: frontend | backend | infra | tests | docs | config

### Summary
One-line description

### Details
Full context

### Suggested Action
Specific fix

### Metadata
- Source: conversation | error | user_feedback
- Related Files: path/to/file.ext
- Tags: tag1, tag2
- See Also: LRN-20250110-001
- Pattern-Key: xxx (optional)
- Recurrence-Count:1 (optional)
```

---

## 索引

<!-- 在此添加新条目的简短索引 -->
- LRN-20260306-001:复杂任务拆分原则
- LRN-20260309-002: portfolio-sync 必须先更新总账再同步
- LRN-20260309-003: 持仓更新默认采用最终持仓模式，未明确清仓则不动
- LRN-20260419-001: 已完成的任务不再放入待办清单
- LRN-20260414-001: Wiki 构建应直接用 LLM 能力，不依赖脚本
- LRN-20260424-001: Wiki ingest 必须先读 schema.md，按六维框架写 summary

## [LRN-20260306-001] config

**Logged**:2026-03-06T20:35:00+08:00
**Priority**: medium
**Status**: closed
**Area**: config

### Summary
复杂任务拆分原则 - 邮件检查任务分成2个

### Details
用户将邮件检查任务分成2个独立任务（邦盛企业邮箱 +163邮箱），避免一个任务内切换多个配置导致不稳定。

### Suggested Action
设计任务时，优先拆分复杂度，一个任务只做一件事

### Metadata
- Source: user_feedback
- Related Files: skills/imap-smtp-email/scripts/
- Tags: task-design, stability

---

## [LRN-20260309-002] correction

**Logged**:2026-03-09T15:28:00+08:00
**Priority**: high
**Status**: closed
**Area**: docs

### Summary
portfolio-sync 的正确流程是先接收用户交易明细、更新 portfolio.md，再同步到其他文件

### Details
用户纠正：不能只在用户说“更新股票持仓”后直接读取 portfolio.md 再同步。正确做法是先让用户提供今天买卖了哪些股票、数量、成本或直接给出最终持仓，然后先更新 portfolio.md，再同步到 xueqiu-summary/portfolio.json 和 stock-monitor/watchlist.json。

### Suggested Action
所有后续“更新股票持仓”请求，默认采用“先更新总账，再同步”的流程；相关 skill 文档和 TOOLS.md 要保持一致。

### Metadata
- Source: user_feedback
- Related Files: skills/portfolio-sync/SKILL.md, TOOLS.md
- Tags: portfolio, sync, workflow, correction

---

## [LRN-20260309-003] best_practice

**Logged**:2026-03-09T16:39:00+08:00
**Priority**: high
**Status**: closed
**Area**: docs

### Summary
持仓更新默认采用最终持仓模式；未明确清仓的股票保持不动

### Details
用户指出：如果按成交明细模式更新，涉及持仓成本重算，容易出错。更稳的方式是用户直接提供最终持仓。更新时只修改用户明确提到的标的；如果用户没有明确说某只股票清仓，则原持仓不动。

### Suggested Action
portfolio-sync 默认使用最终持仓模式，并把“未明确清仓则不动”设为硬规则，同时同步更新 SKILL.md 与 TOOLS.md。

### Metadata
- Source: user_feedback
- Related Files: skills/portfolio-sync/SKILL.md, TOOLS.md
- Tags: portfolio, sync, best-practice, holding

---

---

## [LRN-20260419-001] workflow

**Logged**:2026-04-19T22:50:00+08:00
**Priority**: high
**Status**: closed
**Area**: docs

### Summary
已完成的任务不再放入待办清单

### Details
海波多次提醒：一旦任务完成并确认，就要从待办清单中移除，不要再重复标记为待办。同样的情况出现在复盘日报里，待办事项中反复出现已经完成的内容。

### Suggested Action
1. 每日复盘时，逐项确认待办状态，完成即标记完成，不遗留
2. 日常对话中，如果用户确认某事已完成，立即同步更新相关清单
3. 建立「已闭环事项」的记录习惯，而非反复放入待办

### Metadata
- Source: user_feedback
- Related Files: memory/, AGENTS.md
- Tags: workflow, task-management, correction

---

## [LRN-20260414-001] best_practice

**Logged**:2026-04-14T19:33:00+08:00
**Priority**: high
**Status**: open
**Area**: docs

### Summary
Wiki 知识库构建应直接使用 LLM 能力，不应依赖脚本操作文件

### Details
海波明确指出：Wiki 知识库应该完全基于大模型能力构建。正确流程是：读完文档 → LLM 直接总结、提炼、关联 → LLM 直接写 summary 和关联文档。错误做法是：读一遍 → 写 Python 脚本 → 跑脚本 → 检查结果。LLM 最擅长的就是理解、归纳、连接，这些能力本来就应该直接用，而不是绕一圈让脚本代劳。

### Suggested Action
以后收到 Wiki 材料：直接用 LLM 能力完成 ingest 全流程，不写临时脚本。未来如果需要自动化，考虑在 skills/ 里开发可复用的正式 skill，而不是在 temp/ 里写一次性脚本。

### Metadata
- Source: user_feedback
- Related Files: AGENTS.md, wiki/
- Tags: wiki, llm-first, workflow, best-practice

---

## [LRN-20260424-001] best_practice

**Logged**:2026-04-24T09:57:00+08:00
**Priority**: critical
**Status**: closed
**Area**: docs

### Summary
Wiki ingest 必须先读 schema.md，按六维框架写 summary；不建子文件夹，不存原文

### Details
海波两次发申报材料让我 ingest，我都没有先读 schema.md 就凭惯性干活，导致：
(1) 建了子文件夹存储 docx 原文 — schema 明确说原件在 BaiduSyncdisk，不重复存储
(2) summary 写成流水账式基础信息罗列 — schema 规定必须按六维框架：技术体系/产品体系/战略逻辑/组织体系/实战验证/写法策略
(3) 堆砌专利数/营收数字 — schema 明确说"绝对不写纯数字堆砌"

### Suggested Action
收到 Wiki 材料后，第一步永远是读 schema.md，然后再开始干活。

**标准 ingest 流程**：
1. 读 schema.md（确认框架要求）
2. 用 pandoc 读取 docx 原文
3. 按六维框架写 summary.md，直接存到对应分类目录（不建子文件夹）
4. 更新 index.md 和 log.md
5. 如需更新 bangsheng_profile.md，一并更新

### Metadata
- Source: user_feedback
- Related Files: wiki/schema.md, wiki/index.md, wiki/log.md, AGENTS.md
- Tags: wiki, schema, workflow, correction
