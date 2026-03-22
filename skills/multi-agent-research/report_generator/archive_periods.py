"""
季度标识与利润表列表解析（end_date / end_type → 2025_Q3）。
"""

from typing import Optional, Tuple


def period_from_end_date(end_date: str, end_type: str) -> str:
    """从 end_date 和 end_type 生成季度标识，如 '2025_Q3'"""
    if not end_date or len(end_date) < 4:
        return "unknown"
    year = end_date[:4]
    qt_map = {"1": "Q1", "2": "Q2", "3": "Q3", "4": "Q4"}
    qt = qt_map.get(str(end_type), f"Q{end_type}")
    return f"{year}_{qt}"


def latest_period_from_list(income_list: list) -> Tuple[Optional[str], Optional[dict]]:
    """从利润表列表中找出最新一期，返回 (period_str, row)"""
    if not income_list:
        return None, None
    seen = set()
    deduped = []
    for item in income_list:
        d = str(item.get("end_date", ""))
        if d and d not in seen:
            seen.add(d)
            deduped.append(item)
    if not deduped:
        return None, None
    deduped.sort(key=lambda x: x.get("end_date", ""), reverse=True)
    latest = deduped[0]
    period = period_from_end_date(
        latest.get("end_date", ""),
        latest.get("end_type", "")
    )
    return period, latest
