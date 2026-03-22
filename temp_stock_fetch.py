# -*- coding: utf-8 -*-
import sys
import codecs
sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer if hasattr(sys.stdout, 'buffer') else sys.stdout)

import tushare as ts
import os
import datetime

token = os.getenv('TUSHARE_TOKEN')
pro = ts.pro_api(token)

stocks = [
    ('002602.SZ', '世纪华通', 42800, 19.845),
    ('301108.SZ', '洁雅股份', 3500, 32.768),
    ('300277.SZ', '海联讯', 700, 23.084),
    ('300596.SZ', '利安隆', 1200, 49.428),
    ('600096.SH', '云天化', 500, 42.273),
    ('513050.SH', '中概互联', 40000, 1.341),
    ('159842.SZ', '券商ETF', 20000, 1.164),
]

end_date = '20260320'
start_date = '20260318'

print("=" * 80)
print("持仓股票行情（2026-03-20 周五）")
print("=" * 80)

total_value = 0
total_cost = 0

for code, name, shares, cost in stocks:
    try:
        if code in ['513050.SH', '159842.SZ']:
            # ETF: use fund_nav
            df_nav = pro.fund_nav(ts_code=code)
            if df_nav is not None and len(df_nav) >= 2:
                latest = df_nav.iloc[0]
                prev = df_nav.iloc[1]
                current_price = latest['adj_nav']
                # Get dates properly
                nav_date = latest['nav_date']
                prev_date = prev['nav_date']
                prev_price = prev['adj_nav']
                change = (current_price - prev_price) / prev_price * 100
                market_value = current_price * shares
                cost_total = cost * shares
                profit = market_value - cost_total
                profit_pct = (current_price - cost) / cost * 100
                total_value += market_value
                total_cost += cost_total
                print(f"{name}({code}): 净值={current_price}, 涨跌={change:+.2f}%, 持仓市值={market_value:,.0f}, 成本={cost}, 盈亏={profit:,.0f}({profit_pct:+.2f}%)")
            else:
                print(f"{name}({code}): 无数据")
        else:
            # Stock: use daily
            df = pro.daily(ts_code=code, start_date=start_date, end_date=end_date)
            if df is not None and len(df) > 0:
                latest = df.iloc[0]
                prev = df.iloc[1] if len(df) > 1 else latest
                change = (latest['close'] - prev['close']) / prev['close'] * 100
                current_price = latest['close']
                market_value = current_price * shares
                cost_total = cost * shares
                profit = market_value - cost_total
                profit_pct = (current_price - cost) / cost * 100
                total_value += market_value
                total_cost += cost_total
                print(f"{name}({code}): 现价={current_price}, 涨跌={change:+.2f}%, 持仓市值={market_value:,.0f}, 成本={cost}, 盈亏={profit:,.0f}({profit_pct:+.2f}%)")
            else:
                print(f"{name}({code}): 无数据")
    except Exception as e:
        print(f"{name}({code}): 错误 {e}")

print("=" * 80)
if total_cost > 0:
    total_profit = total_value - total_cost
    total_profit_pct = total_profit / total_cost * 100
    print(f"总市值: {total_value:,.0f}, 总成本: {total_cost:,.0f}, 总盈亏: {total_profit:,.0f}({total_profit_pct:+.2f}%)")
print("=" * 80)
