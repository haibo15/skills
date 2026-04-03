# Claude Code Forked Agent 模式

> 版本：v2.1.88
> 源文件：`src/utils/forkedAgent.ts`

---

## 概述

Forked Agent 是 Claude Code 的**核心架构模式**，用于在后台运行独立的 agent 任务，同时共享父进程的 prompt cache，实现高效的资源利用。

---

## 核心概念

### 1. 为什么需要 Forked Agent？

```
主会话 ←→ 用户交互（不能阻塞）
           ↓
     Forked Agent ←→ 后台任务（记忆整合、建议生成等）
```

**场景：**
- 记忆提取（extractMemories）
- 记忆整合（autoDream）
- 建议生成（prompt suggestion）
- 代码审查（review）
- 压缩（compact）

### 2. 核心问题：如何共享 Prompt Cache？

```
Anthropic API 的 Cache Key = 
  system prompt + tools + model + messages(prefix) + thinking config
```

**问题：** Fork 和 Parent 的 messages 不同 → Cache Key 不同 → 无法共享

**解决：** `CacheSafeParams` - 保证 Fork 和 Parent 的 cache-safe 参数完全一致

---

## 核心 API

### CacheSafeParams

```typescript
export type CacheSafeParams = {
  systemPrompt: SystemPrompt        // 系统提示词（必须一致）
  userContext: { [k: string]: string }  // 用户上下文（必须一致）
  systemContext: { [k: string]: string } // 系统上下文（必须一致）
  toolUseContext: ToolUseContext    // 工具上下文（包含 tools、model）
  forkContextMessages: Message[]    // 父上下文消息（共享）
}
```

### createSubagentContext

```typescript
export function createSubagentContext(
  parentContext: ToolUseContext,
  overrides?: SubagentContextOverrides
): ToolUseContext
```

**隔离策略：**

| 字段 | 默认行为 | 说明 |
|------|----------|------|
| readFileState | 克隆 | 隔离文件缓存 |
| abortController | 创建子控制器 | 可选择共享 |
| getAppState | 包装 | 设置 shouldAvoidPermissionPrompts |
| setAppState | 空操作 | 可选择共享 |
| messages | 新数组 | 从 forkContextMessages 开始 |

**可选共享（通过 overrides）：**
```typescript
shareSetAppState: true     // 交互式子 agent
shareAbortController: true // 与父进程同生共死
```

### runForkedAgent

```typescript
export async function runForkedAgent({
  promptMessages,       // 初始消息
  cacheSafeParams,      // Cache 安全参数
  canUseTool,          // 工具权限函数
  querySource,         // 来源标识
  forkLabel,           // 日志标签
  maxOutputTokens,     // 输出 token 上限
  maxTurns,            // 最大轮次
  onMessage,           // 消息回调（用于流式 UI）
  skipTranscript,      // 跳过记录
  skipCacheWrite,      // 跳过缓存写入
}: ForkedAgentParams): Promise<ForkedAgentResult>
```

---

## 使用模式

### 模式 1：后台静默执行

```typescript
// 用于：extractMemories、autoDream
const result = await runForkedAgent({
  promptMessages: [createUserMessage({ content: userPrompt })],
  cacheSafeParams: createCacheSafeParams(context),
  canUseTool: createAutoMemCanUseTool(memoryDir),
  querySource: 'extract_memories',
  forkLabel: 'extract_memories',
  skipTranscript: true,  // 不记录到 transcript
  maxTurns: 5,          // 限制轮次
})
```

### 模式 2：流式 UI 展示

```typescript
// 用于：DreamTask 进度展示
await runForkedAgent({
  // ...
  onMessage: makeDreamProgressWatcher(taskId, setAppState),
})
```

### 模式 3：交互式子 Agent

```typescript
// 用于：AgentTool 异步 Agent
const ctx = createSubagentContext(parentContext, {
  options: customOptions,
  agentId: newAgentId,
  messages: initialMessages,
  shareSetAppState: true,      // 共享状态更新
  shareAbortController: true, // 共享中止信号
})
```

---

## 关键设计决策

### 1. 为什么 clone fileStateCache？

```typescript
// 原因：Cache Key 包含 tool_use_ids
// Fork 的 tool_use_ids 必须与 Parent 一致
// 否则 wire prefix 不同 → Cache Miss

readFileState: cloneFileStateCache(parentContext.readFileState)
```

### 2. 为什么 clone contentReplacementState？

```typescript
// 原因：Parent 的 tool_use_ids 存在于 Fork 的 messages 中
// 如果 Fork 做不同的 replacement 决策 → wire prefix 不同

contentReplacementState: parentContext.contentReplacementState
  ? cloneContentReplacementState(parentContext.contentReplacementState)
  : undefined
```

### 3. 为什么 default setAppState = no-op？

```typescript
// 原因：防止 Fork 意外修改 Parent 状态
// 如果需要共享，使用 overrides.shareSetAppState

setAppState: overrides?.shareSetAppState
  ? parentContext.setAppState
  : () => {}  // 空操作
```

### 4. maxOutputTokens 的坑

```typescript
// 注意：设置 maxOutputTokens 会改变 budget_tokens
// 如果与 cacheSafeParams 不一致 → Cache Miss
// 只有在不关心 cache 共享时才设置

maxOutputTokens: undefined  // 使用 Parent 的配置
// 或
maxOutputTokens: customValue  // 放弃 cache 共享
```

---

## 与其他系统的交互

| 系统 | 交互 |
|------|------|
| QueryEngine | 底层查询引擎 |
| ToolSystem | 工具权限通过 canUseTool 控制 |
| TaskSystem | 注册后台任务状态 |
| Transcript | 可选记录到 sidechain |
| Analytics | 记录 tengu_fork_agent_query 事件 |

---

## Feature Flags

| Flag | 说明 |
|------|------|
| `CONTEXT_COLLAPSE` | 上下文折叠模式 |
| `REACTIVE_COMPACT` | 响应式压缩 |
| `PROMPT_CACHE_BREAK_DETECTION` | Cache 断裂检测 |

---

## 对 OpenClaw 的借鉴

### 1. 核心架构模式
```
主会话 → 后台任务（extractMemories、autoDream）
     ↓
   Forked Agent → 共享 Cache → 高效执行
```

### 2. 隔离策略
- 状态克隆而非共享
- 按需选择性地共享
- 避免意外干扰

### 3. Cache 共享机制
- 保证 cache-safe 参数一致
- 显著降低 API 成本

### 4. 生命周期管理
- AbortController 传播
- 资源清理（finally）
- 完成回调

---

## 关键文件

| 文件 | 说明 |
|------|------|
| `src/utils/forkedAgent.ts` | 核心实现 |
| `src/query.ts` | 查询引擎 |
| `src/utils/abortController.ts` | Abort 控制 |
| `src/utils/fileStateCache.ts` | 文件状态缓存 |
| `src/utils/permissions/denialTracking.ts` | 拒绝追踪 |

---

*最后更新：2026-04-03*
