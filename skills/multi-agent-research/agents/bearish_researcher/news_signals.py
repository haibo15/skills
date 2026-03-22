"""公告/新闻标题利空关键词启发式。"""

from typing import Any, Dict, List, Optional, Tuple

from agents.shared.news_keywords import NEWS_NEGATIVE_KEYWORDS, collect_news_titles


def news_bearish_impact(
    news_data: Optional[Dict],
) -> Tuple[List[Dict], int, Dict[str, Any]]:
    """基于标题关键词统计利空密度，生成风险条与评分修正。"""
    titles = collect_news_titles(news_data)
    if not titles:
        payload = {
            "titles_scanned": 0,
            "negative_hits": 0,
            "hit_keywords": [],
            "sample_titles": [],
        }
        return [], 0, payload

    hit_kw: List[str] = []
    hit_titles: List[str] = []
    for t in titles:
        matched = [kw for kw in NEWS_NEGATIVE_KEYWORDS if kw in t]
        if matched:
            hit_titles.append(t)
            for kw in matched:
                if kw not in hit_kw:
                    hit_kw.append(kw)
    hits = len(hit_titles)

    payload = {
        "titles_scanned": len(titles),
        "negative_hits": hits,
        "hit_keywords": hit_kw[:12],
        "sample_titles": titles[:5],
    }
    if hits == 0:
        return [], 0, payload

    severity = "高" if hits >= 4 else ("中高" if hits >= 2 else "中")
    prob = min(70, 40 + hits * 5)
    impact = "-22%" if hits >= 4 else ("-15%" if hits >= 2 else "-10%")
    extra = [
        {
            "risk": f"近期约{hits}条公告/新闻标题含监管、业绩或信用类不利表述，需逐项核实",
            "severity": severity,
            "probability": prob,
            "potential_impact": impact,
            "early_warning_signals": hit_kw[:6] + ["持续跟踪公告与媒体报道"],
        }
    ]
    delta = min(18, 4 + hits * 3)
    return extra, delta, payload
