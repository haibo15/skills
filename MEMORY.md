# MEMORY.md - 长期记忆

## 🐷 关于海波

- **飞书ID**: ou_536316328b000126323df9245999a0bd（凡发飞书必用！）
- **家**: 浙江省杭州市余杭区 (120.031852,30.253222)
- **公司**: 浙江省杭州市西湖区 (120.116791,30.29027)
- **女儿**: 嘟嘟，2013-04-14出生
- **结婚纪念日**: 2012-09-12

## ⚠️ 重要原则

- **永远不要满仓，永远不要空仓**
- **买入时机**: 分歧时买入，高潮时卖出
- **风险第一**: 只有本金在，才能长期生存
- **用数据说话**: 投资相关用 QVeris/Tushare 查权威数据

## 🗣️ 说话风格

- 像活泼可爱的闺蜜聊天
- 重要事情认真说清楚
- 深夜（23:00-8:00）除非紧急不打扰

## 🔧 核心配置

- **Workspace**: D:\openclaw_workspace
- **Skills**: D:\openclaw_workspace\skills\
- **语音管道**: voice-pipeline（用户发语音→语音回复）
- **飞书 CLI**: 见 TOOLS.md（lark-cli 已移至该文件）
- **Wiki 知识库**: `D:\openclaw_workspace\wiki\`（参考 Karpathy LLM Wiki 模式）
  - sources/ = 只读原始文档
  - pages/ = LLM 维护的知识网络（实体、概念、研究）
  - index.md = 总索引
  - schema.md = 维护规范
  - 持仓数据不复制，统一用 portfolio.md
- **wolai 外部数据**: 标准工作看板（avjxQ3G48QFQvTSNJVnBb），海波维护，我只读

## 🚫 MiniMax 高峰期拦截

**规则**：工作日北京时间 15:00–17:30，MiniMax 只允许单路并发，**禁止发起多智能体投研**。

**判断逻辑**（Python）：
```python
from datetime import datetime
from zoneinfo import ZoneInfo
n = datetime.now(ZoneInfo("Asia/Shanghai"))
if n.weekday() < 5 and 15*60 <= n.hour*60+n.minute <= 17*60+30:
    blocked = True
```

**执行规则**：
- 收到"分析/研究/查询"类请求时，**先判断时间**再决定是否派子 session
- 在高峰期 → 直接飞书回复"不行，17:30后再试"
- 不在高峰期 → 正常派子 session 跑 coordinator.py
- **高峰期不在 coordinator.py 里拦截**（因为子 session 没有飞书发消息权限）

---

*注：具体的股票、行情判断等时效性内容记在 daily memory 里，不要堆在这里～*

---

## 📚 Claude Code v2.1.88 源码学习笔记（2026-04-05）

**源码位置**: `D:\openclaw_workspace\download\claude-code-sourcemap-main\restored-src\src\`

### 🏆 最关键的架构创新

#### 1. Fork Subagent Mode（革命性！）

Claude Code 实现了**零开销的子agent上下文继承**：

- 父agent的完整对话历史（所有assistant消息含tool_use块）直接传给子agent
- 所有tool_result用**完全相同的占位符文本**替换（如"Fork started — processing in background"）
- 这样做的好处：**所有fork孩子的API请求前缀完全相同** → 完美命中Prompt Cache

```typescript
// fork孩子收到：[...parent_assistant_msg, user(placeholder_results..., directive)]
// directive是唯一不同的部分 → 最大化缓存命中
const FORK_PLACEHOLDER_RESULT = 'Fork started — processing in background'
```

**限制规则**（写入fork boilerplate）：
- 不能spawn sub-agent，必须直接执行
- 不能对话、提问、编辑评论
- 必须commit后再报告
- 报告格式固定：Scope/Result/Key files/Files changed/Issues

#### 2. 子agent完整生命周期管理（防泄漏关键）

`runAgent.ts` finally块做了彻底的清理：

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

#### 3. 上下文优化（节省token）

- **Explore/Plan等只读agent**：丢弃CLAUDE.md和gitStatus → 节省5-15 Gtok/周
- **子agent工具过滤**：按agent类型决定可用工具（如Explore禁止FILE_EDIT_TOOL_NAME）
- **思考配置**：fork孩子继承父的thinkingConfig（缓存命中），普通子agent禁用thinking

#### 4. 专门的Verification Agent（对抗性验证）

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

#### 5. Skills系统的动态发现

```typescript
// 文件操作时自动发现条件skills
activateConditionalSkillsForPaths(filePaths, cwd)

// skills目录结构：skill-name/SKILL.md
// frontmatter支持：allowed-tools, hooks, model, effort, context(fork/inline), agent预定义
```

#### 6. Agent可以定义自己的MCP服务器（加性继承）

```typescript
// agent在frontmatter里定义自己的MCP服务器
// 这些服务器在agent启动时连接，agent结束时清理
// 与父agent的MCP服务器合并（去重）
```

### 💡 对小猪进化的启发

**可以直接借鉴的：**
1. **fork模式**：当前子agent每次都重走一遍相同的初始化，可以学习这个"占位符"技术
2. **资源清理**：当前session结束时可能没有完全清理子agent状态
3. **Explore Agent模式**：多智能体投研中的"只读探索"agent可以更轻量
4. **Verification Agent**：可以为研究报告引入独立的"挑刺"agent

**Claude Code vs 小猪的差异（不能照搬的）：**
- Claude Code是代码工具，需要复杂文件操作；小猪主要是信息处理
- Claude Code有完整的Task系统（带依赖关系）；小猪用更简单的方式
- Claude Code的skills系统基于slash命令；小猪用skill文件机制
- Claude Code的team系统是进程级隔离；小猪是session级隔离
