# Claude Code MCP 服务器架构

> 版本：v2.1.88
> 源文件：`src/services/mcp/`

---

## 概述

MCP（Model Context Protocol）服务器架构支持扩展 Claude Code 的工具能力。

---

## 传输类型

```typescript
type Transport = 'stdio' | 'sse' | 'sse-ide' | 'http' | 'ws' | 'sdk'
```

---

## OAuth 支持

```typescript
const McpOAuthConfigSchema = z.object({
  clientId: z.string().optional(),
  callbackPort: z.number().int().positive().optional(),
  authServerMetadataUrl: z.string().url(),
  xaa: z.boolean()  // Cross-App Access
})
```

---

## 服务器状态机

```
pending → connected / failed / needs-auth / disabled
```

---

## 工具加载

```typescript
// 从 MCP 服务器获取工具
const tools = await fetchToolsForClient(client)
```

---

## 对 OpenClaw 的借鉴

1. **多种传输类型支持**
2. **OAuth 认证流程**
3. **状态机管理连接状态**

---

*最后更新：2026-04-07*
