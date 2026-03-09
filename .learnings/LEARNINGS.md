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
