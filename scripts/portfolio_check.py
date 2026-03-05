import os
import tushare as ts

# 硬编码token
token = '98be6009263e9623a94f30953f68c1f7642b4b218e270430ca082bda'

pro = ts.pro_api(token)

# 持仓列表 - 股票
stocks = {
    '600011.SH': '华能国际',
    '002602.SZ': '世纪华通',
    '002039.SZ': '黔源电力',
    '301108.SZ': '洁雅股份',
}

# ETF列表 - 使用 fund_daily 接口
etfs = {
    '513050.SH': '中概互联',
    '159842.SZ': '券商ETF'
}

print("=" * 60)
print("海波持仓 - 今日行情 (2026-03-05)")
print("=" * 60)

# 股票数据
print("\n【股票】")
for code, name in stocks.items():
    try:
        df = pro.daily(ts_code=code, trade_date='20260305')
        if not df.empty:
            row = df.iloc[0]
            print(f"{name:10s} ({code}): 收盘={row['close']:6.2f}, 涨跌={row['pct_chg']:+6.2f}%")
        else:
            print(f"{name:10s} ({code}): 无数据")
    except Exception as e:
        print(f"{name:10s} ({code}): 错误")

# ETF数据 - 使用 fund_daily 接口
print("\n【ETF】")
for code, name in etfs.items():
    try:
        df = pro.fund_daily(ts_code=code, trade_date='20260305')
        if not df.empty:
            row = df.iloc[0]
            print(f"{name:10s} ({code}): 收盘={row['close']:6.2f}, 涨跌={row['pct_chg']:+6.2f}%")
        else:
            print(f"{name:10s} ({code}): 无数据")
    except Exception as e:
        print(f"{name:10s} ({code}): 错误 - {str(e)[:40]}")
