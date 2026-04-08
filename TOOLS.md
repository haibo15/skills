# TOOLS.md - 本地工具配置

Skills 定义了工具的工作方式。这个文件用于记录你特有的配置——那些针对你个人环境的内容。

## 为什么分开？

Skills 是共享的。你的配置是你的。保持分开意味着更新 skills 时不会丢失你的基础设施，分享 skills 时不会泄露你的环境。

---

## 核心配置

### API Keys (用户环境变量)

| 变量名 | 说明 |
|--------|------|
| MINIMAX_API_KEY | MiniMax Coding Plan MCP |
| TUSHARE_TOKEN | Tushare Pro 金融数据 |
| GEMINI_API_KEY | Google Gemini API |
| TAVILY_API_KEY | Tavily AI 搜索 |
| QVERIS_API_KEY | QVeris 工具搜索服务 |

### 飞书配置

- **海波飞书ID**: ou_536316328b000126323df9245999a0bd
- **中文文件名问题**: 发送中文名称的文件会出现乱码，发送前需将文件名改为拼音形式

### 邮件配置 (imap-smtp-email)

技能路径: `D:\openclaw_workspace\skills\imap-smtp-email`

| 配置文件 | 用途 | 邮箱 |
|----------|------|------|
| `.env` | 邦盛企业邮箱 | yuhb@bsfit.com.cn |
| `.env.163` | 163邮箱 | 4591475@163.com |

**切换配置:**
```powershell
# 切换到邦盛企业邮箱
Copy-Item .env .env.current

# 切换到163邮箱
Copy-Item .env.163 .env.current
```

---

### 文档处理工具（TOOLS.md 里已记录的方法，优先使用）

| 格式 | Skill 路径 | 读取命令 | 说明 |
|------|-----------|---------|------|
| Word (.docx) | `D:\openclaw_workspace\skills\minimax-docx` | `bash skills/minimax-docx/scripts/docx_preview.sh <file.docx>` | pandoc 转 markdown |
| Word (.doc) | `D:\openclaw_workspace\skills\minimax-docx` | `bash skills/minimax-docx/scripts/doc_to_docx.sh <file.doc> <outdir>` | 需 LibreOffice |
| PDF | `D:\openclaw_workspace\skills\minimax-pdf` | `python skills/minimax-pdf/scripts/analyze.py <file.pdf>` | 或用 pdf 工具直接读 |
| Excel | `D:\openclaw_workspace\skills\minimax-xlsx` | `python skills/minimax-xlsx/scripts/read_xlsx.py <file.xlsx>` | pandas 读取 |
| PPT | `D:\openclaw_workspace\skills\pptx-generator` | `pandoc -f pptx -t plain <file.pptx>` | pandoc 转文本 |

**注意：** 以上是 TOOLS.md 里记录的标准方法，调用 skill 时优先查看对应 SKILL.md 的具体说明。

---

## 📌 ClawHub 镜像

- **镜像站**: https://cn.clawhub-mirror.com/ （网络有问题时可用）
- **用途**: 搜索和安装 agent skills

## 投资分析工具

### 搜索配置

- **默认搜索**: tavily-search (Tavily API)
- **备用搜索**: MiniMax MCP (web_search)
- 调用命令: `mcporter call minimax.web_search query="查询内容"`

### tushare-finance

- **Skill**: `D:\openclaw_workspace\skills\tushare-data`
- **Token**: TUSHARE_TOKEN
- **文档**: https://tushare.pro/document/2
- **用途**: A股行情、财务报表、宏观经济数据

### qveris-official

- **Skill**: `D:\openclaw_workspace\skills\qveris-official`
- **用途**: 搜索投资相关工具、数据、权威来源
- **使用场景**: 查不到的数据用 qveris 搜索

### 多智能体投研 (multi-agent-research)

**三种使用模式：**

#### 模式一：批量自动分析（后台运行）
```bash
# 启动批量任务（跳过联网搜索，节省额度）
# Phase0 只用 Tushare 基础数据 + LLM 训练知识生成骨架档案
python skills/multi-agent-research/batch_runner.py --all

# 查看进度
python skills/multi-agent-research/batch_runner.py --status

# 窗口控制（默认 22:00-09:00）
python skills/multi-agent-research/batch_runner.py --all --window-start 22:00 --window-end 09:00

# 重试失败股票
python skills/multi-agent-research/batch_runner.py --retry-failed

# 重置并重新开始
python skills/multi-agent-research/batch_runner.py --all --reset
```

**批量任务完成后**：自动更新 `batch_manifest_*.json` + 重建 `reports/index.md`

#### 模式二：带联网搜索的完整流程（推荐）
```bash
# 单次调用，联网搜索+LLM降级填充档案，生成完整研报（只生1份）
python skills/multi-agent-research/coordinator/coordinator.py --with-search <股票代码>
```

- Phase0：尝试联网搜索，失败则 LLM 降级填充档案（不卡住）
- Phase1/2/3：生成完整研报
- **每次调用只生成 1 份研报**

#### 模式三：快速流程（Phase0 骨架已存在时）
```bash
# Phase0 直接复用磁盘缓存，跳过骨架生成，节省 token
python skills/multi-agent-research/coordinator/coordinator.py <股票代码>
```

#### 模式四：高质量档案流程（最高质量，需手动联网注入）
```bash
# Step 1: 只刷新档案骨架（不生成研报）
python skills/multi-agent-research/coordinator/coordinator.py --refresh-profile <股票代码>

# Step 2: 主会话联网搜索（100%成功）
mcporter call minimax.web_search query="<公司名> 2025年 业绩 营收 净利润"

# Step 3: 手工写入档案
# 路径: reports/<代码>_<公司名>/business_profile/<代码>_<公司名>.md

# Step 4: 生成研报
python skills/multi-agent-research/coordinator/coordinator.py --with-search <股票代码>
```

**关键参数:**
- 批量模式 `skip_bp_search=True`: 自动跳过联网搜索，节省 API 额度
- `--refresh-profile`: 只刷新档案骨架，不生成研报

---

## MiniMax 办公套件 (2026-03-27)

### Word - minimax-docx

- **路径**: `D:\openclaw_workspace\skills\minimax-docx`
- **功能**: DOCX 创建、编辑、模板套用、公文格式
- **依赖**: .NET SDK 8.0 (`C:\Program Files\dotnet`)
- **验证**: `bash skills/minimax-docx/scripts/env_check.sh`

### Excel - minimax-xlsx

- **路径**: `D:\openclaw_workspace\skills\minimax-xlsx`
- **功能**: XLSX 创建、编辑、公式校验、财务颜色标准
- **依赖**: 无特殊依赖

### PDF - minimax-pdf

- **路径**: `D:\openclaw_workspace\skills\minimax-pdf`
- **功能**: PDF 生成（15种模板）、表单填充、格式转换
- **依赖**: Python 3.11 (`C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe`)
- **Python包**: reportlab, pypdf, matplotlib, playwright
- **验证**: `bash skills/minimax-pdf/scripts/make.sh check`

### PPT - pptx-generator

- **路径**: `D:\openclaw_workspace\skills\pptx-generator`
- **功能**: PPTX 创建、PptxGenJS、完整设计系统
- **依赖**: pptxgenjs 4.0.1 (npm)
- **验证**: `npm list -g pptxgenjs`

---

## 语音/TTS 功能

### Voice Pipeline (语音处理)

- **Skill**: `D:\openclaw_workspace\skills\voice-pipeline`
- **流程**: 语音识别 → 回复生成 → 语音合成 → 飞书发送
- **触发**: 用户发送语音消息时使用

### MiniMax 多模态 (2026-03-27)

- **Skill**: `D:\openclaw_workspace\skills\minimax-multimodal`
- **功能**: TTS、图像生成、音乐生成、视频生成
- **依赖**: FFmpeg 8.1, jq 1.8.1
- **PATH设置**:
```powershell
$env:PATH = "C:\Users\bangsun\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-full_build\bin;C:\Users\bangsun\AppData\Local\Microsoft\WinGet\Packages\jqlang.jq_Microsoft.Winget.Source_8wekyb3d8bbwe;$env:PATH"
```
- **验证**: `bash skills/minimax-multimodal/scripts/check_environment.sh`

**常用命令:**
```bash
# 图像生成
bash skills/minimax-multimodal/scripts/image/generate_image.sh t2i --prompt "描述" -o output.png

# TTS
bash skills/minimax-multimodal/scripts/tts/generate_voice.sh tts "文字" -v female-shaonv -o output.mp3

# 视频
bash skills/minimax-multimodal/scripts/video/generate_video.sh --mode t2v --prompt "描述" --output output.mp4

# 音乐
bash skills/minimax-multimodal/scripts/music/generate_music.sh --instrumental --prompt "风格描述" --output output.mp3 --download
```

### Edge-TTS (备用)

- **Skill**: `D:\openclaw_workspace\skills\edge-tts`
- **用途**: 备用 TTS，免费无限制
- **常用语音**: zh-CN-XiaoxiaoNeural (女声), zh-CN-YunxiNeural (男声)

### 语音识别 (faster-whisper)

- **Skill**: `D:\openclaw_workspace\skills\faster-whisper`
- **Python**: `C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe`
- **模型路径**: `C:\Users\bangsun\.cache\huggingface\models--Systran--faster-whisper-base\snapshots\ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66`

### 语音习惯

- 用户发语音 → 我用语音回复
- 用户发文字 → 我用文字回复
- 直接说"语音"或"tts"关键词，我会自动用语音回复

---

## 其他工具

### wolai 日志同步

- **空间**: wolai - openclaw（海波自建，海波自己维护）
- **子页面**: 每日工作 等
- **API格式注意:**
- ✅ 正确: `{type: 'text', content: '内容'}`
- ❌ 错误: `{type: 'text', text: {content: '内容'}}`

### 图片理解

- **服务**: MiniMax MCP understand_image
- **命令**: `mcporter call minimax.understand_image image_source="图片路径" prompt="提示"`

### 飞书 CLI (lark-cli)

海波已安装 `@larksuite/cli@1.0.1`，扫码授权了"余海波"身份，权限 token 有效期见 `lark-cli doctor`。

**命令入口**: `lark-cli.cmd`（位于 `C:\Users\bangsun\AppData\Roaming\npm\`）

**11大领域能力**：
- `calendar` — 日历 agenda/创建会议/忙闲查询/智能推荐会议时间
- `docs` — 创建/读取/更新文档、搜索、插入图片/文件
- `base` — 多维表格（字段/记录/视图/仪表盘/工作流/表单/角色权限）
- `sheets` — 电子表格读写/追加/导出
- `im` — 发消息、群聊管理、消息搜索、下载资源
- `task` — 创建任务/分配负责人/子任务/清单
- `wiki` — 知识库空间和节点管理
- `drive` — 云盘上传/下载、评论、权限
- `contact` — 搜索用户、获取用户信息
- `mail` — 邮件收发/草稿/回复/转发/搜索（OpenClaw 插件未覆盖此能力！）
- `vc` — 视频会议记录查询

**常用命令示例**：
```bash
# 查看日历议程
lark-cli calendar +agenda

# 搜索文档/Wiki
lark-cli docs +search --query "关键词"

# 读取文档内容
lark-cli docs +fetch <文档token或URL>

# 发送消息
lark-cli im +messages-send --user-id <open_id> --content "消息内容"

# 搜索消息
lark-cli im +messages-search --query "关键词"

# 健康检查
lark-cli doctor

# 通用 API 调用
lark-cli api GET /open-apis/calendar/v4/calendars
```

**优势 vs OpenClaw 现有插件**：
- `mail` 邮件能力是 OpenClaw 飞书插件没有覆盖的！
- `vc` 视频会议记录是新增的
- `docs +search` 可以跨知识库搜索，比 OpenClaw 插件更全面
- `im +messages-search` 跨会话消息搜索更强大

**升级版本**: `npm update -g @larksuite/cli`（当前 1.0.1，最新 1.0.2）

### 知识星球 (zsxq)

- **Skill**: `D:\openclaw_workspace\skills\zsxq`
- **Token配置**: `skills/zsxq\.env` 文件中的 `ZSXQ_TOKEN`
- **获取token**: 登录知识星球网页版 → F12 → Application → Cookies → 找到 `zsxq_access_token`

### 持仓同步 (portfolio-sync)

**触发词**: "更新股票持仓"、"同步持仓"、"刷新持仓"

**流程:**
1. 你告诉我最终持仓
2. 读取 `D:\openclaw_workspace\portfolio.md`
3. 只更新你提到的股票
4. 同步到: `skills/xueqiu-summary/portfolio.json`, `skills/stock-monitor/watchlist.json`

**推荐格式**: `更新股票持仓：华能国际3900股 成本7.008；小鹏汽车-W200股 成本63.831`

---

## 通用配置

### 子代理调用规则

**重要**: 子代理是独立运行环境，**所有需要环境变量的工具，调用时都必须传 env 参数**

| 工具 | 环境变量 |
|------|----------|
| Tushare | TUSHARE_TOKEN |
| MiniMax MCP | MINIMAX_API_KEY |
| Tavily 搜索 | TAVILY_API_KEY |
| QVeris | QVERIS_API_KEY |

**sessions_spawn 正确写法:**
```javascript
sessions_spawn(
  model: "minimax-portal/MiniMax-M2.5",
  task: "任务描述",
  env: {
    "TUSHARE_TOKEN": "98be6009263e9623...",
    "TAVILY_API_KEY": "xxx"
  }
)
```

### 输出目录

- **通用输出目录**: `D:\openclaw_workspace\output`
- 生成的图片、音频等文件默认保存到此目录
- 文件名带时间戳避免覆盖

### 常用路径

- **家**: 浙江省杭州市余杭区 (120.031852,30.253222)
- **公司**: 浙江省杭州市西湖区 (120.116791,30.29027)
- **Python**: `C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe`
- **.NET**: `C:\Program Files\dotnet`
