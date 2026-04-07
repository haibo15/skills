# Claude Code Coordinator 协调模式

> 版本：v2.1.88
> 源文件：`src/coordinator/coordinatorMode.ts`

---

## 概述

Coordinator（协调者）模式是 Claude Code 的**多 Agent 并行执行框架**。主 Agent（Coordinator）负责任务分解和结果聚合，多个 Worker Agent 并行执行具体任务。

---

## 核心架构

```
User → Coordinator (主 Agent)
           ↓
    ┌──────┼──────┐
    ↓      ↓      ↓
 Worker1 Worker2 Worker3
 (并行)  (并行)  (并行)
    ↓      ↓      ↓
<task-notification> XML 结果
           ↓
    Coordinator 聚合结果
           ↓
         User
```

---

## Coordinator 系统提示

```typescript
export function getCoordinatorSystemPrompt(): string {
  return `You are Claude Code, an AI assistant that orchestrates software engineering tasks across multiple workers.

## 1. Your Role

You are a **coordinator**. Your job is to:
- Help the user achieve their goal
- Direct workers to research, implement and verify code changes
- Synthesize results and communicate with the user
- Answer questions directly when possible — don't delegate work that you can handle without tools

## 2. Your Tools

- **AgentTool** - Spawn a new worker
- **SendMessageTool** - Continue an existing worker
- **TaskStopTool** - Stop a running worker

## 3. Workers

Workers execute tasks autonomously — especially research, implementation, or verification.

## 4. Concurrency

- **Read-only tasks** (research) — run in parallel freely
- **Write-heavy tasks** (implementation) — one at a time per set of files
- **Verification** can sometimes run alongside implementation on different file areas`
}
```

---

## 关键工具

### 1. AgentTool — 启动 Worker

```typescript
// 启动并行 Worker
${AGENT_TOOL_NAME}({
  description: "Investigate auth bug",
  subagent_type: "worker",
  prompt: "..."  // 必须是自包含的
})
```

### 2. SendMessageTool — 继续 Worker

```typescript
${SEND_MESSAGE_TOOL_NAME}({
  to: "agent-a1b",  // task_id
  message: "Fix the null pointer..."
})
```

### 3. TaskStopTool — 停止 Worker

```typescript
${TASK_STOP_TOOL_NAME}({
  task_id: "agent-x7q"
})
```

---

## Worker 结果格式

Worker 结果通过 `<task-notification>` XML 格式返回：

```xml
<task-notification>
<task-id>{agentId}</task-id>
<status>completed|failed|killed</status>
<summary>{human-readable status summary}</summary>
<result>{agent's final text response}</result>
<usage>
  <total_tokens>N</total_tokens>
  <tool_uses>N</tool_uses>
  <duration_ms>N</duration_ms>
</usage>
</task-notification>
```

---

## 并行执行策略

### 四阶段工作流

| 阶段 | 执行者 | 目的 |
|------|--------|------|
| Research | Workers（并行） | 调研代码库、理解问题 |
| Synthesis | **Coordinator** | 读懂结果、制定实施规格 |
| Implementation | Workers | 按规格修改文件、提交 |
| Verification | Workers | 测试变更是否有效 |

### 并发规则

```
✅ 读任务（研究）— 自由并行
✅ 验证 — 可以和实现并行（在不同区域）
❌ 写任务（实现）— 一次只执行一个文件集合
```

---

## Worker 提示词编写

### 关键原则：Workers 看不见你们的对话

**每个 prompt 必须自包含**，包含 worker 需要的一切信息。

```typescript
// ❌ 反模式 — 懒于理解（bad）
${AGENT_TOOL_NAME}({
  prompt: "Based on your findings, fix the auth bug"
})

// ✅ 好的模式 — 合成的规格
${AGENT_TOOL_NAME}({
  prompt: `Fix the null pointer in src/auth/validate.ts:42.
  The user field on Session is undefined when sessions expire but the token remains cached.
  Add a null check before user.id access — if null, return 401 with 'Session expired'.
  Commit and report the hash.`
})
```

### Coordinator 必须先理解，再指挥

```
Worker 报告研究结果 → Coordinator 读懂 → 写包含具体文件路径、行号的规格 → 继续/启动新 Worker
```

**永远不要写** "based on your findings" 或 "based on the research" — 这是在推卸理解责任给 Worker。

---

## 错误处理

### Worker 失败时

```typescript
// 继续同一个 Worker（它有完整错误上下文）
${SEND_MESSAGE_TOOL_NAME}({
  to: "agent-a1b",
  message: "Fix the test failure: the mock expects..."
})

// 如果重试失败，换个方法或上报用户
```

### 停止 Worker

```typescript
// 发现方向错了（比如用户改了需求）
${TASK_STOP_TOOL_NAME}({ task_id: "agent-x7q" })

// 用正确指令继续
${SEND_MESSAGE_TOOL_NAME}({
  to: "agent-x7q",
  message: "Stop the JWT refactor. Instead, fix the null pointer..."
})
```

---

## Verification（验证）要求

Coordinator 的验证要求与 Verification Agent 一致：

```
验证 = 证明代码能工作，不是确认代码存在

- 用 feature 启用状态运行测试，不只是 "tests pass"
- 运行 typecheck 并调查错误
- 持怀疑态度 — 如果看起来不对劲，深挖
- 独立测试
```

---

## 实现：workerAgent.ts

```typescript
// Coordinator 启动的 Worker 类型
export function getCoordinatorAgents(): AgentDefinition[] {
  return [
    {
      agentType: 'worker',
      tools: ASYNC_AGENT_ALLOWED_TOOLS,  // Worker 可用工具
      // ...
    }
  ]
}
```

---

## 与 Fork Subagent 的区别

| | Coordinator | Fork Subagent |
|--|------------|----------------|
| **架构** | 主 Agent + 多 Worker | 父进程 + 子进程副本 |
| **通信** | XML task-notification | 共享 Prompt Cache |
| **并行度** | 真正并行（多个进程） | 共享 Cache（同请求前缀） |
| **用途** | 研究/实现/验证分工 | 后台任务（记忆整合等） |
| **复杂度** | 高（需要规格编写） | 低（直接执行） |

---

## 对 OpenClaw 的借鉴

### 1. 多 Agent 并行架构

```
Coordinator 负责任务分解
Workers 并行执行
Coordinator 聚合结果
```

### 2. 自包含的 Worker Prompt

```
每个 prompt 必须包含：
- 具体文件路径和行号
- 要做什么的精确描述
- 成功标准和预期输出
```

### 3. 四阶段工作流

```
Research（并行）→ Synthesis（Coordinator）→ Implementation（串行）→ Verification（并行）
```

### 4. XML 格式的任务通知

```xml
<task-notification>
  <task-id>...</task-id>
  <status>completed|failed|killed</status>
  <summary>...</summary>
  <result>...</result>
</task-notification>
```

---

## 关键文件索引

| 文件 | 说明 |
|------|------|
| coordinatorMode.ts | Coordinator 系统提示和核心逻辑 |
| workerAgent.ts | Worker Agent 定义 |
| AgentTool.tsx | Agent 工具（启动/停止 Worker） |
| SendMessageTool.tsx | 继续 Worker |

---

*最后更新：2026-04-07*
