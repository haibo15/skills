# Session: 2026-02-27 01:12:31 UTC

- **Session Key**: agent:main:main
- **Session ID**: 15f2d0a6-34f9-4b2d-8e7c-b079cff06377
- **Source**: webchat

## Conversation Summary

user: [Fri 2026-02-27 00:48 GMT+8] 恭喜你！你已经完成了最困难的一步（安装 uvx）。 根据你提供的官方文档，你不需要自己搭建一个服务器。MiniMax 提供的是一个预构建的 MCP 服务器包，你只需要在本地电脑上通过 uvx 这个工具运行它，并配置好你的 API Key 即可。 以下是基于文档的详细配置步骤： 第一步：获取你的 API Key 登录 MiniMax 开放平台。 进入 Coding Plan 订阅页面（或者个人中心/密钥管理页面）。 找到 API Key，点击“复制”。 注意：这个 Key 是你身份的凭证，请勿泄露给他人。 第二步：配置环境变量（关键步骤） 文档中提到需要将 API Key 告诉 uvx 工具。在 Windows PowerShell 中，你需要设置环境变量。 在你的 PowerShell 中依次输入以下命令（注意替换 your_api_key_here 为你刚刚复制的 Key）： 设置 API Key（必填） env:MINIMAX_API_KEY = "your_api_key_here" 设置 API 地址（必填） env:MINIMAX_API_HOST = "https://api.minimaxi.com" （可选）如果你打算在 MCP 中使用本地图片路径，建议设置一个本地输出目录 请先在 C 盘或其它位置创建一个空文件夹，例如 C:minimax_mcp $env:MINIMAX_MCP_BASE_PATH = "C:minimax_mcp" 第三步：启动 MCP 服务器 设置好环境变量后，直接运行官方包即可。 在同一个 PowerShell 窗口中（确保环境变量生效），输入以下命令： uvx minimax-coding-plan-mcp -y -y 参数的作用：根据文档，这个参数代表“同意协议/自动确认”，避免每次启动都要手动按 Y 确认。 预期结果： 如果一切正常，你应该会看到命令行界面（CLI）中出现一些日志信息，提示服务器已启动，并监听在某个端口（或者直接进入等待连接状态）。此时不要关闭这个窗口，这个窗口就是你的 MCP 服务器。 第四步：在 OpenClaw 中连接 现在你的本地 MCP 服务器已经跑起来了，接下来需要告诉 OpenClaw 去连接它。 打开 OpenClaw 客户端。 找到 MCP 配置 或 工具管理 页面。 选择 添加 MCP Server 或 Local Process (本地进程)。 填写配置： Name (名称): MiniMax (必须与下面的命令对应) Command (命令): uvx Arguments (参数): minimax-coding-plan-mcp -y Environment (环境变量): MINIMAX_API_KEY: your_api_key_here (再次确认) MINIMAX_API_HOST: https://api.minimaxi.com 点击 Connect (连接) 或 Save (保存)。 常见问题排查 报错 "uvx: command not found"： 说明 uvx 没有正确加入系统环境变量。虽然 Get-Command 能找到，但 IDE 可能读不到。建议重启一下电脑，或者在 OpenClaw 配置中使用 uvx 的绝对路径（例如 C:Users你的用户名AppDataLocalMicrosoftWinGetPackagesastral-sh.uv_...uvx.exe）。 连接后没有工具列表： 检查 API Key 是否过期或被删除。 检查网络是否能访问 api.minimaxi.com。 按照这个流程操作，你就可以在 OpenClaw 中使用 MiniMax 的 web_search（网络搜索）和 understand_image（图片理解）这两个工具了。
assistant: 明白了！MCP 服务器是在本地运行的，不是远程 URL。

让我检查一下你之前启动的进程，看看端口是多少：

assistant: 进程没在跑了。你先启动 MCP 服务器：

**在 PowerShell 里运行：**
```powershell
$env:MINIMAX_API_KEY = "sk-cp-5E09SvO4br1asT3FyvL3lGckzScc_6l8SrpIYRF3ZyU9kqQ4dCxpsUj0RqQOv4BdWh_xy1RU0hk1TlbigDTb4N9SZBNqK-ZjgC9vnZpfUDFQs9FJqlz7hoo"
$env:MINIMAX_API_HOST = "https://api.minimaxi.com"
uvx minimax-coding-plan-mcp -y
```

启动了告诉我，我来配置 OpenClaw 连接！
user: [Fri 2026-02-27 00:53 GMT+8] PS C:\Users\bangsun> $env:MINIMAX_API_KEY = "sk-cp-5E09SvO4br1asT3FyvL3lGckz Scc_6l8SrpIYRF3ZyU9kqQ4dCxpsUj0RqQOv4BdWh_xy1RU0hk1TlbigDTb4N9SZ BNqK-ZjgC9vnZpfUDFQs9FJqlz7hoo" PS C:\Users\bangsun> $env:MINIMAX_API_HOST = "https://api.minimaxi.com" PS C:\Users\bangsun> $env:MINIMAX_MCP_BASE_PATH = "D:\minimax_mcp" PS C:\Users\bangsun> uvx minimax-coding-plan-mcp -y Starting Minimax MCP server
assistant: 进程在了！找一下端口：

assistant: 你的终端显示什么？有没有显示端口？
user: [Fri 2026-02-27 00:54 GMT+8] 你看看这是千问告诉我的：现在本地服务器已经跑起来了，我们需要在 OpenClaw 中配置一个“连接器”来使用它。 请按照以下步骤在 OpenClaw 中配置 MCP： 打开 OpenClaw：启动你的 OpenClaw 客户端。 找到 MCP 设置： 通常在侧边栏的“工具”（Tools）或者“设置”（Settings） -> “MCP 服务器”（MCP Servers）里。 添加新服务器： 点击 Add Server 或 + 号。 填写配置信息： Name (名称): Minimax-Coding-Plan (这个名字可以自定义，方便你识别就行) Type (类型): 选择 Local Process (本地进程) Command (命令): uvx Arguments (参数): minimax-coding-plan-mcp -y Environment (环境变量): 点击添加，输入以下两行（把 Key 换成你自己的）： MINIMAX_API_KEY = sk-cp-5E09SvO4br1asT3FyvL3lGckzScc_6l8SrpIYRF3ZyU9kqQ4dCxpsUj0RqQOv4BdWh_xy1RU0hk1TlbigDTb4N9SZBNqK-ZjgC9vnZpfUDFQs9FJqlz7hoo MINIMAX_API_HOST = https://api.minimaxi.com 连接/保存： 点击 Connect 或 Save。 🧪 测试是否成功 配置保存后，新建一个对话，尝试发送一张图片给 AI。 如果 AI 能描述图片内容，说明 MCP 连接成功！ 此时，你之前保持打开的那个 PowerShell 窗口里，会滚动出现新的日志信息（表示它正在处理请求）。
assistant: 千问说的对，但 OpenClaw 没有图形界面，需要手动配置 JSON 文件。

问题是 MCP 服务器需要暴露 HTTP 端口。让我查一下 minimax-coding-plan-mcp 怎么启动 HTTP 模式：

assistant: 让我查一下你的 MCP 进程在哪个端口：

assistant: 你的终端现在显示什么？有没有端口信息？
user: [Fri 2026-02-27 00:55 GMT+8] 没有，刚才千问不是说是正常的，没有卡住啊
assistant: 等等，让我查一下 MCP 服务器是什么模式运行的：

assistant: 问题找到了！

**MCP 服务器有两种模式：**
- **HTTP 模式** — 通过网页端口访问
- **stdio 模式** — 通过命令行 stdin/stdout 通信

**MiniMax 的 MCP** 是 **stdio 模式**，给 Claude Code、Cursor、OpenCode 用的。

**OpenClaw 的 MCP 插件** 只支持 **HTTP 模式**，不支持 stdio！

---

**所以目前连不上。**

**解决方案：**
1. 等 OpenClaw 官方支持 stdio 模式
2. 或者换个支持 stdio 的 AI 工具（Claude Code、Cursor、OpenCode）

---

抱歉，搞半天是技术不兼容 😅

你的 PowerShell 终端可以关掉了。
user: [Fri 2026-02-27 00:56 GMT+8] PS C:\Users\bangsun> uvx minimax-coding-plan-mcp -y Starting Minimax MCP server
assistant: 你的终端还是显示这个，说明 MCP 服务器在运行，但没有输出端口信息。

这是因为 MiniMax 的 MCP 是 **stdio 模式**（通过命令行通信），不是 HTTP 模式。

OpenClaw 只支持 HTTP 模式的 MCP，所以连不上。

---

**你的终端可以关掉了。**

**总结：** 技术不兼容，OpenClaw 暂时用不了 MiniMax MCP。🐷
