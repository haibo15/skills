"""
共享新闻关键词与标题收集函数。
多头和空头共同使用，保证口径一致。
"""

from typing import Any, Dict, List, Optional


# 公告/新闻标题利空关键词（启发式，与 LLM 打分无关）
NEWS_NEGATIVE_KEYWORDS = (
    "减持",
    "质押",
    "诉讼",
    "商誉",
    "减值",
    "预亏",
    "亏损",
    "警示",
    "处罚",
    "监管",
    "问询",
    "立案",
    "调查",
    "冻结",
    "违约",
    "债务",
    "退市",
    "ST",
    "非标",
    "保留意见",
)


def collect_news_titles(news_data: Optional[Dict]) -> List[str]:
    """从 news_data payload 中收集所有渠道的标题。"""
    if not news_data or not news_data.get("success"):
        return []
    data = news_data.get("data") or {}
    titles: List[str] = []

    for ann in data.get("announcements") or []:
        if isinstance(ann, dict) and ann.get("title"):
            titles.append(str(ann["title"]))

    for n in data.get("news") or []:
        if isinstance(n, dict) and "error" not in n and n.get("title"):
            titles.append(str(n["title"]))

    xq = data.get("xueqiu_news") or {}
    for item in (xq.get("items") if isinstance(xq, dict) else None) or []:
        if isinstance(item, dict) and item.get("title"):
            titles.append(str(item["title"]))

    return titles
