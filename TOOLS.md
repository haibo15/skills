# TOOLS.md - 本地工具配置

Skills 定义了工具的工作方式。这个文件用于记录你特有的配置——那些针对你个人环境的内容。

##记录内容

例如：

- 摄像头名称和位置
- SSH 主机和别名
- TTS 首选语音
- 音箱/房间名称
-设备昵称
-任何特定于环境的内容

## 示例

```markdown
### 摄像头

- living-room → 客厅，180° 广角
- front-door → 门口， motion-triggered

### SSH

- home-server →192.168.1.100, user: admin

### TTS

- 首选语音: "Nova" (温暖，略英式)
- 默认音箱: Kitchen HomePod
```

## 为什么分开？

Skills 是共享的。你的配置是你的。保持分开意味着更新 skills 时不会丢失你的基础设施，分享 skills 时不会泄露你的环境。

## 搜索配置

- **默认搜索**: tavily-search (Tavily API)
- **备用搜索**: MiniMax MCP (web_search - 网络搜索)
- 首先使用 Tavily进行网页搜索，当无法使用时再使用 MiniMax
- MiniMax MCP (web_search - 网络搜索) 调用命令：`mcporter call minimax.web_search`

## 图片理解

- 收到图片时，使用 **mcporter call minimax.understand_image** 服务进行解读
- 调用命令：`mcporter call minimax.understand_image image_source="图片路径" prompt="提示"`
- 示例：`mcporter call minimax.understand_image image_source="C:\test.jpg" prompt="描述图片"`
- 注意：这个API可能有敏感词检测，如果被拒可以尝试其他方式

## Tushare 金融数据

- **Skill**: tushare-finance (已安装)
- **Token**:xxx
- **环境变量**: TUSHARE_TOKEN
- **文档**: https://tushare.pro/document/2
- **用途**: 查询A股行情、财务报表、宏观经济数据

## 投资分析工具

### tushare-finance
- 查询股票行情、财务数据、行业信息
- 命令：`sessions_spawn` + tushare-finance skill

### qveris-official
- **用途**: 搜索投资相关工具、数据、权威来源
- **Skill**: qveris-official (已安装)
- **API Key**: QVERIS_API_KEY
- **使用场景**: 查不到的数据用 qveris 搜索

### 投资分析工作流
1. tushare 查行情/财务数据
2. qveris 搜索行业/公司信息
3.生成分析报告

### 多智能体投研（multi-agent-research）

**标准流程（2026-03-24 优化后，默认高质量）：**

```bash
# Step 1：生成骨架（Phase0 LLM填充已默认跳过）
python coordinator\coordinator.py --refresh-profile 002602

# Step 2：主会话用 MiniMax MCP 联网搜索，把结果写入档案
# （主会话 shell 调用 mcporter，100%成功）
mcporter call minimax.web_search query="<公司名> 2025年 业绩 营收 净利润"

# Step 3：把搜索结果手工写入档案文件
# 路径：skills/multi-agent-research/reports/<代码>_<公司名>/business_profile/<代码>_<公司名>.md

# Step 4：Phase1/2 读取高质量档案，生成完整研报
python coordinator\coordinator.py 002602
```

**说明：**
- coordinator.py 已默认跳过 Phase0 LLM 填充（`SKIP_PHASE0_LLM_FILL` 默认为 `"1"`）
- 原因：`subprocess.run(["mcporter", "call", ...])` 继承不到 MCP daemon 环境，LLM 填充质量差
- 解法：主会话 shell 直接调用 mcporter，搜索结果手工写入档案，再进 Phase1/2
- Phase1/2 分析师读取高质量档案，研报整体质量大幅提升

**环境变量说明：**
- `BUSINESS_PROFILE_FORCE_REFRESH=1`：强制重写骨架档案
- `SKIP_PHASE0_LLM_FILL=0`：恢复旧版（不推荐，质量差）

## 图片理解

- 收到图片时，使用 MiniMax MCP 的 understand_image 服务进行解读
- 调用命令：`mcporter call minimax.understand_image`

## wolai 日志同步

- **工作日志页面**: wQYRXYTeMGAUmSrVeMZiz7
- **其他内容页面**: kRT2Sb4gJmBKXxxEmBFDiM
- **同步命令**: `node D:\openclaw_workspace\skills\wolai\scripts\create-blocks.js <page_id> "内容"`

### wolai API 格式注意（重要！）
wolai API 格式与其他工具不同：
- ✅ 正确格式: `{type: 'text', content: '内容'}`
- ❌ 错误格式: `{type: 'text', text: {content: '内容'}}`

2026-03-06 修复：之前 create-blocks.js 使用了错误格式导致内容为空。

- **每日工作**: https://www.wolai.com/haibo15/wQYRXYTeMGAUmSrVeMZiz7
- **其他内容**: https://www.wolai.com/haibo15/kRT2Sb4gJmBKXxxEmBFDiM
- 每天总结同步到 wolai（格式：纯文本）

### 同步命令
```
node D:\openclaw_workspace\skills\wolai\scripts\create-blocks.js wQYRXYTeMGAUmSrVeMZiz7 "总结内容"
```

## API Keys (用户环境变量)

|变量名 |说明 |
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

**配置对应：**
| 配置文件 | 用途 | 邮箱 |
|----------|------|------|
| `.env` | 邦盛企业邮箱 | yuhb@bsfit.com.cn |
| `.env.163` |163邮箱 |4591475@163.com |

**切换配置：**
```powershell
# 切换到邦盛企业邮箱
Copy-Item .env .env.current

# 切换到163邮箱
Copy-Item .env.163 .env.current
```

## 飞书文件发送

- **中文文件名问题**：发送中文名称的文件会出现乱码，发送前需将文件名改为拼音形式
- **英文文件名**：直接发送即可，不需要重命名

##语音习惯

- 用户发语音 → 调用 **Voice Pipeline** → 用语音回复
- 用户发文字 → 用文字回复（除非特别指定用语音）
- 和海波说话必须用中文

## Voice Pipeline (2026-03-07 新建)

- **Skill**: `D:\openclaw_workspace\skills\voice-pipeline`
- **作用**:统一的语音处理管道，串接语音识别+回复生成+语音合成+飞书发送
- **触发**: 用户发送**语音**消息时使用
- **流程**:
1. 接收语音文件
2. faster-whisper识别语音→文字
3.生成回复文字
4. Edge-TTS 中文女声合成语音
5.发送飞书语音消息
- **使用场景**: 用户发语音 → 调用此 skill处理 →语音回复用户

##语言习惯

##语音功能 (2026-03-07)

###语音发送 (edge-tts)
- **Skill**: `D:\openclaw_workspace\skills\edge-tts`
- **安装**: 手动下载 zip 包，安装到 skills目录
- **依赖**: npm install (已安装 node-edge-tts)
- **用法**: 用户说"语音"关键词 → 我自动用语音回复

###语音识别 (faster-whisper)
- **Skill**: `D:\openclaw_workspace\skills\faster-whisper`
- **Python**: `C:\Users\bangsun\AppData\Local\Programs\Python\Python312\python.exe`
- **模型路径**: `C:\Users\bangsun\.cache\huggingface\models--Systran--faster-whisper-base\snapshots\ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66`
- **用法**: 用户发语音 → 用完整模型路径转文字 → 回复

### MiniMax TTS HD 方案 (已放弃 2026-03-23)
- Token Plan 的 TTS HD 额度有限（每日4000字符），edge-tts 免费无限制
- edge-tts 效果已足够好，保留 MiniMax TTS HD 脚本备用
- 备用脚本: `D:\openclaw_workspace\scripts\minimax-tts-hd.js`

###约定
- 用户发语音 → 我用语音回复
- 用户发文字 → 我用文字回复

### 飞书发语音
- edge-tts生成的 MP3 文件发送到飞书效果类似语音条（需手动播放）
- faster-whisper识别用户语音后自动回复

###方式一：内置 tts 工具（推荐）
直接说"语音"或"tts"关键词，我会自动用语音回复

###方式二：手动生成MP3
```bash
# 中文女声
node skills/edge-tts/scripts/tts-converter.js "内容" --voice zh-CN-XiaoxiaoNeural --output output.mp3

# 常用语音
zh-CN-XiaoxiaoNeural 中文女声
zh-CN-YunxiNeural 中文男声
en-US-AriaNeural 英文女声
en-US-GuyNeural 英文男声
```

###发送方式
生成MP3后发送到飞书（文件形式，播放效果和语音条类似）

- **家**: 浙江省杭州市余杭区 (120.031852,30.253222)
- **公司**: 浙江省杭州市西湖区 (120.116791,30.29027)

## 子代理调用规则

**重要**：子代理是独立运行环境，**所有需要环境变量的工具，调用时都必须传 env 参数**！

###需要 env 的工具
| 工具 | 环境变量 |
|------|----------|
| Tushare | TUSHARE_TOKEN |
| MiniMax MCP | MINIMAX_API_KEY |
| Tavily 搜索 | TAVILY_API_KEY |
| QVeris | QVERIS_API_KEY |
| Gemini | GEMINI_API_KEY |

### sessions_spawn 正确写法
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

## 知识星球 (zsxq)

- **Skill**: `D:\openclaw_workspace\skills\zsxq`
- **Token配置**: `skills/zsxq\.env` 文件中的 `ZSXQ_TOKEN`
- **获取token**: 登录知识星球网页版 → F12 → Application → Cookies → 找到 `zsxq_access_token`
- **用法**: 告诉我星球ID和想获取的内容即可

## 持仓同步 (portfolio-sync)

当你说"更新股票持仓"时，**默认按最终持仓模式处理**：

1.你直接告诉我**更新后的最终持仓**
2. 我先读取当前 `D:\openclaw_workspace\portfolio.md`
3. **只更新你明确提到的股票**
4. **没提到且没明确说清仓的股票，保持不动**
5. 再同步到：
 - `skills/xueqiu-summary/portfolio.json`（雪球大V汇总用）
 - `skills/stock-monitor/watchlist.json`（股票监控用）

**触发词**：
- "更新股票持仓"
- "同步持仓"
- "刷新持仓"

**推荐输入格式**：
- `更新股票持仓：华能国际3900股 成本7.008；小鹏汽车-W200股 成本63.831`
- `更新股票持仓：券商ETF40000股 成本1.11`
- `更新股票持仓：清仓 中概互联`

**规则**：
- `portfolio.md` 是总账，后续两个文件都从这里同步
- 成交明细模式不作为默认，因为还要推算成本，容易错
- 如果你没说某只股票清仓，我就**不动它**

---

添加任何对你有帮助的内容。这是你的速查表。

## 输出目录

- **通用输出目录**: `D:\openclaw_workspace\output`
- 生成的图片、音频等文件默认保存到此目录
- 文件名带时间戳避免覆盖
