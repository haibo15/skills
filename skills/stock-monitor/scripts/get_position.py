# -*- coding: utf-8 -*-
"""
每日持仓数据获取脚本
优先级：雪球 -> 新浪 -> tushare（兜底）
带延迟，避免被限流
"""
import requests
import time
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ============ 持仓配置 ============
STOCKS = [
    ("002602", "sh", "世纪华通", 41800, 19.909),
    ("301108", "sz", "洁雅股份", 3500, 32.768),
    ("300277", "sz", "海联讯", 700, 23.084),
    ("300596", "sz", "利安隆", 500, 51.181),
    ("600096", "sh", "云天化", 500, 42.273),
    ("513050", "sh", "中概互联", 50000, 1.329),
    ("159842", "sh", "券商ETF", 40000, 1.110),
    ("09868", "hk", "小鹏汽车-W", 200, 63.831),
]

XQ_TOKEN = "282d4905a477dbff10b7f006269250e2a68a832f"
TUSHARE_TOKEN = "98be6009263e9623a94f30953f68c1f7642b4b218e270430ca082bda"

# ============ 接口函数 ============

def get_xueqiu(symbol):
    """雪球接口 - 优先使用"""
    try:
        r = requests.get(f'https://stock.xueqiu.com/v5/stock/quote.json?symbol={symbol}',
                         headers={'Cookie': f'xq_a_token={XQ_TOKEN}', 'User-Agent': 'Mozilla/5.0'}, timeout=10)
        d = r.json()
        if d.get('data') and d['data'].get('quote') and d['data']['quote']:
            q = d['data']['quote']
            return float(q.get('current', 0)), float(q.get('percent', 0))
    except:
        pass
    return None, None

def get_sina(code, market):
    """新浪接口 - 备用"""
    url = f'https://hq.sinajs.cn/list={market}{code}'
    try:
        r = requests.get(url, headers={'Referer': 'https://finance.sina.com.cn'}, timeout=10)
        r.encoding = 'gb18030'
        if 'hq_str_' in r.text and r.text != f'var hq_str_{market}{code}=""':
            data = r.text.split('"')[1].split(',')
            if market == 'hk' and len(data) > 7:
                return float(data[6]), float(data[7])
            elif len(data) > 4 and data[1]:
                price = float(data[1])
                prev = float(data[2]) if data[2] else price
                pct = (price - prev) / prev * 100 if prev else 0
                return price, pct
    except:
        pass
    return None, None

def get_tushare(code):
    """tushare接口 - 最后兜底"""
    try:
        import tushare as ts
        pro = ts.pro_api(TUSHARE_TOKEN)
        s = f'{code}.SZ' if code.startswith('3') else f'{code}.SH'
        df = pro.daily(ts_code=s)
        if not df.empty:
            return float(df.iloc[0]['close']), float(df.iloc[0]['pct_chg'])
    except:
        pass
    return None, None

# ============ 主程序 ============

def main():
    results = []
    up = down = flat = 0
    
    print("=== 获取股票数据 ===")
    
    for code, market, name, shares, cost in STOCKS:
        price, pct = None, None
        source = ""
        
        # 1. 雪球 - 加延迟
        time.sleep(0.5)  # 避免太快被限流
        symbol = f'HK{code}' if market == 'hk' else (f'SH{code}' if market == 'sh' else f'SZ{code}')
        price, pct = get_xueqiu(symbol)
        if price:
            source = "雪球"
        
        # 2. 雪球失败，新浪
        if price is None:
            time.sleep(0.3)
            price, pct = get_sina(code, market)
            if price:
                source = "新浪"
        
        # 3. 新浪也失败，tushare
        if price is None:
            time.sleep(0.3)
            price, pct = get_tushare(code)
            if price:
                source = "tushare"
        
        if price:
            results.append((name, code, price, pct, cost, shares, source))
            if pct > 0: up += 1
            elif pct < 0: down += 1
            else: flat += 1
            print(f"{name}: {source} {price:.2f} {pct:+.2f}%")
        else:
            print(f"{name}: 获取失败")
    
    # 汇总
    if results:
        total_market = sum(r[2]*r[5] for r in results)
        total_cost = sum(r[4]*r[5] for r in results)
        total_profit = total_market - total_cost
        
        print(f"\n=== SUMMARY ===")
        print(f"total_market:{total_market:.2f}")
        print(f"total_profit:{total_profit:.2f}")
        print(f"total_profit_pct:{total_profit/total_cost*100:.2f}")
        print(f"up:{up} down:{down} flat:{flat}")

if __name__ == "__main__":
    main()
