# TOOLS.md - 本地工具配置

Skills 定义了工具的工作方式。这个文件用于记录你特有的配置——那些针对你个人环境的内容。

## 为什么分开？

Skills 是共享的。你的配置是你的。保持分开意味着更新 skills 时不会丢失你的基础设施，分享 skills 时不会泄露你的环境。

---

## 核心配置

### API Keys (环境变量)

| 变量名             | 说明                      |
| --------------- | ----------------------- |
| MINIMAX_API_KEY | MiniMax Coding Plan MCP |
| TUSHARE_TOKEN   | Tushare Pro 金融数据        |
| GEMINI_API_KEY  | Google Gemini API       |
| TAVILY_API_KEY  | Tavily AI 搜索            |
| QVERIS_API_KEY  | QVeris 工具搜索服务           |

### 飞书配置

- **海波飞书ID**: ou_536316328b000126323df9245999a0bd
- **中文文件名问题**: 发送中文名称的文件会出现乱码，发送前需将文件名改为拼音形式

### 邮件配置

技能路径: `D:\openclaw_workspace\skills\imap-smtp-email`

| 配置文件       | 用途     | 邮箱                |
| ---------- | ------ | ----------------- |
| `.env`     | 邦盛企业邮箱 | yuhb@bsfit.com.cn |
| `.env.163` | 163邮箱  | 4591475@163.com   |

切换配置: `Copy-Item .env.163 .env.current` (切换到163)

---

## 文档处理工具

调用 skill 时优先查看对应 SKILL.md 的具体说明。

### Word (.docx / .doc)

- **Skill**: `D:\openclaw_workspace\skills\minimax-docx`
- **功能**: DOCX 创建、编辑、模板套用、公文格式
- **依赖**: .NET SDK 8.0 (`C:\Program Files\dotnet`)
- **读取**: `bash skills/minimax-docx/scripts/docx_preview.sh <file.docx>` (pandoc 转 markdown)
- **验证**: `bash skills/minimax-docx/scripts/env_check.sh`

### Excel (.xlsx)

- **Skill**: `D:\openclaw_workspace\skills\minimax-xlsx`
- **功能**: XLSX 创建、编辑、公式校验、财务颜色标准
- **读取**: `python skills/minimax-xlsx/scripts/read_xlsx.py <file.xlsx>` (pandas)

### PDF

- **Skill**: `D:\openclaw_workspace\skills\minimax-pdf`
- **功能**: PDF 生成（15种模板）、表单填充、格式转换、**内容读取**
- **依赖**: Python 3.11, reportlab, pypdf, matplotlib, playwright, pillow
- **验证**: `bash skills/minimax-pdf/scripts/make.sh check`
- **安装依赖**: `bash skills/minimax-pdf/scripts/make.sh fix`

#### PDF 读取流程

**第一步：用 pypdf 尝试直接读取文字**

```python
# 文字型PDF（有文本层）→ 直接读取
import pypdf
reader = pypdf.PdfReader('文件.pdf')
for i, page in enumerate(reader.pages[:5]):
    print(page.extract_text())
```

**第二步：判断PDF类型**

```python
# 检查是否有文字层（返回空=图片型，需要走第三步）
# 检查是否有XObject图片：page["/Resources"]["/XObject"]
```

**第三步：图片型PDF → pypdf提取图片 + Pillow转PNG + MiniMax读文字**

1. pypdf 提取图片
2. Pillow 转 PNG/JPEG：`Image.convert('RGB').save('xxx.png')`
3. MiniMax `understand_image` 工具读取文字（支持 PNG/JPG/WebP）

**完整脚本**（图片型PDF→文字）：

```python
# 1. 提取图片
import pypdf, os, io
from PIL import Image

reader = pypdf.PdfReader('xxx.pdf')
os.makedirs('temp_imgs', exist_ok=True)

for i, page in enumerate(reader.pages):
    xobj = page["/Resources"]["/XObject"].get_object()
    for key in xobj.keys():
        obj = xobj[key].get_object()
        if obj.get("/Subtype") == "/Image":
            img_data = obj.get_data()
            # 转RGB并保存
            img = Image.open(io.BytesIO(img_data)).convert('RGB')
            img.save(f'temp_imgs/page_{i+1}.png')

# 2. 用 MiniMax understand_image 读取每张图片
```

#### PDF 生成/编辑

```bash
# 生成PDF（CREATE）
bash skills/minimax-pdf/scripts/make.sh run --title "标题" --type report --out output.pdf

# 表单填充（需要先 inspect）
python skills/minimax-pdf/scripts/fill_inspect.py --input form.pdf
python skills/minimax-pdf/scripts/fill_write.py --input form.pdf --out filled.pdf --values '{}'

# 重新格式化（REFORMAT）
bash skills/minimax-pdf/scripts/make.sh reformat --input source.md --title "标题" --type report --out output.pdf
```

### PPT (.pptx)

- **Skill**: `D:\openclaw_workspace\skills\pptx-generator`
- **功能**: PPTX 创建、PptxGenJS、完整设计系统
- **依赖**: pptxgenjs 4.0.1 (npm)
- **读取**: `pandoc -f pptx -t plain <file.pptx>`
- **验证**: `npm list -g pptxgenjs`

---

## ClawHub 镜像

- **镜像站**: https://cn.clawhub-mirror.com/
- **用途**: 搜索和安装 agent skills

---

## 投资分析工具

### 搜索

- **默认搜索**: tavily-search (Tavily API)
- **备用搜索**: MiniMax MCP (web_search)
- **命令**: `mcporter call minimax.web_search query="查询内容"`

### tushare

- **Skill**: `D:\openclaw_workspace\skills\tushare-data`
- **文档**: https://tushare.pro/document/2
- **用途**: A股行情、财务报表、宏观经济数据

### qveris

- **Skill**: `D:\openclaw_workspace\skills\qveris-official`
- **用途**: 搜索投资相关工具、数据、权威来源

### 多智能体投研 (multi-agent-research)

#### 模式一：批量自动分析（后台运行）

```bash
# 启动批量任务（跳过联网搜索，节省额度）
python skills/multi-agent-research/batch_runner.py --all

# 查看进度
python skills/multi-agent-research/batch_runner.py --status

# 窗口控制（默认 22:00-09:00）
python skills/multi-agent-research/batch_runner.py --all --window-start 22:00 --window-end 09:00

# 重试失败股票
python skills/multi-agent-research/batch_runner.py --retry-failed
```

#### 模式二：单只股票完整研报

```bash
# 带联网搜索（推荐）
python skills/multi-agent-research/coordinator/coordinator.py --with-search <股票代码>

# 快速流程（Phase0 骨架已存在时）
python skills/multi-agent-research/coordinator/coordinator.py <股票代码>

# 只刷新档案骨架
python skills/multi-agent-research/coordinator/coordinator.py --refresh-profile <股票代码>
```

#### 高质量流程（最高质量）

1. `--refresh-profile <股票代码>` 刷新骨架
2. 手动联网搜索并写入 `reports/<代码>_<公司名>/business_profile/<代码>_<公司名>.md`
3. `--with-search <股票代码>` 生成研报

---

## 语音/TTS 功能

### 语音识别 (faster-whisper)

- **Skill**: `D:\openclaw_workspace\skills\faster-whisper`
- **Python**: `C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe`

### TTS 语音合成

#### MiniMax 多模态（主力）

- **Skill**: `D:\openclaw_workspace\skills\minimax-multimodal`
- **依赖**: FFmpeg 8.1, jq 1.8.1
- **验证**: `bash skills/minimax-multimodal/scripts/check_environment.sh`
- **PATH**: `C:\Users\bangsun\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-full_build\bin`

```bash
# TTS
bash skills/minimax-multimodal/scripts/tts/generate_voice.sh tts "文字" -v female-shaonv -o output.mp3

# 图像生成
bash skills/minimax-multimodal/scripts/image/generate_image.sh t2i --prompt "描述" -o output.png

# 视频
bash skills/minimax-multimodal/scripts/video/generate_video.sh --mode t2v --prompt "描述" --output output.mp4
```

#### Edge-TTS（备用，免费无限制）

- **Skill**: `D:\openclaw_workspace\skills\edge-tts`
- **常用语音**: zh-CN-XiaoxiaoNeural (女声), zh-CN-YunxiNeural (男声)

### Voice Pipeline（语音管道）

- **Skill**: `D:\openclaw_workspace\skills\voice-pipeline`
- **流程**: 语音识别 → 回复生成 → 语音合成 → 飞书发送
- **触发**: 用户发送语音消息时使用

### 语音习惯

- 用户发语音 → 我用语音回复
- 用户发文字 → 我用文字回复
- 直接说"语音"或"tts"关键词，我会自动用语音回复

---

## 飞书 CLI (lark-cli)

- **版本**: `@larksuite/cli@1.0.1`（最新 1.0.2）
- **入口**: `lark-cli.cmd`（`C:\Users\bangsun\AppData\Roaming\npm\`）
- **授权**: 扫码授权"余海波"身份（token 有效期见 `lark-cli doctor`）

### 11大领域能力

| 命令         | 功能                             |
| ---------- | ------------------------------ |
| `calendar` | 日历 agenda/创建会议/忙闲查询            |
| `docs`     | 创建/读取/更新文档、搜索                  |
| `base`     | 多维表格（字段/记录/视图/仪表盘）             |
| `sheets`   | 电子表格读写/追加/导出                   |
| `im`       | 发消息、群聊管理、消息搜索                  |
| `task`     | 创建任务/子任务/清单                    |
| `wiki`     | 知识库空间和节点管理                     |
| `drive`    | 云盘上传/下载、评论、权限                  |
| `contact`  | 搜索用户、获取用户信息                    |
| `mail`     | 邮件收发/草稿/回复/转发（OpenClaw 插件未覆盖！） |
| `vc`       | 视频会议记录查询                       |

### 常用命令

```bash
lark-cli calendar +agenda                    # 查看日历议程
lark-cli docs +search --query "关键词"        # 搜索文档/Wiki
lark-cli docs +fetch <token或URL>            # 读取文档内容
lark-cli im +messages-send --user-id <open_id> --content "消息"
lark-cli im +messages-search --query "关键词" # 搜索消息
lark-cli doctor                              # 健康检查
lark-cli api GET /open-apis/...              # 通用 API 调用
```

---

## 其他工具

### wolai 日志同步

- **空间**: wolai - openclaw（海波自建自维护）
- **子页面**: 每日工作 等
- **API格式注意**:
  - ✅ `{type: 'text', content: '内容'}`
  - ❌ `{type: 'text', text: {content: '内容'}}`

### 图片理解

- **服务**: MiniMax MCP understand_image
- **命令**: `mcporter call minimax.understand_image image_source="图片路径" prompt="提示"`

### 知识星球 (zsxq)

- **Skill**: `D:\openclaw_workspace\skills\zsxq`
- **Token**: `skills/zsxq\.env` 中的 `ZSXQ_TOKEN`
- **获取**: 知识星球网页版 → F12 → Application → Cookies → `zsxq_access_token`

### 持仓同步

**触发词**: "更新股票持仓"、"同步持仓"、"刷新持仓"

**流程**: 读取 `portfolio.md` → 只更新提到的股票 → 同步到 `skills/xueqiu-summary/portfolio.json` 和 `skills/stock-monitor/watchlist.json`

**推荐格式**: `更新股票持仓：华能国际3900股 成本7.008；小鹏汽车-W200股 成本63.831`

---

## 高质量交付物方法论 (workflow-optimize)

- **Skill**: `D:\openclaw_workspace\skills\workflow-optimize`
- **方法**: 「锁定需求 → 多视角变体 → 逐轮深化 → 对比交付」四阶段
- **作用**: 任何需要多轮打磨的高质量交付物（报告、方案、分析、文档等）

**触发词**：当你说以下内容时自动激活：

- 「认真做xxx」
- 「深度做xxx」
- 「高质量做xxx」
- 「做一个完整的xxx」
- （任何暗示"要认真做"的需求）

**目录结构**：

```
D:\openclaw_workspace\tracks\{任务名}\{日期}
├── task-01-brief.md          # Phase1：需求锁定
├── task-02-variants.md        # Phase2：变体清单
├── variant-a\
│   ├── r01.md               # 变体A 第1轮
│   └── ...
├── variant-b\
└── task-04-delivery.md      # Phase4：最终交付
```

**核心原则**：

- Acceptance Checklist 是硬终点（不是"感觉差不多了"）
- 每轮必须写磁盘文件（不靠聊天记录）
- 自评分数只是参考，不能替代 Checklist

---

## 通用配置

### 子代理调用规则

**所有需要环境变量的工具，调用时都必须传 env 参数**

| 工具          | 环境变量            |
| ----------- | --------------- |
| Tushare     | TUSHARE_TOKEN   |
| MiniMax MCP | MINIMAX_API_KEY |
| Tavily 搜索   | TAVILY_API_KEY  |
| QVeris      | QVERIS_API_KEY  |

### 输出目录

- **通用输出目录**: `D:\openclaw_workspace\output`
- 文件名带时间戳避免覆盖

### 常用路径

| 项目     | 路径                                                                    |
| ------ | --------------------------------------------------------------------- |
| 家      | 浙江省杭州市余杭区 (120.031852,30.253222)                                      |
| 公司     | 浙江省杭州市西湖区 (120.116791,30.29027)                                       |
| Python | `C:\Users\bangsun\AppData\Local\Programs\Python\Python311\python.exe` |
| .NET   | `C:\Program Files\dotnet`                                             |
