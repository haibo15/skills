"""研报与索引时间：统一为 Asia/Shanghai（北京时间），避免在 UTC 环境下误显示 UTC。"""

from __future__ import annotations

from datetime import datetime


def now_shanghai() -> datetime:
    """
    当前时刻，优先使用 IANA 时区 Asia/Shanghai。
    若 zoneinfo 不可用（极少见），退回 naive 的 datetime.now()（本地系统时间）。
    """
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Asia/Shanghai"))
    except Exception:
        return datetime.now()
