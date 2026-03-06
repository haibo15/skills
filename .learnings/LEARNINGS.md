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
- Recurrence-Count: 1 (optional)
```

---

## 索引

<!-- 在此添加新条目的简短索引 -->
- LRN-20260306-001: 复杂任务拆分原则

## [LRN-20260306-001] config

**Logged**: 2026-03-06T20:35:00+08:00
**Priority**: medium
**Status**: closed
**Area**: config

### Summary
复杂任务拆分原则 - 邮件检查任务分成2个

### Details
用户将邮件检查任务分成2个独立任务（邦盛企业邮箱 + 163邮箱），避免一个任务内切换多个配置导致不稳定。

### Suggested Action
设计任务时，优先拆分复杂度，一个任务只做一件事

### Metadata
- Source: user_feedback
- Related Files: skills/imap-smtp-email/scripts/
- Tags: task-design, stability

---

