"""
sentiment_scorer.py — 文本情感分析
===================================
基于关键词的文本情感打分算法，供 sentiment_analyst 和 news_analyst 共用。

【原则】
- 正面词命中 → 80分；负面词命中 → 20分
- 关键词越多，置信度越高
- 情绪温度：0-100，50为中性
"""

from typing import List, Dict, Any

# ─────────────────────────────────────────
# 情感分析关键词库
# ─────────────────────────────────────────
POSITIVE_WORDS = [
    '增长', '盈利', '突破', '利好', '超预期', '创新高', '扩张', '合作',
    '订单', '获批', '增持', '买入', '看好', '低估', '价值', '业绩',
    '提升', '改善', '加速', '景气', '拐点', '布局', '龙头', '份额'
]
NEGATIVE_WORDS = [
    '亏损', '下降', '下跌', '利空', '不及预期', '诉讼', '处罚',
    '减持', '预警', '下滑', '风险', '破产', 'ST', '*ST', '退市',
    '业绩变脸', '商誉减值', '债务风险', '资金紧张', '竞争加剧',
    '需求下滑', '价格战', '产能过剩', '库存积压', '出口受阻'
]
NEUTRAL_WORDS = [
    '维持', '平稳', '符合预期', '公告', '会议', '投资者', '市场'
]


def analyze_text_sentiment(text: str) -> Dict[str, Any]:
    """
    对一段文本进行情感分析，返回 dict。
    score: 0-100，50为中性
    """
    pos_count = sum(1 for w in POSITIVE_WORDS if w in text)
    neg_count = sum(1 for w in NEGATIVE_WORDS if w in text)
    neu_count = sum(1 for w in NEUTRAL_WORDS if w in text)

    total = pos_count + neg_count
    if total == 0:
        return {'score': 50, 'pos': 0, 'neg': 0, 'label': 'neutral'}

    raw_score = (pos_count * 80 + neg_count * 20) / total
    intensity = min(1.0, total / 3)
    score = 50 + (raw_score - 50) * intensity

    if pos_count > neg_count * 2:
        label = 'positive'
    elif neg_count > pos_count * 2:
        label = 'negative'
    else:
        label = 'neutral'

    return {
        'score': round(score, 1),
        'pos': pos_count,
        'neg': neg_count,
        'label': label
    }


def aggregate_sentiment(items: List[dict]) -> Dict[str, Any]:
    """
    对一批文本（title + content/text）汇总情感分析。
    返回情绪温度 (0-100) 和详细统计。
    """
    scores = []
    pos_total = 0
    neg_total = 0
    neu_total = 0

    for item in items:
        text = item.get('title', '') + ' ' + item.get('text', item.get('content', ''))
        result = analyze_text_sentiment(text)
        scores.append(result['score'])
        if result['label'] == 'positive':
            pos_total += 1
        elif result['label'] == 'negative':
            neg_total += 1
        else:
            neu_total += 1

    total = len(scores)
    if total == 0:
        return {
            'sentiment_temperature': 50,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'avg_score': 50,
            'signal': '无法评估'
        }

    avg_score = round(sum(scores) / total, 1)

    if avg_score >= 70:
        signal = '偏多'
    elif avg_score >= 60:
        signal = '略偏多'
    elif avg_score >= 45:
        signal = '中性'
    elif avg_score >= 30:
        signal = '略偏空'
    else:
        signal = '偏空'

    return {
        'sentiment_temperature': round(avg_score, 1),
        'positive_count': pos_total,
        'negative_count': neg_total,
        'neutral_count': neu_total,
        'avg_score': avg_score,
        'signal': signal
    }
