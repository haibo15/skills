#!/usr/bin/env python3
"""修改 monitor.py 的 WATCHLIST"""

import re

# 读取原文件
with open('D:/openclaw_workspace/skills/stock-monitor/scripts/monitor.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 新的 WATCHLIST
new_watchlist = '''WATCHLIST = [
    # ===== 海波持仓 - 个股 =====
    {
        "code": "600011", 
        "name": "华能国际", 
        "market": "sh",
        "type": "individual",
        "cost": 7.008,
        "alerts": {
            "cost_pct_above": 15.0,
            "cost_pct_below": -12.0,
            "change_pct_above": 4.0,
            "change_pct_below": -4.0,
            "volume_surge": 2.0
        }
    },
    {
        "code": "002602", 
        "name": "世纪华通", 
        "market": "sz",
        "type": "individual",
        "cost": 20.206,
        "alerts": {
            "cost_pct_above": 15.0,
            "cost_pct_below": -12.0,
            "change_pct_above": 4.0,
            "change_pct_below": -4.0,
            "volume_surge": 2.0
        }
    },
    {
        "code": "002039", 
        "name": "黔源电力", 
        "market": "sz",
        "type": "individual",
        "cost": 17.102,
        "alerts": {
            "cost_pct_above": 15.0,
            "cost_pct_below": -12.0,
            "change_pct_above": 4.0,
            "change_pct_below": -4.0,
            "volume_surge": 2.0
        }
    },
    {
        "code": "301108", 
        "name": "洁雅股份", 
        "market": "sz",
        "type": "individual",
        "cost": 35.527,
        "alerts": {
            "cost_pct_above": 15.0,
            "cost_pct_below": -15.0,
            "change_pct_above": 4.0,
            "change_pct_below": -4.0,
            "volume_surge": 2.0
        }
    },
    # ===== 海波持仓 - ETF =====
    {
        "code": "513050", 
        "name": "中概互联", 
        "market": "sh",
        "type": "etf",
        "cost": 1.344,
        "alerts": {
            "cost_pct_above": 15.0,
            "cost_pct_below": -12.0,
            "change_pct_above": 2.0,
            "change_pct_below": -2.0,
            "volume_surge": 1.8
        }
    },
    {
        "code": "159842", 
        "name": "券商ETF", 
        "market": "sz",
        "type": "etf",
        "cost": 1.110,
        "alerts": {
            "cost_pct_above": 15.0,
            "cost_pct_below": -12.0,
            "change_pct_above": 2.0,
            "change_pct_below": -2.0,
            "volume_surge": 1.8
        }
    }
]'''

# 使用正则表达式替换 WATCHLIST 到 ] 之间的内容
pattern = r'WATCHLIST = \[.*?\]'
content = re.sub(pattern, new_watchlist, content, flags=re.DOTALL)

# 写回文件
with open('D:/openclaw_workspace/skills/stock-monitor/scripts/monitor.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("修改完成!")
