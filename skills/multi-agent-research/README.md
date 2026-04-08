# 快速参考 | Quick Reference

## 环境配置

| Token | 说明 | 获取方式 |
|-------|------|---------|
| `TUSHARE_TOKEN` | 财务/行情/估值（≥2000分支持 forecast） | [tushare.pro](https://tushare.pro) |
| `TAVILY_API_KEY` | 新闻聚合（Phase1 新闻/情绪分析用） | [tavily.com](https://tavily.com) |
| `XQ_A_TOKEN` | 雪球 Cookie（情绪/新闻） | 登录 xueqiu.com → F12 → Application → Cookies → 复制 `xq_a_token` |
| MiniMax MCP | **Phase0 高质量档案搜索**（主会话调用，不依赖 subprocess） | `mcporter call minimax.web_search` |

### 可选环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `FORCE_SERIAL` | — | `true` 时全串行 |
| `TAVILY_POST_429_COOLDOWN_SEC` | 5 | Tavily 429 后冷却秒数 |
| `AGENT_RETRY_BACKOFF_BASE_SEC` | 1.0 | 重试退避基数 |
| `BUSINESS_PROFILE_FORCE_REFRESH` | — | `1`/`true` 时 Phase0 **强制重新生成**骨架档案（覆盖磁盘） |
| `SKIP_PHASE0_LLM_FILL` | `"1"` | Phase0 LLM 填充是否跳过（默认跳过，主会话手动注入） |
| `HK_STOCK_NAME` | — | **港股脚本** `hk_research.py`：仅输入代码时可作为证券简称 |
| `MCPORTER_CMD` | — | **港股脚本**：`mcporter` 可执行文件路径（亦可依赖 PATH / npm 全局） |

---

## 港股分析（`coordinator/hk_research.py`）

与 A 股 **`coordinator.py` 分离**：`hk_daily` 技术面 + 联网拼基本面/新闻/情绪（MiniMax `minimax.web_search` via **mcporter**），**不因基本面缺失终止**。证券简称：`--name` / `中文名(代码)` / `HK_STOCK_NAME` → Tushare `hk_basic`（可选权限）→ 联网推断。

```bash
cd D:\openclaw_workspace\skills\multi-agent-research
python coordinator/hk_research.py 09868
python coordinator/hk_research.py --no-search 09868
python coordinator/hk_research.py --name "小鹏汽车-W" 09868
```

说明与架构对比见 **`coordinator/SKILL.md`**、**`coordinator/SPEC.md`** §7。

---

## 工作流概览（Coordinator）

| 阶段 | 内容 |
|------|------|
| **Phase 0** | Tushare 基础数据 → 生成骨架档案 → **主会话 MiniMax MCP 联网注入高质量数据** |
| Phase 1 | 基本面 → 技术 / 情绪（可并行）→ 新闻（串行） |
| Phase 2 | 多头 / 空头 → 风控 → 组合 |
| Phase 3 | 生成研报 Markdown，模板中含「公司业务档案」章节 |

---

## Phase0 高质量档案流程（推荐标准流程）

由于 Python subprocess 无法继承 MCP daemon 环境，`phase0.py` 内调用 `mcporter` 会失败，Phase0 LLM 联网填充**默认跳过**。

```
Step 1: python coordinator.py --refresh-profile <code>
        → 生成骨架档案（0.2s，不浪费 token）

Step 2: 主会话 mcporter call minimax.web_search query="<公司名> 2025年 业绩 营收 净利润"
        → 主会话 shell 100% 成功

Step 3: 手工将搜索结果写入档案文件
        → reports/<code>_<name>/business_profile/<code>_<name>.md

Step 4: python coordinator.py <code>
        → Phase1/2 读取高质量档案，生成完整研报
```

详细角色说明见 **`agents/company_researcher/SKILL.md`**。

---

## 数据来源

| 数据 | 来源 | 接口/方式 |
|------|------|---------|
| 财务/行情/估值 | Tushare Pro | `income` / `fina_indicator` / `daily_basic` |
| 情绪/舆情 | 雪球 | `xueqiu_search.js`（Node.js，最多 3 页×20 帖/次）|
| 新闻聚合 | MiniMax MCP | Phase0 档案搜索 + Phase1 新闻/情绪分析（主）；Tavily 备用 |
| Phase0 档案搜索 | MiniMax MCP | `mcporter call minimax.web_search`（主会话调用）|
| 业绩预告 | Tushare Pro | `forecast`（需≥2000积分）|

---

## 并发调度与 MiniMax 高峰

| 条件 | 并发数 |
|------|--------|
| `FORCE_SERIAL=true` | 1 |
| 其他 | 2 |

**工作日北京时间 15:00–17:30**：任务在启动时**中止**，返回结果含 **`user_message`**（请当作用户可见回复）。调试/自动化可设 `SKIP_MINIMAX_PEAK_GATE=1`。

---

## 研报与业务档案落盘路径

**研报（Phase3）：**
```
reports/<SH/SZ代码>_<名称>/reports/<SH/SZ代码>_YYYYMMDD_HHMM.md
```
示例：`reports/SZ002602_世纪华通/reports/SZ002602_20260324_1420.md`

**公司业务档案（Phase0）：**
```
reports/<SH/SZ代码>_<名称>/business_profile/<代码>_<公司名>.md
```
示例：`reports/SZ002602_世纪华通/business_profile/SZ002602_世纪华通.md`

---

## 目录结构（2026-03-24 重构）

```
multi-agent-research/
├── agents/
│   ├── company_researcher/   # Phase0
│   ├── fundamental_analyst/  # Phase1
│   ├── technical_analyst/     # Phase1
│   ├── sentiment_analyst/     # Phase1
│   ├── news_analyst/          # Phase1
│   ├── bullish_researcher/    # Phase2
│   ├── bearish_researcher/    # Phase2
│   ├── risk_manager/          # Phase2
│   ├── portfolio_manager/     # Phase2
│   └── shared/               # 共享工具
├── coordinator/              # 协调器
│   ├── coordinator.py         # 主入口（A 股，~175行）
│   ├── hk_research.py        # 港股独立入口
│   ├── phase0.py             # Phase0（~303行）
│   ├── phase1.py             # Phase1（~161行）
│   ├── phase2.py             # Phase2（~170行）
│   ├── file_ops.py
│   ├── logging_utils.py
│   ├── quote_fallback.py
│   └── retry_policy.py
├── report_generator/
└── reports/
    └── [股票代码_名称]/
        ├── business_profile/  # 公司业务档案
        └── reports/          # 研报
```

---

## 评分公式

```
综合分 = 基本面×25% + 技术×20% + 情绪×15% + 新闻×15%
       + 多头×12.5% + (100−空头)×12.5%
```

---

## 常见问题

**Q: Phase0 LLM 填充为什么不生效？**
A: Python subprocess 无法继承 MCP daemon 环境，`mcporter call minimax.web_search` 会失败。解法：主会话手动联网注入高质量数据（见上方「Phase0 高质量档案流程」）。

**Q: 基本面失败是什么原因？**
A: Tushare Token 无效、积分不足、或股票代码错误。检查日志中的 `fundamental` 报错信息。

**Q: 情绪/新闻数据为空？**
A: 检查 `XQ_A_TOKEN` 是否有效；MiniMax MCP 失败后降级到 Tavily；Tavily 429 则自动冷却后重试。

**Q: 改完代码不生效？**
A: 清理缓存：`Get-ChildItem -Path "multi-agent-research" -Recurse -Include "__pycache__" | Remove-Item -Recurse -Force`

**Q: 如何查看历史研报？**
A: `reports/reports_index.json` 供索引页 `reports/index.html` 使用（本地起 `scripts/serve_reports.py` 后打开）；亦可直接浏览 `reports/` 下各股票文件夹。历史迁移可用 `scripts/build_reports_index_from_index_md.py` 从 `index.md` 导入。

**Q: 公司业务档案存在哪？会一直覆盖吗？**
A: 在 `reports/<代码>_<简称>/business_profile/` 下。默认**不覆盖**已有文件；需重拉骨架时用 `--refresh-profile`。

---

## 变更记录

| 日期 | 变更 |
|------|------|
| 2026-03-20 | 初始版本，支持 Phase0→Phase1→Phase2→Phase3 |
| 2026-03-20 | 自适应调度 + Tavily 429 冷却 |
| 2026-03-24 | coordinator 拆分为 phase0/phase1/phase2 三个模块 |
| 2026-03-24 | Phase0 LLM 填充默认跳过；主会话 MiniMax MCP 搜索注入高质量档案 |
| 2026-03-29 | batch_runner 新增三种批量输入模式（直接指定/挑选N只/全量pending）；coordinator Phase3 自动同步 manifest |
| 2026-04-08 | 新增港股脚本 `coordinator/hk_research.py`；文档同步 |

---

## 批量调度（batch_runner.py）

```bash
cd D:\openclaw_workspace\skills\multi-agent-research

# 模式A：直接指定代码列表（逗号分隔）
python batch_runner.py --codes 600519,000858,300750

# 模式B：从某板块 manifest 挑选 N 只未完成的股票
python batch_runner.py --pick 50 --manifest 创业板

# 模式C：把某板块 manifest 中所有未完成的全部跑完
python batch_runner.py --manifest 科创板 --all-incomplete

# 标准全量跑（窗口 22:00-09:00）
python batch_runner.py --all

# 查看进度
python batch_runner.py --status

# 重试失败的股票
python batch_runner.py --retry-failed
```

**支持的板块（`--manifest`）：** 沪市主板 / 深市主板 / 科创板 / 创业板 / 北交所

**说明：**
- `coordinator.py` 只能传**单个股票代码**（传多个会出错）
- Phase3 研报生成后自动同步更新对应板块的 `batch_manifest_*.json`
