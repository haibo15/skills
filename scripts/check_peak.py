"""
高峰期拦截检查
用法: python check_peak.py
返回码 0=可执行, 1=高峰期
"""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

def is_peak():
    tz = ZoneInfo("Asia/Shanghai")
    n = datetime.now(tz)
    if n.weekday() >= 5:
        return False, None
    m = n.hour * 60 + n.minute
    return (15 * 60 <= m <= 17 * 60 + 30), n

blocked, now = is_peak()
if blocked:
    print(f"[拒绝] 当前 {now.strftime('%H:%M')} 为工作日北京时间 15:00-17:30 高峰期，MiniMax 单路限制，无法运行多智能体投研。请 17:30 后再试。")
    sys.exit(1)
else:
    day_names = ["周一","周二","周三","周四","周五","周六","周日"]
    print(f"[放行] 当前 {now.strftime('%H:%M')} ({day_names[now.weekday()]})，不在高峰期，可以运行。")
    sys.exit(0)
