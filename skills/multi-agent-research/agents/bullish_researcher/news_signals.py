"""新闻/公告标题：利好关键词、利空密度（与空头口径一致）。"""

from typing import Any, Dict, List, Optional, Tuple

from agents.shared.news_keywords import NEWS_NEGATIVE_KEYWORDS, collect_news_titles

# 标题中的利好线索（启发式）
NEWS_POSITIVE_KEYWORDS = (
    "预增",
    "扭亏",
    "盈利",
    "回购",
    "增持",
    "中标",
    "订单",
    "增长",
    "分红",
    "扩产",
    "新品",
    "合作",
    "许可",
    "获批",
    "突破",
    "创新高",
    "里程碑",
    "激励",
    "解锁",
    "扩能",
    "签约",
)


def _count_keyword_hits(titles: List[str], keywords: Tuple[str, ...]) -> Tuple[int, List[str]]:
    hit_kw: List[str] = []
    hit_titles: List[str] = []
    for t in titles:
        matched = [kw for kw in keywords if kw in t]
        if matched:
            hit_titles.append(t)
            for kw in matched:
                if kw not in hit_kw:
                    hit_kw.append(kw)
    return len(hit_titles), hit_kw


def news_bullish_signals(news_data: Optional[Dict]) -> Tuple[int, int, Dict[str, Any]]:
    """
    返回 (positive_score_delta, negative_score_delta, payload)。
    利空命中条数用于压制多头情景与加分；利好命中用于加分与催化剂提示。
    """
    titles = collect_news_titles(news_data)
    if not titles:
        payload = {
            "titles_scanned": 0,
            "positive_hits": 0,
            "negative_hits": 0,
            "positive_keywords": [],
            "negative_keywords": [],
            "sample_titles": [],
        }
        return 0, 0, payload

    pos_hits, pos_kw = _count_keyword_hits(titles, NEWS_POSITIVE_KEYWORDS)
    neg_hits, neg_kw = _count_keyword_hits(titles, NEWS_NEGATIVE_KEYWORDS)

    payload = {
        "titles_scanned": len(titles),
        "positive_hits": pos_hits,
        "negative_hits": neg_hits,
        "positive_keywords": pos_kw[:12],
        "negative_keywords": neg_kw[:12],
        "sample_titles": titles[:5],
    }

    # 加分：利好密度（上限约 12），利空：扣分（上限约 10）
    pos_delta = min(12, 2 + pos_hits * 2) if pos_hits else 0
    neg_delta = min(10, 0 + neg_hits * 3) if neg_hits else 0

    return pos_delta, neg_delta, payload
