from datetime import datetime
from zoneinfo import ZoneInfo
n = datetime.now(ZoneInfo('Asia/Shanghai'))
print(f"{n.strftime('%H:%M %A')}")
