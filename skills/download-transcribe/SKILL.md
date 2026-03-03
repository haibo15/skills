# download-transcribe

下载音视频并转录成文字。支持 B站、小宇宙、抖音等国内平台。

## 使用方法

直接发链接给我，或者运行：
```
powershell -ExecutionPolicy Bypass -File "D:\openclaw_workspace\skills\download-transcribe\scripts\download-transcribe.ps1" -Url "链接"
```

## 工作流程

1. 自动识别平台（B站、小宇宙、抖音等）
2. 用 yt-dlp 下载音频
3. 用 whisper 转录
4. 返回文字

## 环境要求

- yt-dlp (`pip install yt-dlp`)
- whisper (`pip install openai-whisper`)
- ffmpeg (winget install ffmpeg)

## 支持平台

- B站 (bilibili.com)
- 小宇宙 (xiaoyuzhou.fm)
- 抖音 (douyin.com)
- YouTube
- 通用链接

## 注意事项

- 首次运行 whisper 会下载模型 (~140MB)
- B站 1080P 需要登录 Cookie
