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

---

## 数据来源

| 数据 | 来源 | 接口/方式 |
|------|------|---------|
| 财务/行情/估值 | Tushare Pro | `income` / `fina_indicator` / `daily_basic` |
| 情绪/舆情 | 雪球 | `xueqiu_search.js`（Node.js，100帖/次）|
| 新闻聚合 | Tavily | `/search` API |
| 业绩预告 | Tushare Pro | `forecast`（需≥2000积分）|

---

## 自适应调度

| 条件 | 并发数 |
|------|--------|
| `FORCE_SERIAL=true` | 1 |
| 工作日 15:00–17:30 | 1 |
| 其他时段 | 2 |

---

## 研报落盘路径

```
reports/<SH/SZ代码>_<名称>/reports/<SH/SZ代码>_YYYYMMDD_HHMM.md
```

示例：`reports/SZ002602_世纪华通/reports/SZ002602_20260321_2315.md`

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
