# Claude Code Dream 自动记忆整合

> 版本：v2.1.88
> 源文件：`src/services/autoDream/`

---

## 概述

Dream 是 Claude Code 的**自动记忆整合**功能，会话空闲时在后台运行，整合分散的记忆文件。

---

## 核心组件

### 1. autoDream.ts - 主逻辑

**文件：** `src/services/autoDream/autoDream.ts`

**功能：** 管理 Dream 任务的触发和执行

#### 触发条件（3 层门控）

```typescript
// 1. 时间门控
const hoursSince = (Date.now() - lastConsolidatedAt) / 3_600_000
if (hoursSince < cfg.minHours) return // 默认 24 小时

// 2. 会话数量门控
const sessionIds = await listSessionsTouchedSince(lastAt)
if (sessionIds.length < cfg.minSessions) return // 默认 5 个会话

// 3. 锁门控（防止多进程冲突）
const priorMtime = await tryAcquireConsolidationLock()
if (priorMtime === null) return // 锁被占用
```

#### 阈值配置

```typescript
const DEFAULTS: AutoDreamConfig = {
  minHours: 24,      // 至少 24 小时
  minSessions: 5,    // 至少 5 个新会话
}
```

#### 执行流程

```
触发检查
    ↓
获取会话列表（排除当前会话）
    ↓
获取锁（失败则退出）
    ↓
注册 DreamTask（UI 显示）
    ↓
构建整合提示词
    ↓
runForkedAgent 执行
    ↓
完成/失败 → 更新任务状态
    ↓
写入记忆文件
```

---

### 2. consolidationLock.ts - 分布式锁

**文件：** `src/services/autoDream/consolidationLock.ts`

**功能：** 用文件锁实现多进程协调

#### 锁机制

```typescript
// 锁文件位置
const LOCK_FILE = '.consolidate-lock'  // 在 autoMemPath 内

// 锁过期时间（防止 PID 重用）
const HOLDER_STALE_MS = 60 * 60 * 1000  // 1 小时

// 获取锁
async function tryAcquireConsolidationLock(): Promise<number | null> {
  // 1. 读取现有锁
  const [s, raw] = await Promise.all([stat(path), readFile(path, 'utf8')])
  
  // 2. 检查是否过期或进程已死
  if (isProcessRunning(holderPid) && Date.now() - mtimeMs < HOLDER_STALE_MS) {
    return null  // 锁被占用
  }
  
  // 3. 尝试获取锁
  await writeFile(path, String(process.pid))
  
  // 4. 验证获取成功
  if (parseInt(await readFile(path), 10) !== process.pid) {
    return null  // 竞争失败
  }
  
  return mtimeMs ?? 0  // 返回旧 mtime 用于回滚
}

// 回滚锁
async function rollbackConsolidationLock(priorMtime: number): Promise<void> {
  if (priorMtime === 0) {
    await unlink(path)  // 删除锁文件
  } else {
    await writeFile(path, '')  // 清空内容
    await utimes(path, priorMtime / 1000, priorMtime / 1000)  // 恢复 mtime
  }
}
```

#### 设计亮点

1. **mtime = lastConsolidatedAt** - 巧妙复用文件 mtime 作为时间戳
2. **PID 验证** - 防止进程崩溃后锁无法释放
3. **乐观锁** - 先写入再验证，竞争失败则退出

---

### 3. consolidationPrompt.ts - 整合提示词

**文件：** `src/services/autoDream/consolidationPrompt.ts`

**功能：** 构建记忆整合的系统提示词

#### 提示词结构

```
1. ORIENT - 了解当前记忆状态
2. GATHER - 收集会话中的关键信息
3. CONSOLIDATE - 整合到记忆文件
4. PRUNE - 删除过时的记忆
```

---

### 4. DreamTask.ts - UI 展示

**文件：** `src/tasks/DreamTask/DreamTask.ts`

**功能：** 让后台任务在 UI 中可见

#### 任务状态

```typescript
type DreamTaskState = TaskStateBase & {
  type: 'dream'
  phase: 'starting' | 'updating'
  sessionsReviewing: number
  filesTouched: string[]
  turns: DreamTurn[]
  abortController?: AbortController
  priorMtime: number
}
```

#### 生命周期

```
registerDreamTask() → 添加到任务列表
    ↓
addDreamTurn() → 更新进度（Shift+↓ 可查看）
    ↓
completeDreamTask() / failDreamTask() → 结束
```

---

## 与其他系统的交互

| 系统 | 交互 |
|------|------|
| extractMemories | 共享 createAutoMemCanUseTool |
| forkedAgent | 使用 runForkedAgent 执行 |
| Task System | 注册 DreamTask 状态 |
| consolidationLock | 文件锁协调 |
| 记忆文件 | 读写 ~/.claude/projects/<path>/memory/ |

---

## Feature Flags

| Flag | 说明 |
|------|------|
| `TEAMMEM` | 团队记忆支持 |
| `tengu_onyx_plover` | Dream 阈值配置 |
| `isAutoDreamEnabled()` | Dream 总开关 |

---

## 对 OpenClaw 的借鉴

### 1. 多层门控
- 时间 + 数量 + 锁
- 避免无效的资源消耗

### 2. 文件锁实现分布式协调
- 简单可靠
- 利用 mtime 作为时间戳

### 3. 后台任务 UI 化
- Shift+↓ 查看进度
- 用户感知后台任务

### 4. 记忆整合的 4 阶段
- ORIENT → GATHER → CONSOLIDATE → PRUNE
- 结构化的整合流程

---

*最后更新：2026-04-03*
