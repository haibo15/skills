# HEARTBEAT.md

# 工作日北京高峰期检查（每次主会话启动时自动执行）
# 规则：工作日北京时间 15:00-17:30 禁止发起多智能体投研（MiniMax 单路限制）

import subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo

def is_peak():
    tz = ZoneInfo("Asia/Shanghai")
    n = datetime.now(tz)
    if n.weekday() >= 5:
        return False
    m = n.hour * 60 + n.minute
    return 15 * 60 <= m <= 17 * 60 + 30

# 如需在主会话拦截，请运行：
# python -c "from HEARTBEAT import is_peak; print('BLOCKED' if is_peak() else 'OK')"
