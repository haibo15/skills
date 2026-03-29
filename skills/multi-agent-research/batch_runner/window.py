"""北京时间工具。"""

from datetime import datetime, timedelta


def beijing_now() -> datetime:
    """返回北京时间（UTC+8）"""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Asia/Shanghai"))
    except ImportError:
        return datetime.utcnow() + timedelta(hours=8)
