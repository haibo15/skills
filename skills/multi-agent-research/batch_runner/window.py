"""北京时间与时间窗口工具。"""

import time
from datetime import datetime, timedelta

from .paths import DEFAULT_WINDOW_END


def beijing_now() -> datetime:
    """返回北京时间（UTC+8）"""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Asia/Shanghai"))
    except ImportError:
        return datetime.utcnow() + timedelta(hours=8)


def parse_window(start: str, end: str) -> tuple:
    """解析窗口时间，返回 (start_hour, start_min, end_hour, end_min)"""
    sh, sm = map(int, start.split(":"))
    eh, em = map(int, end.split(":"))
    return sh, sm, eh, em


def is_in_window(now: datetime, start: str, end: str) -> bool:
    """判断当前时间是否在窗口内"""
    sh, sm, eh, em = parse_window(start, end)
    now_mins = now.hour * 60 + now.minute
    start_mins = sh * 60 + sm
    end_mins = eh * 60 + em

    if start_mins <= end_mins:
        return start_mins <= now_mins < end_mins
    return now_mins >= start_mins or now_mins < end_mins


def time_to_stop(now: datetime, window_start: str, window_end: str) -> bool:
    """
    判断是否已过窗口结束时间。
    跨午夜窗口（如22:00-09:00）：
        - 如果已过午夜（hour < start_hour）且到了结束时间（hour >= end_hour）→ 已过窗口
        - 否则视为仍在窗口内
    同日窗口（如09:00-15:00）：直接比较小时分钟
    """
    sh, sm, eh, em = parse_window(window_start, window_end)
    start_mins = sh * 60 + sm
    end_mins = eh * 60 + em
    now_mins = now.hour * 60 + now.minute

    if start_mins <= end_mins:
        return now_mins >= end_mins
    if now.hour >= eh:
        return True
    return False


def wait_until_window_start(window_start: str, window_end: str = DEFAULT_WINDOW_END):
    """
    sleep 直到窗口开始时间。
    正确处理跨午夜窗口（如 22:00-09:00）。
    """
    sh, sm, eh, em = parse_window(window_start, window_end)
    now = beijing_now()
    target = now.replace(hour=sh, minute=sm, second=0, microsecond=0)

    if sh > eh:
        today_end = now.replace(hour=eh, minute=em, second=0, microsecond=0)
        if now >= today_end and target <= now:
            target += timedelta(days=1)
    else:
        if target <= now:
            target += timedelta(days=1)

    wait_secs = (target - now).total_seconds()
    print(
        f"[BATCH] 窗口 {window_start} 才开始，当前时间 {now.strftime('%H:%M')}，等待 {wait_secs/3600:.1f}h ..."
    )
    time.sleep(max(0, wait_secs))


def sleep_until_window_end(window_end: str):
    """sleep 到窗口结束时间"""
    now = beijing_now()
    _, _, eh, em = parse_window(window_end, window_end)
    target = now.replace(hour=eh, minute=em, second=0, microsecond=0)

    if target <= now:
        target += timedelta(days=1)

    wait_secs = (target - now).total_seconds()
    print(f"[BATCH] 窗口到 {window_end} 结束，sleep {wait_secs/3600:.1f}h ...")
    time.sleep(wait_secs)
