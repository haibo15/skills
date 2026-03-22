"""
新闻轻量快照：写入 news/news_YYYYMMDD_HHMM.json 并按策略 prune。
"""

import glob
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from report_generator.archive_paths import get_stock_folder
from report_generator.time_utils import now_shanghai


def _tz_shanghai():
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Asia/Shanghai")
    except Exception:
        return None


def _news_snapshot_file_dt(path: str) -> datetime:
    """文件名中的时间为北京时间（Asia/Shanghai 墙钟）。"""
    base = os.path.basename(path)
    mid = base[5:-5] if base.startswith("news_") and base.endswith(".json") else ""
    tz = _tz_shanghai()
    try:
        dt = datetime.strptime(mid, "%Y%m%d_%H%M")
        if tz:
            return dt.replace(tzinfo=tz)
        return dt
    except ValueError:
        ts = os.path.getmtime(path)
        if tz:
            return datetime.fromtimestamp(ts, tz=tz)
        return datetime.fromtimestamp(ts)


def _prune_news_snapshots(news_dir: str, max_age_days: int, max_files: int) -> None:
    """
    新闻快照保留策略：仅保留「快照文件时间」在 max_age_days 天内，且最多 max_files 个（取较新）。
    文件名格式：news_YYYYMMDD_HHMM.json（时间为北京时间 Asia/Shanghai）。
    """
    if not os.path.isdir(news_dir) or max_files < 1:
        return
    paths = glob.glob(os.path.join(news_dir, "news_*.json"))
    parsed: List[Tuple[datetime, str]] = []
    for p in paths:
        parsed.append((_news_snapshot_file_dt(p), p))
    if not parsed:
        return
    tz = _tz_shanghai()
    now = datetime.now(tz) if tz else datetime.now()
    cutoff = now - timedelta(days=max_age_days)
    candidates = [(dt, p) for dt, p in parsed if dt >= cutoff]
    candidates.sort(key=lambda x: x[0], reverse=True)
    keep_paths = {p for _, p in candidates[:max_files]}
    for _, p in parsed:
        if p not in keep_paths:
            try:
                os.remove(p)
            except OSError:
                pass


def save_news_snapshot(stock_code: str, stock_name: str, snapshot: Dict) -> Optional[str]:
    """
    将新闻轻量快照写入 reports/<代码>_<名称>/news/news_YYYYMMDD_HHMM.json 并执行保留策略。
    文件名中的日期时间为北京时间（Asia/Shanghai）。

    环境变量（可选）：
    - NEWS_SNAPSHOT_MAX_AGE_DAYS：默认 7
    - NEWS_SNAPSHOT_MAX_FILES：默认 10
    """
    folder = get_stock_folder(stock_code, stock_name)
    news_dir = os.path.join(folder, "news")
    os.makedirs(news_dir, exist_ok=True)
    ts = now_shanghai().strftime("%Y%m%d_%H%M")
    out_path = os.path.join(news_dir, f"news_{ts}.json")
    max_age = int(os.environ.get("NEWS_SNAPSHOT_MAX_AGE_DAYS", "7"))
    max_files = int(os.environ.get("NEWS_SNAPSHOT_MAX_FILES", "10"))
    body = dict(snapshot)
    body.setdefault("schema_version", 1)
    body["stock_code"] = stock_code
    body["stock_name"] = stock_name or body.get("stock_name", "")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False, indent=2)
    _prune_news_snapshots(news_dir, max_age_days=max_age, max_files=max_files)
    return out_path
