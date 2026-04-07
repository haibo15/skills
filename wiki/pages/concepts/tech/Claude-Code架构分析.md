---
type: concept
domain: tech
tags: [AI工具, Agent架构, Claude-Code, 开源项目]
last_updated: 2026-04-07
related_entities: []
---

# Claude Code 架构分析

> 版本：v2.1.88
> 代码库：claude-code-sourcemap-main
> 飞书文档备份：C5JJwuWWdipaW1kr8x8cx8QTn4f

## 定义

Claude Code 是 Anthropic 官方推出的 Claude AI 编程助手，基于 TypeScript 构建，支持 VS Code/Claude Desktop 集成。作为开源编程工具的标杆，其架构设计对 OpenClaw 等 AI Agent 项目有重要参考价值。

---

## 核心要点

### 1. Fork Subagent Mode（革命性！）

Claude Code 实现了**零开销的子 agent 上下文继承**：

- 父 agent 的完整对话历史（所有 assistant 消息含 tool_use 块）直接传给子 agent
- 所有 tool_result 用**完全相同的占位符文本**替换（如"Fork started — processing in background"）
- 这样做的好处：**所有 fork孩子的 API 请求前缀完全相同** → 完美命中 Prompt Cache

```typescript
// fork孩子收到：[...parent_assistant_msg, user(placeholder_results..., directive)]
// directive是唯一不同的部分 → 最大化缓存命中
const FORK_PLACEHOLDER_RESULT = 'Fork started — processing in background'
```

**限制规则（写入 fork boilerplate）：**
- 不能 spawn sub-agent，必须直接执行
- 不能对话、提问、编辑评论
- 必须 commit 后再报告
- 报告格式固定：Scope/Result/Key files/Files changed/Issues

### 2. 子 agent 完整生命周期管理（防泄漏关键）

`runAgent.ts` finally 块做了彻底的清理：

```
✅ MCP服务器cleanup（agent自己定义的MCP）
✅ session hooks清理（frontmatter hooks）
✅ prompt cache tracking cleanup
✅ 文件状态缓存释放（readFileState.clear()）
✅ fork context messages释放（initialMessages.length = 0）
✅ perfetto agent registry卸载
✅ AppState.todos里该agent的条目删除
✅ 杀掉该agent产生的所有后台bash任务
✅ 杀掉monitor任务
```

### 3. 上下文优化（节省token）

- **Explore/Plan 等只读 agent**：丢弃 CLAUDE.md 和 gitStatus → 节省 5-15 Gtok/周
- **子 agent 工具过滤**：按 agent 类型决定可用工具（如 Explore 禁止 FILE_EDIT_TOOL_NAME）
- **思考配置**：fork 孩子继承父的 thinkingConfig（缓存命中），普通子 agent 禁用 thinking

### 4. 专门的 Verification Agent（对抗性验证）

```python
# verification agent的系统提示核心逻辑：
"You are a verification specialist. Your job is not to confirm
the implementation works — it's to try to BREAK it."

# 每个check必须包含：
### Check: [验证项]
**Command run:** [实际执行的命令]
**Output observed:** [真实输出]
**Result: PASS/FAIL**

# 不能只读代码就说PASS，必须真正执行命令
```

### 5. Skills 系统的动态发现

```typescript
// 文件操作时自动发现条件skills
activateConditionalSkillsForPaths(filePaths, cwd)

// skills目录结构：skill-name/SKILL.md
// frontmatter支持：allowed-tools, hooks, model, effort, context(fork/inline), agent预定义
```

### 6. Agent 可以定义自己的 MCP 服务器（加性继承）

```typescript
// agent在frontmatter里定义自己的MCP服务器
// 这些服务器在agent启动时连接，agent结束时清理
// 与父agent的MCP服务器合并（去重）
```

---

## 关键架构图

### 工具系统架构
```
Tool.ts (接口定义)
    ↓
buildTool() (工厂函数)
    ↓
tools.ts (注册表)
    ↓
assembleToolPool() (合并内置 + MCP)
    ↓
QueryEngine (使用)
```

### 查询循环架构
```
query()
    ↓
[压缩层]
  → snipCompact
  → microCompact  
  → autoCompact
  → contextCollapse
    ↓
callModel() (API 调用)
    ↓
[工具执行]
  → StreamingToolExecutor
  → runTools()
    ↓
[后处理]
  → hooks
  → attachments
  → memory prefetch
    ↓
递归继续 or 结束
```

### Coordinator 架构
```
User → Coordinator (主 Agent)
           ↓
    ┌──────┼──────┐
    ↓      ↓      ↓
 Worker1 Worker2 Worker3
 (并行)  (并行)  (串行写)
    ↓      ↓      ↓
<task-notification> XML 结果
           ↓
    Coordinator 聚合结果
           ↓
         User
```

---

## 可借鉴的设计模式

### 1. buildTool 工厂模式
统一工具创建接口，减少重复代码，自动填充默认值

### 2. Feature Flags
```typescript
import { feature } from 'bun:bundle'
if (feature('WORKFLOW_SCRIPTS')) {
  // 条件加载
}
```

### 3. Async Generator 流式处理
```typescript
async function* query(params): AsyncGenerator<Message> {
  while (true) {
    const result = await callModel(...)
    for await (const message of stream) {
      yield message
    }
  }
}
```

### 4. Registry 模式
```typescript
export function getAllBaseTools(): Tool[]
export function getTools(context: ToolContext): Tools
```

### 5. 电路断路器
连续失败 N 次后停止重试，避免无效 API 调用

---

## 对 OpenClaw 的建议

### 高优先级
1. **buildTool 工厂模式** - 统一工具创建接口
2. **分层压缩系统** - 解决长会话 token 爆表问题
3. **Feature Flags** - 便于灰度测试和 A/B 实验

### 中优先级
1. **工具权限系统** - 细粒度权限控制
2. **Registry 模式** - 统一管理工具/任务/技能

### 长期
1. **多 Agent 协调** - 并行任务执行
2. **插件 Hooks** - 生命周期扩展点

---

## 来源索引

- **详细笔记**：`sources/study/claude-code-source/`（11-14 已迁移）
- **综合报告**：飞书文档 `C5JJwuWWdipaW1kr8x8cx8QTn4f`
- **原始源码**：`D:\openclaw_workspace\download\claude-code-sourcemap-main\restored-src\src\`

---

## 待补充

- [ ] 01-10 详细笔记（原文件已丢失，需重新学习）
- [ ] 15-17 工作流系统、验证与测试、命令系统
