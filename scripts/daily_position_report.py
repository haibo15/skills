#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日持仓报告 - 模板格式版"""

import os
import sys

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

# 批量获取数据
data_map = sina.fetch_sina_realtime(watchlist)

# 存储结果
results = []
total_cost = 0
total_market_value = 0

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

# 操作建议
to_sell = [r['name'] for r in results if r['profit_pct'] < -10]
to_reduce = [r['name'] for r in results if r['profit_pct'] > 10]
to_hold = [r['name'] for r in results if -10 <= r['profit_pct'] <= 10]
no_buy = [r['name'] for r in results if r['profit_pct'] < -5]

to_sell_str = '、'.join(to_sell) if to_sell else '无'
to_reduce_str = '、'.join(to_reduce) if to_reduce else '无'
to_hold_str = '、'.join(to_hold) if to_hold else '无'
no_buy_str = '、'.join(no_buy) if no_buy else '无'

# 今日小结
conclusion = f"今日{up_count}涨{down_count}跌{flat_count}平，{to_sell_str if to_sell else '无'}需处理，{to_reduce_str if to_reduce else '其他'}可考虑减仓"

# 读取模板并替换
template_path = 'D:/openclaw_workspace/templates/daily-position-feishu.md'
with open(template_path, 'r', encoding='utf-8') as f:
    template = f.read()

output = template.replace('{{date}}', today_str) \
    .replace('{{weekday}}', weekday) \
    .replace('{{total_market}}', f'{total_market_wan:.2f}') \
    .replace('{{total_profit}}', f'{total_profit_wan:+.2f}') \
    .replace('{{total_profit_pct}}', f'{total_profit_pct:+.2f}') \
    .replace('{{up_count}}', str(up_count)) \
    .replace('{{down_count}}', str(down_count)) \
    .replace('{{flat_count}}', str(flat_count)) \
    .replace('{{stock_details}}', stock_details) \
    .replace('{{to_sell}}', to_sell_str) \
    .replace('{{to_reduce}}', to_reduce_str) \
    .replace('{{to_hold}}', to_hold_str) \
    .replace('{{no_buy}}', no_buy_str) \
    .replace('{{conclusion}}', conclusion)

print(output)
