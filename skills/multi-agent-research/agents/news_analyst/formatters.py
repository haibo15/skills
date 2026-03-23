"""
formatters.py — 格式化输出
==========================
职责：将原始数据格式化为 LLM 易读的文本，供 coordinator 直接分析
"""

import re
from typing import Any, Dict, List, Optional

# 重组/借壳/资产置换 等关键词
RESTRUCTURING_KEYWORDS = [
    "借壳", "重组", "资产重组", "换股吸收合并", "换股合并",
    "重大资产重组", "资产置换", "股权置换", "并购", "收购",
    "被收购", "控制权变更", "实控人变更", "定增收购",
    "发行股份购买资产", "资产注入", "业务转型", "双主业",
    "回归A股", "重新上市", "分拆上市"
]


def detect_restructuring(announcements: List[dict], news: List[dict]) -> dict:
    """
    检测是否存在重组/借壳/资产置换 等重大事项信号。
    
    Returns:
        {
            "has_restructuring": bool,
            "restructuring_type": str,  # 如"借壳上市"、"换股合并"等
            "summary": str,              # 简要描述
            "evidence": [str],           # 证据标题列表
        }
    """
    all_items = []
    
    # 收集公告和新闻的标题
    for item in (announcements or []):
        title = item.get('title', '') or ''
        snippet = item.get('snippet', '') or ''
        all_items.append({'title': title, 'source': '公告', 'date': item.get('ann_date') or item.get('date')})
    
    for item in (news or []):
        title = item.get('title', '') or ''
        snippet = item.get('snippet', '') or ''
        all_items.append({'title': title, 'source': '新闻', 'date': item.get('date')})
    
    # 检测关键词
    matched = []
    for item in all_items:
        text = item['title'] + ' ' + (item.get('snippet') or '')
        for kw in RESTRUCTURING_KEYWORDS:
            if kw in text:
                matched.append({
                    'keyword': kw,
                    'title': item['title'][:80],
                    'source': item['source'],
                    'date': item.get('date') or item.get('ann_date')
                })
                break  # 一个条目只记一次
    
    if not matched:
        return {
            "has_restructuring": False,
            "restructuring_type": None,
            "summary": None,
            "evidence": []
        }
    
    # 去重+按日期排序
    seen = set()
    unique = []
    for m in matched:
        key = m['title']
        if key not in seen:
            seen.add(key)
            unique.append(m)
    
    # 推断重组类型
    types = [m['keyword'] for m in unique]
    primary_type = types[0] if types else "重大资产重组"
    
    # 生成描述
    dates = [m['date'] for m in unique if m['date']]
    date_str = f"（最近: {dates[0]}）" if dates else ""
    
    summary = f"⚠️ 检测到{primary_type}相关公告/新闻 {len(unique)} 条{dates}，历史基本面数据可能失真，请务必核实！"
    
    return {
        "has_restructuring": True,
        "restructuring_type": primary_type,
        "summary": summary,
        "evidence": [f"[{m['source']}][{m['date'] or '?'}] {m['title']}" for m in unique[:5]]
    }


def _fmt_date(d: Any) -> str:
    """统一日期格式化"""
    if not d:
        return '未知日期'
    s = str(d)
    # yyyy-mm-dd 或 yyyymmdd
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) >= 10:
        return s[:10]
    return s


def _truncate(text: str, n: int = 300) -> str:
    """截断文本，超长加省略号"""
    if not text:
        return ''
    t = re.sub(r'\s+', ' ', str(text)).strip()
    return t[:n] + ('…' if len(t) > n else '')


# ---------------------------------------------------------------------------
# 三大渠道的格式化器
# ---------------------------------------------------------------------------

def format_announcements(announcements: List[dict]) -> str:
    """
    格式化公告列表为易读文本
    公告权重最高（0.45），LLM 应优先阅读
    """
    if not announcements:
        return "【暂无公告】"

    lines = ["【公司公告】（权重最高，影响最直接）", ""]
    for i, ann in enumerate(announcements, 1):
        title = (ann.get('title') or '').strip() or '（无标题）'
        date = _fmt_date(ann.get('ann_date'))
        url = (ann.get('url') or '').strip()
        lines.append(f"{i}. [{date}] {title}")
        if url:
            lines.append(f"   🔗 {url[:80]}")
        lines.append("")
    return "\n".join(lines)


def format_tavily_news(news: List[dict]) -> str:
    """
    格式化 Tavily 搜索结果
    覆盖最广，但噪声较大（权重 0.25）
    """
    if not news:
        return "【暂无网络新闻】"

    # 过滤 error 项
    valid = [n for n in news if isinstance(n, dict) and 'error' not in n]
    if not valid:
        return "【暂无网络新闻】"

    lines = ["【网络新闻搜索】（覆盖广，参考权重0.25）", ""]
    for i, item in enumerate(valid, 1):
        title = (item.get('title') or '').strip() or '（无标题）'
        content = _truncate(item.get('content') or '', 300)
        date = _fmt_date(item.get('published_date'))
        url = (item.get('url') or '').strip()

        lines.append(f"{i}. [{date}] {title}")
        if content:
            lines.append(f"   {content}")
        if url:
            lines.append(f"   🔗 {url[:80]}")
        lines.append("")
    return "\n".join(lines)


def format_xueqiu_news(xueqiu_news: List[dict]) -> str:
    """
    格式化雪球资讯列表
    反映投资者情绪和市场讨论（权重 0.30）
    """
    if not xueqiu_news:
        return "【暂无雪球资讯】"

    lines = ["【雪球资讯】（反映投资者情绪，权重0.30）", ""]
    for i, item in enumerate(xueqiu_news, 1):
        title = (item.get('title') or '').strip() or '（无标题）'
        text = _truncate(item.get('text') or item.get('content') or '', 300)
        # 尝试从 created_at_ms 解析时间
        ms = item.get('created_at_ms') or 0
        time_str = _fmt_date(item.get('time', ''))
        if ms and not item.get('time'):
            try:
                from datetime import datetime
                from zoneinfo import ZoneInfo
                dt = datetime.fromtimestamp(float(ms) / 1000.0, tz=ZoneInfo('Asia/Shanghai'))
                time_str = dt.strftime('%Y-%m-%d')
            except Exception:
                pass
        url = (item.get('url') or '').strip()

        lines.append(f"{i}. [{time_str}] {title}")
        if text:
            lines.append(f"   {text}")
        if url:
            lines.append(f"   🔗 {url[:80]}")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 汇总格式化
# ---------------------------------------------------------------------------

def build_scoring_prompt(stock_name: str, business_profile_md: str = "") -> str:
    """
    构建评分 prompt，供 LLM 按指定格式输出分析结果
    """
    bp_block = ""
    if business_profile_md and business_profile_md.strip():
        bp_block = """

【公司业务档案（Phase0，用于判断新闻与主业/催化的关联度）】
请逐条对照下列档案，判断事件对公司主营业务是「直接相关 / 间接 / 无关」，并评估催化强度（1-10）。
（档案可能为骨架，仍以公告原文为准。）
---
""" + business_profile_md.strip()[:8000] + "\n---\n"

    return f"""你是一名资深A股财经新闻分析师，请对以下「{{stock_name}}」的新闻和公告进行分析打分。
{bp_block}
【评分体系】
- 范围：-100 ~ +100（0为中心）
- 分级：
  - +80~+100：极正面（业绩暴增、重大技术突破、大订单）
  - +50~+79：正面（稳健增长、合作进展）
  - +20~+49：略正面（小幅改善、一般性公告）
  - -20~+19：中性（一般业务更新、无关新闻）
  - -50~-21：略负面（成本上升、行业压力）
  - -79~-51：负面（业绩下滑、监管风险）
  - -100~-80：极负面（巨额亏损、重大事故、造假）

【分析维度】
1. 识别重大事件（业绩、政策、高管、突发）
2. 判断情感倾向和强度
3. 评估对股价的潜在影响
4. 判断是否已被市场充分定价
5. 识别未来1-3个月的潜在催化剂

【渠道权重】（合成总分时参考）
- 公告：0.45（最高权重，一手披露）
- 雪球资讯：0.30（反映市场情绪）
- Tavily 网络搜索：0.25（覆盖广但噪声大）

【输出格式】（严格JSON，不要有其他内容）
{{
  "news_summary": {{
    "total_analyzed": 总条数,
    "positive": 正向条数,
    "neutral": 中性条数,
    "negative": 负向条数
  }},
  "key_events": [
    {{
      "date": "2026-03-15",
      "title": "事件标题",
      "source": "公告/雪球资讯/网络新闻",
      "sentiment": "positive/negative/neutral",
      "score": 82,
      "impact_level": "high/medium/low",
      "is_priced_in": false,
      "description": "事件描述",
      "market_interpretation": "市场可能如何解读"
    }}
  ],
  "upcoming_catalysts": [
    {{"event": "催化剂事件", "expected_date": "2026-04月", "importance": "high/medium/low", "probability": 80}}
  ],
  "avg_news_score": 62,
  "signal": "偏多/中性/偏空",
  "confidence": 75,
  "summary": "综合评述，2-3句话说明核心判断"
}}"""


def format_news_for_llm(
    announcements: List[dict],
    news: List[dict],
    xueqiu_news: List[dict],
    stock_name: str,
    business_profile_md: str = "",
) -> dict:
    """
    核心函数：将三类原始数据格式化为 LLM 易读的文本

    返回：
    {
        "summary_text": "...",        # 简洁总览
        "announcements_text": "...",  # 公告详情（权重最高）
        "news_text": "...",           # Tavily 新闻
        "xueqiu_news_text": "...",    # 雪球资讯
        "scoring_prompt": "...",       # 评分 prompt
        "business_profile_section": "...",  # 公司业务档案（如有）
    }
    """
    ann_count = len(announcements) if announcements else 0
    news_count = len([n for n in news if isinstance(n, dict) and 'error' not in n]) if news else 0
    xq_count = len(xueqiu_news) if xueqiu_news else 0

    bp_section = ""
    if business_profile_md and business_profile_md.strip():
        bp_section = (
            "【公司业务档案 Phase0】\n"
            "用于判断新闻/公告与主业、催化、风险敞口的关联；分析时请引用「直接/间接/无关」。\n"
            "---\n"
            + business_profile_md.strip()[:8000]
            + "\n---\n"
        )

    # 总览文字
    summary_lines = [
        f"📊 {stock_name} 新闻概览",
        f"- 公司公告：{ann_count} 条",
        f"- 网络新闻：{news_count} 条",
        f"- 雪球资讯：{xq_count} 条",
    ]
    if bp_section:
        summary_lines.append("")
        summary_lines.append("✅ 已加载公司业务档案（见下方 business_profile_section / 附录）")
    summary_lines.extend([
        "",
        "（详细数据见下方各渠道内容，请按权重优先阅读）",
    ])
    summary_text = "\n".join(summary_lines)
    if bp_section:
        summary_text = bp_section + "\n" + summary_text

    # 各渠道详情
    announcements_text = format_announcements(announcements or [])
    news_text = format_tavily_news(news or [])
    xueqiu_news_text = format_xueqiu_news(xueqiu_news or [])

    # 评分 prompt（动态注入股票名称 + 可选业务档案）
    scoring_prompt = build_scoring_prompt(stock_name, business_profile_md)
    
    # 重组/借壳检测
    restructuring_info = detect_restructuring(announcements, news)

    return {
        "summary_text": summary_text,
        "announcements_text": announcements_text,
        "news_text": news_text,
        "xueqiu_news_text": xueqiu_news_text,
        "scoring_prompt": scoring_prompt,
        "business_profile_section": bp_section,
        "counts": {
            "announcements": ann_count,
            "news": news_count,
            "xueqiu_news": xq_count,
        },
        "restructuring": restructuring_info,
    }
