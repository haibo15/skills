#!/usr/bin/env python3
"""海波持仓 - 每日行情检查 (使用新浪API) - 卡片模板版"""

import os
import sys
import json
from datetime import datetime, timedelta

# 添加 stock-monitor 路径
sys.path.insert(0, 'D:/openclaw_workspace/skills/stock-monitor/scripts')
from monitor import StockAlert

# 读取 watchlist.json 并转换为 monitor 需要的格式
watchlist_path = 'D:/openclaw_workspace/skills/stock-monitor/watchlist.json'
with open(watchlist_path, 'r', encoding='utf-8') as f:
    raw_watchlist = json.load(f)

# 转换为 monitor 需要的格式 (code 而不是 symbol)
watchlist = []
for item in raw_watchlist:
    watchlist.append({
        'code': item['symbol'],  # 转换
        'name': item['name'],
        'market': item['market'],
        'shares': item['shares'],
        'cost': item['cost'],
        'type': item.get('type', 'stock'),
        'alerts': item.get('alerts', {})
    })

# 初始化新浪API
sina = StockAlert()

today_str = datetime.now().strftime('%Y-%m-%d')

# 批量获取数据 - 需要传入完整对象
data_map = sina.fetch_sina_realtime(watchlist)

# 存储结果
results = []
total_cost = 0
total_market_value = 0

# 处理每只股票
for item in watchlist:
    code = item['code']
    name = item['name']
    market = item['market']
    shares = item['shares']
    cost = item['cost']
    
    # 获取实时数据 - key 是 symbol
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
            'market': market,
            'price': price,
            'pct_chg': pct_chg,
            'shares': shares,
            'cost': cost,
            'market_value': market_value,
            'profit': profit,
            'profit_pct': profit_pct,
            'type': item.get('type', 'stock')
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

# 生成建议
to_sell = [r for r in results if r['profit_pct'] < -10]
to_reduce = [r for r in results if r['profit_pct'] > 10]
to_hold = [r for r in results if -10 <= r['profit_pct'] <= 10]
no_buy = [r for r in results if r['profit_pct'] < -5]

# 生成飞书卡片消息
card = f"""## 📊 股票监控提醒 - {today_str}

---

## 今日汇总
总市值：**{total_market_wan:.2f}万**
总盈亏：**{total_profit_wan:+.2f}万（{total_profit_pct:+.2f}%）**
上涨：**{up_count}只** | 下跌：**{down_count}只** | 平盘：**{flat_count}只**
"""

# 按盈亏排序输出
results_sorted = sorted(results, key=lambda x: x['profit_pct'])

for r in results_sorted:
    # 判断
    if r['profit_pct'] < -10:
        judge = "到纪律位附近"
        action = "**先处理**"
    elif r['profit_pct'] > 10:
        judge = "利润丰厚"
        action = "该减一部分"
    else:
        judge = "还在"
        action = "继续拿"
    
    # 涨跌符号
    change_str = f"{r['pct_chg']:+.2f}%" if r['pct_chg'] != 0 else "0.00%"
    
    card += f"""
## {r['name']}（{r['code']}）
现价：**{r['price']:.2f}** | 涨跌：{change_str}
浮亏：**{r['profit_pct']:+.2f}%**
判断：{judge}
动作：{action}
"""

card += f"""
---
**先处理谁**：{', '.join([r['name'] for r in to_sell]) if to_sell else '无'}
**谁该减**：{', '.join([r['name'] for r in to_reduce]) if to_reduce else '无'}
**谁还能拿**：{', '.join([r['name'] for r in to_hold]) if to_hold else '无'}
**谁先别碰**：{', '.join([r['name'] for r in no_buy]) if no_buy else '无'}

💡 **小结**：今日{up_count}涨{down_count}跌{flat_count}平，{'、'.join([r['name'] for r in to_sell]) if to_sell else '无'}需处理，{'、'.join([r['name'] for r in to_reduce]) if to_reduce else '其他'}可考虑减仓。"""

# 同步到wolai（放在print之前）
try:
    import subprocess
    from datetime import datetime
    
    today_str = datetime.now().strftime('%Y-%m-%d')
    
    # 生成wolai格式内容
    wolai_content = f"""📊 股票持仓更新 ({today_str})

今日汇总
总市值：{total_market_wan:.2f}万
总盈亏：{total_profit_wan:+.2f}万（{total_profit_pct:+.2f}%）
上涨：{up_count}只 | 下跌：{down_count}只 | 平盘：{flat_count}只
"""
    
    # 按盈亏排序输出
    results_sorted = sorted(results, key=lambda x: x['profit_pct'])
    for r in results_sorted:
        profit_str = f"浮亏：{r['profit_pct']:+.2f}%" if r['profit_pct'] < 0 else f"浮盈：{r['profit_pct']:+.2f}%"
        
        if r['profit_pct'] < -10:
            judge = "到纪律位附近"
            action = "先处理"
        elif r['profit_pct'] > 10:
            judge = "利润丰厚"
            action = "该减一部分"
        else:
            judge = "还在"
            action = "继续拿"
        
        wolai_content += f"""
{r['name']}（{r['code']}）
现价：{r['price']:.2f} | 涨跌：{r['pct_chg']:+.2f}%
{profit_str}
判断：{judge}
动作：{action}
"""
    
    wolai_content += f"""
先处理谁：{', '.join([r['name'] for r in to_sell]) if to_sell else '无'}
谁该减：{', '.join([r['name'] for r in to_reduce]) if to_reduce else '无'}
谁还能拿：{', '.join([r['name'] for r in to_hold]) if to_hold else '无'}
谁先别碰：{', '.join([r['name'] for r in no_buy]) if no_buy else '无'}

💡 小结：今日{up_count}涨{down_count}跌{flat_count}平，{'、'.join([r['name'] for r in to_sell]) if to_sell else '无'}需处理，{'、'.join([r['name'] for r in to_reduce]) if to_reduce else '其他'}可考虑减仓。"""
    
    # 调用wolai同步
    # wolai page: 股票持仓更新页面
    page_id = "xrj9b4vYzyCZNahn3Epc45"
    
    result = subprocess.run(
        ['node', 'D:/openclaw_workspace/skills/wolai/scripts/create-blocks.js', page_id, wolai_content],
        capture_output=True,
        text=True,
        timeout=30,
        encoding='utf-8'
    )
    
    if result.returncode == 0:
        print("\n✅ 已同步到wolai")
    else:
        print(f"\n⚠️ wolai同步失败: {result.stderr}")
except Exception as e:
    print(f"\n⚠️ wolai同步出错: {e}")

print(card)
