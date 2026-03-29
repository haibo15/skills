"""
批跑用北京时间工具。

历史：曾包含「运行时间窗口」（如跨午夜的起止时刻判断），已移除；文件名仍叫 window.py，
避免无谓改动 import 路径。当前仅保留 beijing_now()，供 runner（完成报告时间等）与
manifest（清单时间戳）统一使用 Asia/Shanghai，无 zoneinfo 时退回 UTC+8。
"""

from datetime import datetime, timedelta


def beijing_now() -> datetime:
    """返回北京时间（UTC+8）"""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Asia/Shanghai"))
    except ImportError:
        return datetime.utcnow() + timedelta(hours=8)
