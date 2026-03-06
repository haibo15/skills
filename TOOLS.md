# TOOLS.md - 本地工具配置

Skills 定义了工具的工作方式。这个文件用于记录你特有的配置——那些针对你个人环境的内容。

## 记录内容

例如：

- 摄像头名称和位置
- SSH 主机和别名
- TTS 首选语音
- 音箱/房间名称
- 设备昵称
- 任何特定于环境的内容

## 示例

```markdown
### 摄像头

- living-room → 客厅，180° 广角
- front-door → 门口， motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- 首选语音: "Nova" (温暖，略英式)
- 默认音箱: Kitchen HomePod
```

## 为什么分开？

Skills 是共享的。你的配置是你的。保持分开意味着更新 skills 时不会丢失你的配置，分享 skills 时不会泄露你的基础设施。

## 搜索配置 (2026-03-05)

- **默认搜索**: tavily-search (Tavily API)
- **备用搜索**: MiniMax MCP (web_search - 网络搜索)
- 首先使用 Tavily 进行网页搜索，当无法使用时再使用 MiniMax

## wolai 日志同步

- **每日工作**: https://www.wolai.com/haibo15/wQYRXYTeMGAUmSrVeMZiz7
- **其他内容**: https://www.wolai.com/haibo15/kRT2Sb4gJmBKXxxEmBFDiM
- 每天总结同步到 wolai（格式：纯文本）

### 同步命令
```
node D:\openclaw_workspace\skills\wolai\scripts\create-blocks.js wQYRXYTeMGAUmSrVeMZiz7 "总结内容"
```

## API Keys (用户环境变量)

| 变量名 | 说明 |
|--------|------|
| MINIMAX_API_KEY | MiniMax Coding Plan MCP |
| TUSHARE_TOKEN | Tushare Pro 金融数据 |
| GEMINI_API_KEY | Google Gemini API |
| TAVILY_API_KEY | Tavily AI 搜索 |
| QVERIS_API_KEY | QVeris 工具搜索服务 |

## 飞书配置

- **海波飞书ID**: ou_536316328b000126323df9245999a0bd
- 用于发送消息时指定目标用户

## 邮件配置 (imap-smtp-email)

技能路径: `D:\openclaw_workspace\skills\imap-smtp-email`

配置文件:
- `.env.gmail` - Gmail (需代理)
- `.env.163` - 163邮箱(4591475vc@163.com)
- `.env.163.2` - 163邮箱(4591475@163.com)

切换配置:
```powershell
# 切换到 Gmail
Copy-Item .env.gmail .env

# 切换到 163邮箱1
Copy-Item .env.163 .env
```

## 地址

- **家**: 浙江省杭州市余杭区 (120.031852,30.253222)
- **公司**: 浙江省杭州市西湖区 (120.116791,30.29027)

---

添加任何对你有帮助的内容。这是你的速查表。
