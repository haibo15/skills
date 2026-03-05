# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

## Search Configuration (2026-03-05)

- **Default Search**: tavily-search (Tavily API)
- **Fallback**: None - always use Tavily for web search unless explicitly specified otherwise

## wolai 日志同步

- **每日工作**: https://www.wolai.com/haibo15/wQYRXYTeMGAUmSrVeMZiz7
- **其他内容**: https://www.wolai.com/haibo15/kRT2Sb4gJmBKXxxEmBFDiM
- 每天总结同步到 wolai（格式：纯文本）

### 同步命令
```
node D:\openclaw_workspace\skills\wolai\scripts\create-blocks.js wQYRXYTeMGAUmSrVeMZiz7 "总结内容"
```

## API Keys (User Environment Variables)

| Key | Description |
|-----|-------------|
| MINIMAX_API_KEY | MiniMax Coding Plan MCP |
| TUSHARE_TOKEN | Tushare Pro 金融数据 |
| GEMINI_API_KEY | Google Gemini API |
| TAVILY_API_KEY | Tavily AI 搜索 |

---

Add whatever helps you do your job. This is your cheat sheet.
