# 快速参考 | Quick Reference

## 环境配置

| Token | 说明 | 获取方式 |
|-------|------|---------|
| `TUSHARE_TOKEN` | 财务/行情/估值（≥2000分支持 forecast） | [tushare.pro](https://tushare.pro) |
| `TAVILY_API_KEY` | 新闻聚合 | [tavily.com](https://tavily.com) |
| `XQ_A_TOKEN` | 雪球 Cookie（情绪/新闻） | 登录 xueqiu.com → F12 → Application → Cookies → 复制 `xq_a_token` |

### 可选环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `FORCE_SERIAL` | — | `true` 时全串行 |
| `TAVILY_POST_429_COOLDOWN_SEC` | 5 | Tavily 429 后冷却秒数 |
| `AGENT_RETRY_BACKOFF_BASE_SEC` | 1.0 | 重试退避基数 |
| `BUSINESS_PROFILE_FORCE_REFRESH` | — | `1`/`true` 时 Phase0 **强制重新生成**业务档案（覆盖磁盘）；不设则默认复用已有档案 |

---

## 工作流概览（Coordinator）

| 阶段 | 内容 |
|------|------|
| **Phase 0** | **公司研究员**：拉 Tushare 基础数据 → 生成/复用「公司业务档案」Markdown，写入 `reports/<代码>_<简称>/business_profile/` |
| Phase 1 | 基本面 → 技术 / 情绪（可并行）→ 新闻（串行）；各分析师可读取 Phase0 档案做业务关联分析 |
| Phase 2 | 多头 / 空头 → 风控 → 组合 |
| Phase 3 | 生成研报 Markdown，模板中含「公司业务档案」章节 |

**公司业务档案**：说明公司做什么、怎么赚钱、风险与催化（骨架由 Python 生成，深度分析可由子 Agent/人工补全）。默认**不覆盖**已有档案；隔久需按最新主营重拉骨架时使用：

```bash
python coordinator/coordinator.py --refresh-profile 002602
# 或简写 --refresh-bp；等价于设置 BUSINESS_PROFILE_FORCE_REFRESH=1
```

详细角色说明、搜索与写作规范见 **`agents/company_researcher/SKILL.md`**。

---

## 数据来源

| 数据 | 来源 | 接口/方式 |
|------|------|---------|
| 财务/行情/估值 | Tushare Pro | `income` / `fina_indicator` / `daily_basic` |
| 情绪/舆情 | 雪球 | `xueqiu_search.js`（Node.js，100帖/次）|
| 新闻聚合 | Tavily | `/search` API |
| 业绩预告 | Tushare Pro | `forecast`（需≥2000积分）|

---

## 并发调度与 MiniMax 高峰

| 条件 | 并发数 |
|------|--------|
| `FORCE_SERIAL=true` | 1 |
| 其他 | 2 |

**工作日北京时间 15:00–17:30**：任务在启动时**中止**，返回结果含 **`user_message`**（请当作用户可见回复；多智能体与 MiniMax 单路策略冲突）。调试/自动化可设 `SKIP_MINIMAX_PEAK_GATE=1`。

---

## 研报与业务档案落盘路径

**研报（Phase3）：**

```
reports/<SH/SZ代码>_<名称>/reports/<SH/SZ代码>_YYYYMMDD_HHMM.md
```

示例：`reports/SZ002602_世纪华通/reports/SZ002602_20260321_2315.md`

**公司业务档案（Phase0，与该公司研报同目录层级）：**

```
reports/<SH/SZ代码>_<名称>/business_profile/<规范化代码>_<公司名>.md
```

示例：`reports/SZ002602_世纪华通/business_profile/SZ002602_世纪华通.md`

---

## 评分公式

```
综合分 = 基本面×25% + 技术×20% + 情绪×15% + 新闻×15%
       + 多头×12.5% + (100−空头)×12.5%
```

---

## 常见问题

**Q: 基本面失败是什么原因？**
A: Tushare Token 无效、积分不足、或股票代码错误。检查日志中的 `fundamental` 报错信息。

**Q: 情绪/新闻数据为空？**
A: 检查 `XQ_A_TOKEN` 是否有效；Tavily 429 则自动冷却后重试。

**Q: 改完代码不生效？**
A: 清理缓存：`Get-ChildItem -Path "multi-agent-research" -Recurse -Include "__pycache__" | Remove-Item -Recurse -Force`

**Q: 如何查看历史研报？**
A: `reports/index.md` 是研报索引，或直接浏览 `reports/` 目录下各股票文件夹。

**Q: 公司业务档案存在哪？会一直覆盖吗？**
A: 在 `reports/<代码>_<简称>/business_profile/` 下。默认**不覆盖**已有文件；需重拉骨架时用 `--refresh-profile` 或 `BUSINESS_PROFILE_FORCE_REFRESH=1`。详见 `agents/company_researcher/SKILL.md`。
