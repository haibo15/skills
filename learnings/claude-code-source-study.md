# Claude Code v2.1.88 源代码学习报告

> 学习时间：2026-04-03
> 代码库：claude-code-sourcemap-main (基于 npm @anthropic-ai/claude-code 的 source map 还原)
> 版本：2.1.88，共 4756 个文件，1884 个 TypeScript 源文件

---

## 📌 核心发现摘要

### 对 OpenClaw 最有价值的借鉴

1. **buildTool 工厂模式** - 统一工具创建，自动填充默认值
2. **分层压缩系统** - snip → microcompact → autocompact → collapse
3. **Feature Flags** - 完善的 A/B 测试和灰度发布
4. **多 Agent 协调模式** - Coordinator + Worker 并行工作
5. **插件系统** - hooks/commands/agents/skills/output-styles 五种组件
6. **完善的事件 Hooks 系统** - 生命周期钩子可扩展

---

## 一、工具系统 (Tool System)

### 1.1 Tool.ts - 核心接口定义

文件：`restored-src/src/Tool.ts`

**超完整的工具接口设计：**

```typescript
interface Tool {
  // 核心方法
  call(args: unknown, context: ToolContext): Promise<ToolResult>
  description(args: unknown): Promise<string | ToolDescription | null>
  
  // Schema 定义
  inputSchema: JSONSchema | ((args: unknown) => JSONSchema)
  outputSchema?: JSONSchema
  
  // 工具特性
  isConcurrencySafe?: (args: unknown) => boolean
  isReadOnly?: (args: unknown) => boolean
  isDestructive?: (args: unknown) => boolean
  
  // 权限与验证
  checkPermissions?(args: unknown, context: ToolContext): Promise<PermissionResult>
  validateInput?(args: unknown): ValidationResult
  
  // UI 渲染
  renderToolResultMessage?(result: ToolResult, context: ToolContext): RenderedMessage
  renderToolUseMessage?(args: unknown, context: ToolContext): RenderedMessage
  
  // 进度追踪
  getProgress?(args: unknown, context: ToolContext): Promise<ToolProgress | null>
  
  // 可选配置
  alwaysAllow?: boolean
  allowedModes?: ToolMode[]
}
```

**关键特性：**
- `isConcurrencySafe` - 工具是否可以并发执行
- `isReadOnly` / `isDestructive` - 读写特性标记
- `checkPermissions` - 权限检查
- `renderToolResultMessage` / `renderToolUseMessage` - 渲染到 UI

### 1.2 buildTool 工厂函数

```typescript
const TOOL_DEFAULTS = {
  isEnabled: () => true,
  isConcurrencySafe: (_input) => false,
  isReadOnly: (_input) => false,
  checkPermissions: async () => ({ allowed: true }),
  // ...
}

export function buildTool<T extends Tool>(config: T, defaults = TOOL_DEFAULTS): T {
  return {
    ...defaults,
    ...config,
    description: config.description ?? (() => null),
  }
}
```

**借鉴意义：** 统一工具创建，减少每个工具的重复代码

### 1.3 tools.ts - 工具注册表

```typescript
// 获取所有内置工具
export function getAllBaseTools(): Tool[]

// 按权限上下文过滤工具
export function getTools(context: ToolContext): Tools

// 合并内置工具 + MCP 工具
export function assembleToolPool(baseTools: Tools, mcpTools: Tools): Tools
```

**Feature Flags 条件加载：**
```typescript
const WorkflowTool = feature('WORKFLOW_SCRIPTS')
  ? require('./WorkflowTool/WorkflowTool.js').WorkflowTool
  : null
```

### 1.4 内置工具列表（30+个）

| 工具 | 功能 |
|------|------|
| AgentTool | Agent 调用 |
| BashTool | Shell 命令 |
| FileEditTool | 文件编辑 |
| FileReadTool | 文件读取 |
| FileWriteTool | 文件写入 |
| GlobTool | 文件搜索 |
| GrepTool | 内容搜索 |
| WebFetchTool | Web 获取 |
| WebSearchTool | Web 搜索 |
| TodoWriteTool | 待办管理 |
| SkillTool | 技能调用 |
| TaskCreateTool | 任务创建 |
| TaskGetTool | 任务获取 |
| TaskListTool | 任务列表 |
| ... | ... |

---

## 二、任务系统 (Task System)

### 2.1 tasks.ts - 任务注册模式

镜像 tools.ts 的设计：

```typescript
export function getAllTasks(): Task[]
export function getTaskByType(type: TaskType): Task | undefined
```

### 2.2 任务类型

| 任务类型 | 说明 |
|----------|------|
| LocalShellTask | 本地 Shell |
| LocalAgentTask | 本地 Agent |
| RemoteAgentTask | 远程 Agent |
| DreamTask | 梦境任务 |
| LocalWorkflowTask | 本地工作流 |
| MonitorMcpTask | MCP 监控 |

---

## 三、查询引擎 (Query Engine)

### 3.1 QueryEngine.ts - 核心管理类

```typescript
class QueryEngine {
  submitMessage(
    messages: Message[],
    options: QueryOptions
  ): AsyncGenerator<StreamEvent | Message>
}
```

**关键特性：**
- async generator 模式，流式 yield 消息
- 集成 tools、MCP clients、agents
- 权限追踪（permissionDenials）
- 文件缓存、会话管理
- 支持 snip/compact 历史压缩

### 3.2 query.ts - 核心查询循环（3000+行）

文件：`restored-src/src/query.ts`

**核心流程：**
```
while (true) {
  1. 压缩历史（snip → microcompact → autocompact → collapse）
  2. 调用模型 API（callModel）
  3. 流式处理响应
  4. 工具执行（StreamingToolExecutor）
  5. 后处理（hooks, 附件, 记忆预取）
  6. 递归继续或结束
}
```

**关键机制：**

#### 3.2.1 多层上下文压缩

| 层级 | 触发时机 | 说明 |
|------|----------|------|
| snip | 手动/自动 | 裁剪不重要的消息 |
| microcompact | 每次请求 | 细粒度压缩（API 层面） |
| autocompact | 上下文 >93% | 自动压缩（调用模型生成摘要） |
| reactive compact | API 错误时 | 响应式压缩（prompt_too_long） |
| context collapse | Feature Flag | 折叠历史上下文 |

#### 3.2.2 错误恢复机制

```typescript
// max_output_tokens 恢复
if (isWithheldMaxOutputTokens(lastMessage)) {
  if (maxOutputTokensRecoveryCount < MAX_OUTPUT_TOKENS_RECOVERY_LIMIT) {
    // 扩大 token 限制重试
    maxOutputTokensOverride: ESCALATED_MAX_TOKENS
  }
}

// prompt_too_long 恢复
if (isWithheld413) {
  // 1. 尝试 collapse drain
  // 2. 尝试 reactive compact
  // 3. 都失败则 surface 错误
}
```

#### 3.2.3 模型 Fallback

```typescript
if (innerError instanceof FallbackTriggeredError && fallbackModel) {
  currentModel = fallbackModel
  attemptWithFallback = true
  continue
}
```

---

## 四、Agent 系统

### 4.1 AgentTool.tsx - Agent 工具（233KB）

```typescript
// Agent 调用
async *runAgent(params: {
  agentDefinition: AgentDefinition
  promptMessages: Message[]
  isAsync: boolean
  model?: ModelAlias
  maxTurns?: number
  // ...
}): AsyncGenerator<Message>
```

### 4.2 内置 Agent

文件：`restored-src/src/tools/AgentTool/builtInAgents.ts`

| Agent | 说明 |
|-------|------|
| GENERAL_PURPOSE_AGENT | 通用 Agent |
| EXPLORE_AGENT | 代码探索（只读） |
| PLAN_AGENT | 规划 Agent（只读） |
| VERIFICATION_AGENT | 验证 Agent |
| CLAUDE_CODE_GUIDE_AGENT | 使用指南 |

### 4.3 内置 Agent 实现

文件：`restored-src/src/tools/AgentTool/built-in/`

- `exploreAgent.ts` - 代码探索
- `planAgent.ts` - 任务规划
- `generalPurposeAgent.ts` - 通用用途
- `verificationAgent.ts` - 代码验证
- `claudeCodeGuideAgent.ts` - 交互式指南

---

## 五、Coordinator 多 Agent 协调模式

### 5.1 Coordinator 架构

文件：`restored-src/src/coordinator/coordinatorMode.ts`

**核心设计：**
- 主 Agent（Coordinator）调度多个 Worker
- Worker 通过 XML 格式 `<task-notification>` 返回结果
- 支持并行任务执行

### 5.2 Coordinator System Prompt 关键内容

```
You are a **coordinator**. Your job is to:
- Help the user achieve their goal
- Direct workers to research, implement and verify code changes
- Synthesize results and communicate with the user
```

**关键工具：**
- `AgentTool` - 启动 Worker
- `SendMessageTool` - 继续 Worker
- `TaskStopTool` - 停止 Worker

### 5.3 并行执行策略

```typescript
// 读任务：自由并行
// 写任务：一次只执行一个文件集合
// 验证：可以与实现并行
```

### 5.4 Worker 生命周期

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

## 六、插件系统 (Plugins)

### 6.1 架构概览

```
plugins/
├── builtinPlugins.ts     # 内置插件注册表
├── bundled/             # 捆绑的插件
services/plugins/
├── pluginOperations.ts  # 核心操作（install/uninstall/enable/disable）
├── PluginInstallationManager.ts
utils/plugins/
├── pluginLoader.ts      # 插件加载
├── loadPluginCommands.ts
├── loadPluginHooks.ts
├── loadPluginAgents.ts
├── dependencyResolver.ts
└── ...
```

### 6.2 插件类型

```typescript
interface PluginManifest {
  name: string
  description: string
  version: string
  skills?: BundledSkillDefinition[]
  hooks?: HooksSettings
  agents?: AgentDefinition[]
  mcpServers?: McpServerConfig[]
}
```

### 6.3 作用域 (Scope)

| 作用域 | 说明 | 配置位置 |
|--------|------|----------|
| user | 用户级 | ~/.claude/ |
| project | 项目级 | .claude/settings.json |
| local | 本地级 | .claude/settings.json (local) |
| managed | 托管 | 企业托管 |

### 6.4 核心操作

```typescript
async function installPlugin(plugin: string, scope: Scope): Promise<Result>
async function uninstallPlugin(plugin: string, scope: Scope): Promise<Result>
async function setPluginEnabled(plugin: string, enabled: boolean): Promise<Result>
async function updatePlugin(plugin: string, scope: Scope): Promise<Result>
```

---

## 七、Skills 技能系统

### 7.1 加载架构

文件：`restored-src/src/skills/loadSkillsDir.ts`（34KB）

```typescript
// 加载源优先级
getSkillDirCommands(cwd: string): Promise<Command[]>

// 支持的加载源
- managed: ${managed_path}/.claude/skills
- user: ~/.claude/skills
- project: <project>/.claude/skills
- plugin: 插件提供
- bundled: 内置捆绑
- mcp: MCP 服务器
- commands (legacy): <dir>/commands/
```

### 7.2 目录格式

```
skills/
└── skill-name/
    └── SKILL.md    # 必需，frontmatter + markdown 内容
```

### 7.3 SKILL.md 格式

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
      hooks: ...
paths:
  - "src/**/*.ts"  # 条件加载
---

# Skill Content

Here is the skill implementation...
```

### 7.4 动态技能发现

```typescript
// 文件变更时自动发现附近的 skills
async function discoverSkillDirsForPaths(filePaths: string[]): Promise<string[]>

// 条件技能激活
function activateConditionalSkillsForPaths(filePaths: string[], cwd: string): string[]
```

---

## 八、Hooks 钩子系统

### 8.1 事件类型

文件：`restored-src/src/utils/hooks/hookEvents.ts`

```typescript
type HookEvent = 
  | 'SessionStart'
  | 'Setup'
  | 'BeforeTool'
  | 'AfterTool'
  | 'BeforeMessage'
  | 'AfterMessage'
  | 'UserInput'
  | 'SubagentStart'
  | 'SubagentStop'
  | 'Stop'
  | 'PostSampling'
```

### 8.2 Hook 配置格式

```yaml
hooks:
  BeforeTool:
    - name: myHook
      hook: bash
      command: ./check.sh
      description: Check before tool execution
  AfterTool:
    - name: logAction
      hook: prompt
      prompt: "Tool {tool_name} executed"
```

### 8.3 Hook 类型

| 类型 | 说明 |
|------|------|
| prompt | 注入文本到 prompt |
| bash | 执行 shell 命令 |
| http | 发送 HTTP 请求 |
| exec | 执行 Agent |

### 8.4 生命周期

```typescript
// Hook 执行流程
emitHookStarted(hookId, hookName, hookEvent)
startHookProgressInterval(...) // 进度输出
emitHookResponse(...) // 结果返回
```

---

## 九、Compact 压缩系统

### 9.1 层级架构

文件：`restored-src/src/services/compact/`

| 文件 | 功能 |
|------|------|
| autoCompact.ts | 自动压缩决策 |
| compact.ts | 主压缩逻辑（60KB） |
| microCompact.ts | 微压缩（API 层面） |
| snipCompact.ts | 历史裁剪 |
| sessionMemoryCompact.ts | 会话记忆压缩 |

### 9.2 自动压缩阈值

```typescript
// 上下文窗口 - 保留输出空间 - buffer = 触发阈值
AUTOCOMPACT_BUFFER_TOKENS = 13_000
WARNING_THRESHOLD_BUFFER_TOKENS = 20_000

// 示例：200K 上下文窗口
// 有效窗口 = 200K - 20K (输出) = 180K
// 压缩触发 = 180K - 13K = 167K (~83%)
```

### 9.3 压缩电路断路器

```typescript
const MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES = 3

// 连续失败 3 次后停止重试，避免无效 API 调用
if (tracking.consecutiveFailures >= MAX_CONSECUTIVE_AUTOCOMPACT_FAILURES) {
  return { wasCompacted: false }
}
```

### 9.4 响应式压缩

```typescript
// API 返回 prompt_too_long 时的恢复策略
if (isWithheld413) {
  // 1. 尝试 collapse drain（清空已暂存的折叠）
  // 2. 尝试 reactive compact（完整摘要重试）
  // 3. 都失败则 surface 错误
}
```

---

## 十、MCP 服务器架构

### 10.1 支持的传输类型

```typescript
type Transport = 'stdio' | 'sse' | 'sse-ide' | 'http' | 'ws' | 'sdk'
```

### 10.2 OAuth 支持

```typescript
const McpOAuthConfigSchema = z.object({
  clientId: z.string().optional(),
  callbackPort: z.number().int().positive().optional(),
  authServerMetadataUrl: z.string().url(),
  xaa: z.boolean()  // Cross-App Access
})
```

### 10.3 服务器状态机

```
pending → connected / failed / needs-auth / disabled
```

---

## 十一、可借鉴的设计模式

### 11.1 buildTool 工厂模式

```typescript
const TOOL_DEFAULTS = {
  isEnabled: () => true,
  isConcurrencySafe: () => false,
  isReadOnly: () => false,
  checkPermissions: async () => ({ allowed: true }),
}

function buildTool<T extends Tool>(config: T): T {
  return { ...TOOL_DEFAULTS, ...config }
}
```

### 11.2 Feature Flags

```typescript
import { feature } from 'bun:bundle'

if (feature('WORKFLOW_SCRIPTS')) {
  // 条件加载
}
```

### 11.3 Async Generator 流式处理

```typescript
async function* query(params: QueryParams): AsyncGenerator<Message> {
  while (true) {
    const result = await callModel(...)
    for await (const message of stream) {
      yield message
    }
  }
}
```

### 11.4 Registry 模式

```typescript
// 工具注册表
export function getAllBaseTools(): Tool[]
export function getTools(context: ToolContext): Tools

// 任务注册表
export function getAllTasks(): Task[]
export function getTaskByType(type: TaskType): Task | undefined
```

### 11.5 电路断路器

```typescript
const MAX_CONSECUTIVE_FAILURES = 3
if (failures >= MAX_CONSECUTIVE_FAILURES) {
  return // 停止重试
}
```

---

## 十二、对 OpenClaw 的建议

### 高优先级

1. **buildTool 工厂模式**
   - 统一工具创建接口
   - 减少重复代码
   - 统一默认行为

2. **分层压缩系统**
   - 解决长会话 token 爆表问题
   - 参考 snip → compact → collapse 分层策略

3. **Feature Flags**
   - 便于灰度测试
   - 支持 A/B 实验

### 中优先级

4. **工具权限系统**
   - 细粒度权限控制
   - alwaysAllow/alwaysDeny 规则

5. **Registry 模式**
   - 统一管理工具/任务/技能
   - 动态加载能力

### 长期

6. **多 Agent 协调**
   - 并行任务执行
   - 任务结果聚合

7. **插件 Hooks**
   - 生命周期扩展点
   - 社区生态

---

## 附录：关键文件索引

| 文件 | 行数 | 说明 |
|------|------|------|
| query.ts | 3000+ | 核心查询循环 |
| AgentTool.tsx | 233KB | Agent 工具 |
| compact.ts | 60KB | 压缩引擎 |
| loadSkillsDir.ts | 34KB | 技能加载 |
| pluginOperations.ts | 35KB | 插件操作 |
| tools.ts | - | 工具注册 |
| Tool.ts | - | 工具接口 |
| runAgent.ts | - | Agent 运行 |
| coordinatorMode.ts | - | 协调模式 |
