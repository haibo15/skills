# Claude Code Hooks 钩子系统

> 版本：v2.1.88
> 源文件：`src/utils/hooks/`

---

## 概述

Hooks 系统允许在关键生命周期注入自定义逻辑，支持 4 种类型：prompt、bash、http、exec。

---

## 事件类型

**文件：** `src/utils/hooks/hookEvents.ts`

```typescript
type HookEvent =
  | 'SessionStart'      // 会话开始
  | 'Setup'            // 初始化
  | 'BeforeTool'       // 工具执行前
  | 'AfterTool'        // 工具执行后
  | 'BeforeMessage'    // 消息发送前
  | 'AfterMessage'     // 消息接收后
  | 'UserInput'        // 用户输入
  | 'SubagentStart'    // 子 Agent 启动
  | 'SubagentStop'     // 子 Agent 停止
  | 'Stop'             // 停止
  | 'PostSampling'     // 采样后
```

---

## Hook 类型

| 类型 | 说明 |
|------|------|
| prompt | 注入文本到 prompt |
| bash | 执行 shell 命令 |
| http | 发送 HTTP 请求 |
| exec | 执行 Agent |

---

## 配置格式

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

---

## 生命周期

```typescript
emitHookStarted(hookId, hookName, hookEvent)
startHookProgressInterval(...)  // 进度输出
emitHookResponse(...)           // 结果返回
```

---

## 对 OpenClaw 的借鉴

**可复制的设计：**
1. 事件驱动的钩子系统
2. 4 种钩子类型（prompt/bash/http/exec）
3. BeforeTool/AfterTool 生命周期

---

*最后更新：2026-04-07*
