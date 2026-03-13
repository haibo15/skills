#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""股票监控报告 - 直接发送版"""

import os
import sys
import subprocess

# 设置 UTF-8 编码
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer)

import json
import requests
import time
from datetime import datetime, timedelta

# 添加 stock-monitor 路径
sys.path.insert(0, 'D:/openclaw_workspace/skills/stock-monitor/scripts')
from monitor import StockAlert

# 读取 watchlist.json
watchlist_path = 'D:/openclaw_workspace/skills/stock-monitor/watchlist.json'
with open(watchlist_path, 'r', encoding='utf-8') as f:
    raw_watchlist = json.load(f)

# 转换为 monitor 需要的格式
watchlist = []
for item in raw_watchlist:
    watchlist.append({
        'code': item['symbol'],
        'name': item['name'],
        'market': item['market'],
        'shares': item['shares'],
        'cost': item['cost'],
        'type': item.get('type', 'stock'),
        'alerts': item.get('alerts', {})
    })

# 初始化新浪API
sina = StockAlert()

now = datetime.now()
today_str = now.strftime('%Y-%m-%d')
weekday_list = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
weekday = weekday_list[now.weekday()]
time_str = now.strftime('%H:%M')

# 批量获取数据
data_map = sina.fetch_sina_realtime(watchlist)

# 存储结果
results = []
total_cost = 0
total_market_value = 0
alerts_list = []
urgent_alerts = []
warning_alerts = []
reminder_alerts = []

# 处理每只股票
for item in watchlist:
    code = item['code']
    name = item['name']
    shares = item['shares']
    cost = item['cost']
    
    data = data_map.get(code, {})
    
    if data and data.get('price', 0) > 0:
        price = data['price']
        pct_chg = data.get('pct_chg', 0)
        
        market_value = shares * price
        profit = market_value - (shares * cost)
        profit_pct = (profit / (shares * cost)) * 100 if (shares * cost) > 0 else 0
        
        results.append({
            'name': name,
            'code': code,
            'price': price,
            'pct_chg': pct_chg,
            'shares': shares,
            'cost': cost,
            'market_value': market_value,
            'profit': profit,
            'profit_pct': profit_pct,
        })
        total_cost += shares * cost
        total_market_value += market_value
        
        # 检查预警
        if profit_pct <= -12:
            urgent_alerts.append(f"🚨 {name}（{code}）亏损 {profit_pct:.1f}%，触及止损线！")
        elif profit_pct <= -8:
            warning_alerts.append(f"⚠️ {name}（{code}）亏损 {profit_pct:.1f}%，接近止损线")
        elif profit_pct >= 15:
            urgent_alerts.append(f"🚀 {name}（{code}）盈利 {profit_pct:.1f}%，达到目标位！")
        elif profit_pct >= 10:
            warning_alerts.append(f"💰 {name}（{code}）盈利 {profit_pct:.1f}%，可考虑减仓")
        else:
            reminder_alerts.append(f"📢 {name}（{code}）{profit_pct:+.1f}%")

# 汇总
total_profit = total_market_value - total_cost
total_profit_pct = (total_profit / total_cost) * 100 if total_cost > 0 else 0
total_cost_wan = total_cost / 10000
total_market_wan = total_market_value / 10000
total_profit_wan = total_profit / 10000

# 涨跌统计
up_count = sum(1 for r in results if r['pct_chg'] > 0)
down_count = sum(1 for r in results if r['pct_chg'] < 0)
flat_count = len(results) - up_count - down_count

# 涨跌符号
def get_change_symbol(pct):
    if pct > 0:
        return f"🔴+{pct:.2f}%"
    elif pct < 0:
        return f"🟢{pct:.2f}%"
    return "⚪0.00%"

# 生成 stock_details 表格
stock_details = ""
for r in sorted(results, key=lambda x: x['profit_pct']):
    change_str = get_change_symbol(r['pct_chg'])
    profit_str = f"🔴+{r['profit_pct']:.2f}%" if r['profit_pct'] > 0 else f"🟢{r['profit_pct']:.2f}%"
    stock_details += f"| {r['name']} | {r['code']} | {r['price']:.2f} | {change_str} | {r['cost']:.2f} | {profit_str} |\n"

# alerts_summary
alerts_summary = f"📊 今日汇总：总市值 **{total_market_wan:.2f}万**，总盈亏 **{total_profit_wan:+.2f}万（{total_profit_pct:+.2f}%）**，上涨 **{up_count}** 只，下跌 **{down_count}** 只"

# summary
summary = f"今日{up_count}涨{down_count}跌{flat_count}平，{'；'.join([a.split(' ')[1] for a in urgent_alerts[:2]]) if urgent_alerts else '无紧急预警'}"

# 紧急/警告/提醒为空时显示"无"
urgent_str = '\n'.join(urgent_alerts) if urgent_alerts else "无"
warning_str = '\n'.join(warning_alerts) if warning_alerts else "无"
reminder_str = '\n'.join(reminder_alerts) if reminder_alerts else "无"

# 读取模板并替换
template_path = 'D:/openclaw_workspace/templates/stock-monitor-feishu.md'
with open(template_path, 'r', encoding='utf-8') as f:
    template = f.read()

output = template.replace('{{date}}', today_str) \
    .replace('{{weekday}}', weekday) \
    .replace('{{time}}', time_str) \
    .replace('{{alerts_summary}}', alerts_summary) \
    .replace('{{stock_details}}', stock_details) \
    .replace('{{urgent_alerts}}', urgent_str) \
    .replace('{{warning_alerts}}', warning_str) \
    .replace('{{reminder_alerts}}', reminder_str) \
    .replace('{{summary}}', summary)

# 直接调用 openclaw 发送
target_user = "ou_536316328b000126323df9245999a0bd"
cmd = f'openclaw message send --channel feishu --target "{target_user}" -m "{output}"'

# 执行命令
result = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8')

print("=" * 50)
print("脚本已执行")
print(f"返回码: {result.returncode}")
print("=" * 50)
