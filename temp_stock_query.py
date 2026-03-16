# -*- coding: utf-8 -*-
import requests
import json
import sys

# 设置输出编码为UTF-8
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# 股票列表: (代码, 名称, 持股数, 成本)
stocks = [
    ('sh600096', '云天化', 500, 42.273),
    ('sz002602', '世纪华通', 42800, 19.845),
    ('sz301108', '洁雅股份', 3500, 32.768),
    ('sz300277', '海联讯', 700, 23.084),
    ('sz300596', '利安隆', 1200, 49.428),
    ('sh513050', '中概互联', 40000, 1.341),
    ('sz159842', '券商ETF', 20000, 1.164),
]

session = requests.Session()
session.headers.update({'Referer': 'https://finance.sina.com.cn'})

# 获取实时行情
codes = [s[0] for s in stocks]
url = f"https://hq.sinajs.cn/list={','.join(codes)}"
resp = session.get(url, timeout=10)
resp.encoding = 'gb18030'

results = {}
for line in resp.text.strip().split(';'):
    if 'hq_str_' not in line or '=' not in line:
        continue
    key = line.split('=')[0].split('_')[-1]
    if len(key) < 8:
        continue
    data_str = line[line.index('"')+1 : line.rindex('"')]
    p = data_str.split(',')
    if len(p) > 30 and float(p[3]) > 0:
        results[key] = {
            'name': p[0],
            'price': float(p[3]),
            'prev_close': float(p[2]),
            'change': float(p[3]) - float(p[2]),
        }

print("=" * 80)
print(f"{'股票名称':<12} {'当前价':>8} {'涨跌幅':>10} {'盈亏金额':>12} {'盈亏比例':>10}")
print("=" * 80)

total_pnl = 0
for code, name, shares, cost in stocks:
    key = code
    if key in results:
        price = results[key]['price']
        prev_close = results[key]['prev_close']
        pct_chg = (price - prev_close) / prev_close * 100
        pnl = (price - cost) * shares
        pnl_pct = (price - cost) / cost * 100
        total_pnl += pnl
        print(f"{name:<12} {price:>8.2f} {pct_chg:>9.2f}% {pnl:>12.2f} {pnl_pct:>9.2f}%")
    else:
        print(f"{name:<12} {'无数据':>8}")

print("=" * 80)
print(f"{'总计':<12} {'':<8} {'':<10} {total_pnl:>12.2f} {'':<10}")
