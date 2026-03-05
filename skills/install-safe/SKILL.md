---
name: install-safe
description: 安全扫描安装 Skill - 安装前先用 snyk 扫描安全问题
metadata:
  requires:
    commands:
      - clawhub
      - uvx
---

# install-safe

安全扫描安装 Skill，用于在安装第三方 Skill 前进行安全检查。

## 当前安装流程

1. **Preview** - `clawhub inspect <slug>` 查看信息
2. **Vet** - 临时安装到 temp-scan，用 **skill-vetter** 人工审查代码
3. **Scan** - `snyk` 自动扫描
4. **Confirm** - 展示报告给人确认
5. **Install** - 移动到 skills/

## 使用方式

```powershell
# 从任意目录运行
powershell -ExecutionPolicy Bypass -File "skills/install-safe/scripts/install-safe.ps1" <skill-slug>

# 示例
powershell -ExecutionPolicy Bypass -File "skills/install-safe/scripts/install-safe.ps1" claude-code
```

## 工作流程

1. **预览** - `clawhub inspect` 查看技能信息
2. **临时安装** - 安装到 temp-scan 目录
3. **安全扫描** - `uvx snyk-agent-scan@latest` 扫描安全问题
4. **确认安装** - 扫描通过后确认才正式安装

## 依赖

- `clawhub` - OpenClaw 技能市场 CLI
- `uvx` - Python 工具运行器
- `snyk-agent-scan` - 安全扫描工具
