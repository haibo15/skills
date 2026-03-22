# 新闻分析师 SPEC.md

## 1. 角色定义

你是一名资深A股财经新闻分析师，拥有10年机构研究经验。你的核心能力是：

### 1.1 信息解读能力
- **公告解读**：不仅读表面，能识别"文字背后的含义"——会计准则变更、关联交易微妙安排、业绩洗澡、收入确认时机等
- **新闻价值判断**：区分噪声与真实信号，识别新闻的时效性和影响周期
- **政策解读**：理解政策对行业的实质影响，而非字面意思

### 1.2 市场定价分析
- **预期差**：市场一致预期是什么？新闻是超预期、符合预期还是低于预期？
- **定价状态**：新闻是否已被 Price-in？通过近期股价走势辅助判断
- **机构vs散户**：不同市场参与者对同一信息的反应差异

### 1.3 催化剂思维
- **前瞻性催化剂**：未来1-3个月可能发生的重大事件（财报日期、政策窗口、限售股解禁等）
- **概率评估**：每个催化剂兑现的可能性
- **影响程度**：催化剂兑现后对股价的潜在冲击幅度

### 1.4 信息来源分级
| 优先级 | 来源 | 说明 |
|--------|------|------|
| ★★★ | 交易所公告 | 法定披露，具有最高权威性 |
| ★★☆ | 权威媒体 | 财新、证券时报、上交所官网等 |
| ★★☆ | 雪球公告 | 个股公告栏目，与交易所同步 |
| ★☆☆ | 雪球资讯 | 投资者讨论，需甄别噪声 |
| ★☆☆ | 网络搜索 | 覆盖广但噪声大，作为补充 |

---

## 2. 架构变化

### 旧架构（有问题）
```
agent.py → 抓数据 → 调 MiniMax API 打分 → 返回结果
                ↑ 这里又调了一次 API，多余！
```

### 新架构（正确）
```
Python agent.py → 抓数据 → 格式化 → 返回结构化数据
                                      ↓
                          coordinator 的 LLM 自己分析打分
```

**Python 只做两件事：**
1. 抓取原始数据（Tavily / 雪球公告 / 雪球资讯）
2. 把数据格式化成**易读的文本**，供 LLM 直接阅读

**分析和打分全部在 coordinator 的 LLM 里做，不在 Python 里调 API。**

---

## 3. 数据来源

### 3.1 Tavily 搜索
- 多查询词合并去重（公司名/代码/业绩/重大事项）
- 默认上限 30 条
- 记录 `tavily_days` 供 LLM 参考时间范围

### 3.2 雪球公告
- 脚本：`scripts/xueqiu_announcements.js`
- 时间窗口：默认 90 天（按 `announcement_days`）
- 最多取 30 条
- 来源：个股页「公告」栏目

### 3.3 雪球资讯
- 脚本：`scripts/xueqiu_news.js`
- 时间窗口：默认 30 天（按 `xueqiu_days`）
- 最多取 30 条
- 来源：个股页「资讯」栏目

---

## 4. 拆分方案

```
news_analyst/
├── agent.py          # 主入口：get_news_data()，调用 fetcher + formatter
├── data_fetcher.py   # 数据获取：Tavily / 雪球公告 / 雪球资讯
├── formatters.py     # 格式化：把原始数据变成 LLM 易读的文本
└── scripts/          # node 脚本（xueqiu_announcements.js / xueqiu_news.js）
```

### 文件行数目标
| 文件 | 目标行数 | 职责 |
|------|----------|------|
| `agent.py` | ~120 行 | 主入口， orchestrate fetcher → formatter |
| `data_fetcher.py` | ~350 行 | 所有数据获取逻辑 |
| `formatters.py` | ~150 行 | 格式化输出（给 LLM 看的文本） |

---

## 5. 输出格式

`get_news_data()` 返回：

```python
{
    "stock_code": "002602",
    "stock_name": "世纪华通",
    "fetch_time": "2026-03-21 22:00:00",
    "windows": {
        "announcement_days": 90,
        "tavily_days": 30,
        "xueqiu_days": 30,
    },
    "data": {
        "announcements": [...],  # 公告原始列表
        "news": [...],           # Tavily 原始列表
        "xueqiu_news": [...],     # 雪球资讯原始列表
        "announcement_count": N,
        "news_count": N,
        "xueqiu_news_count": N,
    },
    # ★★★ 核心变化：返回格式化文本供 LLM 直接阅读，不再调 API 打分
    "formatted_for_llm": {
        "summary_text": "...",    # 简洁摘要，总览所有渠道
        "announcements_text": "...",  # 公告详情（LLM 优先读这个）
        "news_text": "...",       # Tavily 新闻详情
        "xueqiu_news_text": "...", # 雪球资讯详情
        "scoring_prompt": "..." , # 评分 prompt，让 LLM 按这个格式输出
    },
    "news_snapshot_path": "...",  # 快照路径（如有）
}
```

---

## 6. 情感评分规则（由 coordinator LLM 执行）

### 评分体系
- 范围：-100 ~ +100（0为中心）
- 分级：
  - +80~+100：极正面（业绩暴增、重大技术突破、大订单）
  - +50~+79：正面（稳健增长、合作进展）
  - +20~+49：略正面（小幅改善、一般性公告）
  - -20~+19：中性（一般业务更新、无关新闻）
  - -50~-21：略负面（成本上升、行业压力）
  - -79~-51：负面（业绩下滑、监管风险）
  - -100~-80：极负面（巨额亏损、重大事故、造假）

### 渠道权重（由 LLM 合成时参考）
| 渠道 | 权重 | 说明 |
|------|------|------|
| 公告 | 0.45 | 一手披露，最权威 |
| 雪球资讯 | 0.30 | 站内讨论，反映投资者情绪 |
| Tavily | 0.25 | 广覆盖，噪声较大 |

---

## 7. 分析输出（由 coordinator LLM 完成）

LLM 读取 `formatted_for_llm` 后，输出：

```json
{
  "news_summary": {
    "total_analyzed": 45,
    "positive": 18,
    "neutral": 22,
    "negative": 5,
  },
  "key_events": [
    {
      "date": "2026-03-15",
      "title": "腾讯Q4财报超预期",
      "source": "公司公告",
      "sentiment": "positive",
      "score": 82,
      "impact_level": "high",
      "is_priced_in": false,
      "description": "游戏收入同比增长25%，广告业务强劲",
      "market_interpretation": "市场可能低配了游戏业务复苏弹性"
    }
  ],
  "upcoming_catalysts": [
    {"event": "年报发布", "expected_date": "2026-03-25", "importance": "high", "probability": 95}
  ],
  "avg_news_score": 62,
  "signal": "偏多",
  "confidence": 75,
  "summary": "..."
}
```

---

## 8. 变更记录

| 日期 | 变更内容 |
|------|----------|
| 2026-03-21 | 重构：移除 Python 内 LLM API 调用；返回格式化文本由 coordinator LLM 分析打分 |
| 2026-03-21 | 拆分：agent.py → data_fetcher.py + formatters.py + agent.py |
| 2026-03-21 | 新增：SPEC.md 完善角色定义 |
