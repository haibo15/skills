#!/usr/bin/env python3
"""海波持仓 - 每日行情检查"""

import os
import json
import tushare as ts
from datetime import datetime, timedelta

# Tushare token
token = '98be6009263e9623a94f30953f68c1f7642b4b218e270430ca082bda'
pro = ts.pro_api(token)

# 读取 watchlist.json
watchlist_path = 'D:/openclaw_workspace/skills/stock-monitor/watchlist.json'
with open(watchlist_path, 'r', encoding='utf-8') as f:
    watchlist = json.load(f)

# 获取上一个交易日
def get_last_trade_date():
    """获取上一个交易日（跳过周末）"""
    today = datetime.now()
    for i in range(1, 8):
        check_date = today - timedelta(days=i)
        weekday = check_date.weekday()
        if weekday < 5:  # 0-4 是周一到周五
            return check_date.strftime('%Y%m%d')
    return today.strftime('%Y%m%d')

trade_date = get_last_trade_date()
today_str = datetime.now().strftime('%Y-%m-%d')

print("=" * 60)
print(f"海波持仓 - 今日行情 ({today_str})")
print(f"交易日期: {trade_date}")
print("=" * 60)

# 存储结果
results = []
total_cost = 0
total_market_value = 0

# 股票和ETF分类
stocks = [w for w in watchlist if w.get('type') != 'etf']
etfs = [w for w in watchlist if w.get('type') == 'etf']

# A股和港股分别处理
def get_a_stock_price(code, market):
    """获取A股价格"""
    ts_code = f"{code}.SH" if market == "sh" else f"{code}.SZ"
    try:
        df = pro.daily(ts_code=ts_code, trade_date=trade_date)
        if not df.empty:
            return df.iloc[0]['close'], df.iloc[0]['pct_chg']
    except:
        pass
    return None, None

def get_etf_price(code, market):
    """获取ETF价格"""
    ts_code = f"{code}.SH" if market == "sh" else f"{code}.SZ"
    try:
        df = pro.fund_daily(ts_code=ts_code, trade_date=trade_date)
        if not df.empty:
            return df.iloc[0]['close'], df.iloc[0]['pct_chg']
    except:
        pass
    return None, None

def get_hk_stock_price(code):
    """获取港股价格 - 使用港股延迟行情"""
    try:
        df = pro.hk_daily(ts_code=code, trade_date=trade_date)
        if not df.empty:
            return df.iloc[0]['close'], df.iloc[0]['pct_chg']
    except:
        pass
    # 尝试港股正股
    try:
        df = pro.daily_hk(ts_code=code, trade_date=trade_date)
        if not df.empty:
            return df.iloc[0]['close'], df.iloc[0]['pct_chg']
    except:
        pass
    return None, None

# 处理股票
print("\n【股票】")
for item in stocks:
    code = item['code']
    name = item['name']
    market = item['market']
    shares = item['shares']
    cost = item['cost']
    
    if market == 'hk':
        price, pct_chg = get_hk_stock_price(code)
    else:
        price, pct_chg = get_a_stock_price(code, market)
    
    if price:
        market_value = shares * price
        profit = market_value - (shares * cost)
        profit_pct = (profit / (shares * cost)) * 100
        print(f"{name:10s} ({code}): 收盘={price:6.2f}, 涨跌={pct_chg:+6.2f}%, 浮盈亏={profit_pct:+6.2f}%")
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
            'type': 'stock'
        })
        total_cost += shares * cost
        total_market_value += market_value
    else:
        print(f"{name:10s} ({code}): 无数据")

# 处理ETF
print("\n【ETF】")
for item in etfs:
    code = item['code']
    name = item['name']
    market = item['market']
    shares = item['shares']
    cost = item['cost']
    
    price, pct_chg = get_etf_price(code, market)
    
    if price:
        market_value = shares * price
        profit = market_value - (shares * cost)
        profit_pct = (profit / (shares * cost)) * 100
        print(f"{name:10s} ({code}): 收盘={price:6.2f}, 涨跌={pct_chg:+6.2f}%, 浮盈亏={profit_pct:+6.2f}%")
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
            'type': 'etf'
        })
        total_cost += shares * cost
        total_market_value += market_value
    else:
        print(f"{name:10s} ({code}): 无数据")

# 汇总
print("\n" + "=" * 60)
print("【汇总】")
total_profit = total_market_value - total_cost
total_profit_pct = (total_profit / total_cost) * 100 if total_cost > 0 else 0
print(f"总成本: {total_cost:,.2f} 元")
print(f"总市值: {total_market_value:,.2f} 元")
print(f"总盈亏: {total_profit:+,.2f} ({total_profit_pct:+.2f}%)")

# 涨跌统计
up_count = sum(1 for r in results if r['pct_chg'] > 0)
down_count = sum(1 for r in results if r['pct_chg'] < 0)
print(f"上涨: {up_count}只 | 下跌: {down_count}只")
print("=" * 60)

# 输出JSON格式供后续使用
output = {
    'date': today_str,
    'trade_date': trade_date,
    'total_cost': total_cost,
    'total_market_value': total_market_value,
    'total_profit': total_profit,
    'total_profit_pct': total_profit_pct,
    'up_count': up_count,
    'down_count': down_count,
    'results': results
}

print("\n[JSON_OUTPUT]")
print(json.dumps(output, ensure_ascii=False, indent=2))
