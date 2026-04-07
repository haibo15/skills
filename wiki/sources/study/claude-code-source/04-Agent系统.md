# Claude Code Agent 系统

> 版本：v2.1.88
> 源文件：`src/tools/AgentTool/`

---

## 概述

Agent 系统是 Claude Code 的**子任务执行框架**，允许在主会话中启动子 Agent 来并行处理复杂任务。与工具系统不同，Agent 是更高层的抽象，每个 Agent 有自己的系统提示、工具集和生命周期。

---

## 核心组件

### 1. AgentTool.tsx

**文件：** `src/tools/AgentTool/AgentTool.tsx`（233KB）

核心工具，通过它启动和管理 Agent。

### 2. runAgent.ts

**文件：** `src/tools/AgentTool/runAgent.ts`

Agent 的执行引擎，管理完整的 Agent 生命周期。

### 3. forkSubagent.ts

**文件：** `src/tools/AgentTool/forkSubagent.ts`

**Fork Subagent 模式** — 革命性的子 Agent 实现。

---

## 内置 Agent

**文件：** `src/tools/AgentTool/builtInAgents.ts`

```typescript
export function getBuiltInAgents(): AgentDefinition[] {
  const agents = [
    GENERAL_PURPOSE_AGENT,
    STATUSLINE_SETUP_AGENT,
  ]

  if (areExplorePlanAgentsEnabled()) {
    agents.push(EXPLORE_AGENT, PLAN_AGENT)
  }

  if (feature('VERIFICATION_AGENT')) {
    agents.push(VERIFICATION_AGENT)
  }

  return agents
}
```

### 5 种内置 Agent

| Agent | 类型 | 说明 | 特点 |
|-------|------|------|------|
| **GENERAL_PURPOSE_AGENT** | 通用 | 标准 Agent | 全功能 |
| **EXPLORE_AGENT** | 探索 | 快速代码库探索 | **只读**，禁用文件修改 |
| **PLAN_AGENT** | 规划 | 任务规划 | **只读**，不执行 |
| **VERIFICATION_AGENT** | 验证 | **对抗性验证** | 尝试打破实现 |
| **CLAUDE_CODE_GUIDE_AGENT** | 指南 | 交互式使用指南 | 非 SDK 入口专用 |

---

## Agent 定义格式

**文件：** `src/tools/AgentTool/loadAgentsDir.ts`

```typescript
export type AgentDefinition = {
  agentType: string
  whenToUse: string
  tools: string[]  // 允许的工具名称，或 ['*'] 表示全部
  useExactTools?: boolean  // true = 完全匹配的工具体系
  maxTurns?: number
  model?: ModelAlias | 'inherit'
  permissionMode?: PermissionMode
  source: 'built-in' | 'plugin' | 'user'
  baseDir: string
  mcpServers?: McpServerConfig[]  // Agent 自己的 MCP 服务器
  getSystemPrompt?(): string
  getAllowedCommands?(): Command[]
}
```

---

## Fork Subagent 模式（革命性！）

**文件：** `src/tools/AgentTool/forkSubagent.ts`

### 核心问题：如何共享 Prompt Cache？

```
Anthropic API 的 Cache Key =
  system prompt + tools + model + messages(prefix) + thinking config
```

**问题：** Fork 和 Parent 的 messages 不同 → Cache Key 不同 → 无法共享

**解决：** 所有 fork 孩子的 API 请求前缀完全相同 → 完美命中 Prompt Cache

### Fork 消息构建

```typescript
const FORK_PLACEHOLDER_RESULT = 'Fork started — processing in background'

export function buildForkedMessages(
  directive: string,
  assistantMessage: AssistantMessage,
): MessageType[] {
  // 1. 保留父进程的完整 assistant message（包含所有 tool_use blocks）
  const fullAssistantMessage = { ...assistantMessage }

  // 2. 为每个 tool_use 构建相同占位符的 tool_result
  const toolResultBlocks = toolUseBlocks.map(block => ({
    type: 'tool_result',
    tool_use_id: block.id,
    content: [{ type: 'text', text: FORK_PLACEHOLDER_RESULT }],  // 完全相同！
  }))

  // 3. 附加每个 fork 唯一的 directive
  const userMessage = createUserMessage({
    content: [...toolResultBlocks, { type: 'text', text: buildChildMessage(directive) }]
  })

  return [fullAssistantMessage, userMessage]
}
```

### Fork 规则（严格限制）

```
1. 不能 spawn sub-agent，必须直接执行
2. 不能对话、提问、编辑评论
3. 必须 commit 后再报告
4. 报告格式固定：Scope/Result/Key files/Files changed/Issues
```

---

## Verification Agent（对抗性验证）

**文件：** `src/tools/AgentTool/built-in/verificationAgent.ts`

### 核心原则

```
"You are a verification specialist. Your job is not to confirm
the implementation works — it's to try to BREAK it."
```

### 关键规则

1. **不修改项目** — 只读验证，禁止创建/修改/删除文件
2. **必须执行命令** — "reading is not verification. Run it."
3. **测试对抗性场景** — 并发、边界值、幂等性、孤儿操作
4. **PASS 前必须包含对抗性测试** — 不能只有 happy path

### 验证检查清单

```typescript
// 通用基线
1. 读取 CLAUDE.md / README
2. 运行构建（失败 = 自动 FAIL）
3. 运行测试套件（失败 = 自动 FAIL）
4. 运行 linter/type-checker

// 按类型策略
- 前端变化：启动 dev server → browser automation → 检查按钮功能
- 后端变化：启动 server → curl endpoints → 验证响应格式
- CLI 变化：运行命令 → 验证输出和退出码
- Bug 修复：重现 bug → 验证修复 → 检查回归
```

---

## Agent MCP 服务器

Agent 可以定义自己的 MCP 服务器，**累加继承**父进程的 MCP 客户端：

```typescript
async function initializeAgentMcpServers(
  agentDefinition: AgentDefinition,
  parentClients: MCPServerConnection[],
): Promise<{
  clients: MCPServerConnection[]  // 父 + Agent 自有的
  tools: Tools                     // Agent 自有的工具
  cleanup: () => Promise<void>     // 清理函数
}> {
  // 连接 Agent 定义的 MCP 服务器
  const agentClients = await connectToServer(...)

  return {
    clients: [...parentClients, ...agentClients],
    tools: agentTools,
    cleanup: async () => {
      // 只清理 Agent 自有的，父进程共享的不动
      for (const client of newlyCreatedClients) {
        await client.cleanup()
      }
    }
  }
}
```

---

## runAgent 生命周期

```typescript
export async function* runAgent({
  agentDefinition,
  promptMessages,
  isAsync,  // 同步 vs 异步
}): AsyncGenerator<Message> {
  // 1. 初始化 Agent MCP 服务器
  const { clients, tools, cleanup } = await initializeAgentMcpServers(...)

  try {
    // 2. 构建子上下文
    const subagentContext = createSubagentContext(parentContext, {
      options,
      agentId: newAgentId,
      messages: promptMessages,
    })

    // 3. 注册 frontmatter hooks
    await registerFrontmatterHooks(agentDefinition, subagentContext)

    // 4. 执行查询
    for await (const event of query(subagentContext)) {
      yield event
    }
  } finally {
    // 5. 彻底清理
    await cleanupAgentTracking(agentId)
    await cleanup()
    clearSessionHooks()
  }
}
```

---

## 资源清理（关键！）

`runAgent.ts` 的 finally 块做了彻底清理：

```
✅ MCP 服务器 cleanup（agent 自己定义的 MCP）
✅ session hooks 清理（frontmatter hooks）
✅ prompt cache tracking cleanup
✅ 文件状态缓存释放（readFileState.clear()）
✅ fork context messages 释放（initialMessages.length = 0）
✅ perfetto agent registry 卸载
✅ AppState.todos 里该 agent 的条目删除
✅ 杀掉该 agent 产生的所有后台 bash 任务
✅ 杀掉 monitor 任务
```

---

## 对 OpenClaw 的借鉴

### 1. Fork Subagent 模式 ⭐⭐⭐

```
核心：所有 fork孩子的 API 请求前缀完全相同 → 完美命中 Prompt Cache

实现：
- 保留父进程完整 assistant message
- 所有 tool_result 用相同占位符替换
- 只有最后的 directive 是每个 fork 唯一的
```

### 2. 隔离策略

```typescript
createSubagentContext(parentContext, {
  // 文件缓存：克隆（隔离）
  readFileState: cloneFileStateCache(parentContext.readFileState),

  // setAppState：默认 no-op（防误改父状态）
  setAppState: () => {},

  // 可选共享：通过 overrides
  shareSetAppState: true,     // 交互式子 agent
  shareAbortController: true,  // 与父同生共死
})
```

### 3. Verification Agent 模式

```
核心理念：不是确认实现能工作，而是尝试打破它

规则：
- 必须执行命令，不能只读代码
- 必须测试对抗性场景
- PASS 前必须包含对抗性测试结果
```

### 4. 累加继承的 MCP 服务器

```
Agent 可以定义自己的 MCP 服务器
与父进程 MCP 客户端合并（去重）
只清理 Agent 自有的，父共享的不动
```

---

## 关键文件索引

| 文件 | 大小 | 说明 |
|------|------|------|
| AgentTool.tsx | 233KB | Agent 工具核心 |
| runAgent.ts | ~900 行 | Agent 生命周期管理 |
| forkSubagent.ts | ~300 行 | Fork Subagent 核心 |
| builtInAgents.ts | — | 内置 Agent 定义 |
| verificationAgent.ts | ~200 行 | 对抗性验证 Agent |

---

*最后更新：2026-04-07*
