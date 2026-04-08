"""将港股 ``search_hk_news`` 结果补全为与 ``get_news_data`` 相近的字段，供组合维度分与研报变量使用。"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List

_SNAPSHOT_MAX_ITEMS = 80


def _snippet(text: str, n: int = 200) -> str:
    if not text:
        return ""
    t = re.sub(r"\s+", " ", str(text)).strip()
    return t[:n] + ("…" if len(t) > n else "")


def persist_hk_news_snapshot(
    raw: Dict[str, Any],
    stock_code: str,
    stock_name: str,
) -> None:
    """
    将港股新闻写入 ``reports/<代码>_<名称>/news/news_YYYYMMDD_HHMM.json``，与 A 股
    ``_persist_news_snapshot`` 产物字段对齐（fetch_time / windows / items）。
    """
    if (os.environ.get("NEWS_SNAPSHOT_DISABLE") or "").strip().lower() in (
        "1",
        "true",
        "yes",
    ):
        return
    if not (stock_code or "").strip():
        return
    rows: List[Dict[str, Any]] = list(raw.get("news") or [])
    items: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        d = row.get("date")
        date_str = (d[:10] if isinstance(d, str) and len(d) >= 10 else None) or None
        items.append(
            {
                "date": date_str,
                "channel": str(row.get("source") or "hk"),
                "title": (row.get("title") or "")[:500],
                "snippet": _snippet(row.get("content") or ""),
                "url": str(row.get("url") or "").strip(),
            }
        )
    items.sort(key=lambda r: r.get("date") or "", reverse=True)
    if len(items) > _SNAPSHOT_MAX_ITEMS:
        items = items[:_SNAPSHOT_MAX_ITEMS]

    try:
        from report_generator.archive import save_news_snapshot
        from report_generator.time_utils import now_shanghai

        payload = {
            "fetch_time": now_shanghai().strftime("%Y-%m-%d %H:%M:%S"),
            "windows": {
                "pipeline": "search_hk_news",
                "xueqiu_news_error": raw.get("xueqiu_news_error"),
                "xueqiu_ann_error": raw.get("xueqiu_ann_error"),
            },
            "items": items,
        }
        path = save_news_snapshot(stock_code, stock_name or "", payload)
        if path:
            raw["news_snapshot_path"] = path
    except Exception as e:
        raw["news_snapshot_error"] = str(e)[:240]


def enrich_hk_news_for_pipeline(raw: Dict[str, Any]) -> Dict[str, Any]:
    if not raw:
        return {"success": False, "data": {}}
    rows: List[Dict[str, Any]] = raw.get("news") or []
    n = len(rows)
    text_parts = []
    for row in rows[:12]:
        t = (row.get("title") or "") + " " + (row.get("content") or "")
        if t.strip():
            text_parts.append(t.strip()[:240])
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
        "news_summary_text": (blob[:1500] if blob else "港股新闻通道暂无有效摘要。"),
        "news_summary": {
            "total_news_30d": n,
            "positive": 0,
            "neutral": n,
            "negative": 0,
        },
        "hk_news_source": "search_hk_news",
    }
