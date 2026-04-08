"""将港股 ``search_hk_news`` 结果补全为与 ``get_news_data`` 相近的字段，供组合维度分与研报变量使用。"""

from __future__ import annotations

from typing import Any, Dict, List


def enrich_hk_news_for_pipeline(raw: Dict[str, Any]) -> Dict[str, Any]:
    if not raw:
        return {"success": False, "data": {}}
    rows: List[Dict[str, Any]] = raw.get("news") or []
    n = len(rows)
    text_parts = []
    for row in rows[:20]:
        t = (row.get("title") or "") + " " + (row.get("content") or "")
        if t.strip():
            text_parts.append(t.strip()[:500])
    blob = "\n".join(text_parts)
    return {
        "success": bool(raw.get("success", True)),
        "stock_code": raw.get("stock_code", ""),
        "stock_name": raw.get("stock_name", ""),
        "data": {
            "sentiment_analysis": {"avg_score": 50.0},
            "announcement_count": 0,
            "news_count": n,
        },
        "signal_confidence": 50.0,
        "news_summary_text": (blob[:2000] if blob else "港股新闻通道暂无有效摘要。"),
        "news_summary": {
            "total_news_30d": n,
            "positive": 0,
            "neutral": n,
            "negative": 0,
        },
        "hk_news_source": "search_hk_news",
    }
