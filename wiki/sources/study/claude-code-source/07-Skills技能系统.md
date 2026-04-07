# Claude Code Skills 技能系统

> 版本：v2.1.88
> 源文件：`src/skills/loadSkillsDir.ts`（34KB）

---

## 概述

Skills 系统允许用户定义自定义技能，通过 SKILL.md 文件组织，每个 skill 包含描述、参数、hooks 等。

---

## SKILL.md 格式

```markdown
---
name: Custom Skill Name
description: What this skill does
allowed-tools:
  - Read
  - Edit
  - Bash
when_to_use: When to use this skill
arguments:
  - name: arg1
    description: First argument
hooks:
  BeforeTool:
    - name: myHook
      hooks: bash
      command: ./check.sh
paths:
  - "src/**/*.ts"  # 条件加载
---

# Skill Content

Here is the skill implementation...
```

---

## 加载优先级

```typescript
getSkillDirCommands(cwd: string):
  1. managed: ${managed_path}/.claude/skills
  2. user: ~/.claude/skills
  3. project: <project>/.claude/skills
  4. plugin: 插件提供
  5. bundled: 内置捆绑
  6. mcp: MCP 服务器
  7. commands (legacy): <dir>/commands/
```

---

## 动态技能发现

```typescript
// 文件变更时自动发现附近的 skills
async function discoverSkillDirsForPaths(filePaths: string[]): Promise<string[]>

// 条件技能激活（基于 paths）
function activateConditionalSkillsForPaths(
  filePaths: string[],
  cwd: string
): string[]
```

---

## 对 OpenClaw 的借鉴

**可直接复制的设计：**
1. SKILL.md 格式（frontmatter + markdown 内容）
2. paths 条件加载（文件变更时激活相关 skill）
3. allowed-tools 限制可用工具

---

*最后更新：2026-04-07*
