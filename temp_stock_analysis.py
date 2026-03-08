# -*- coding: utf-8 -*-
import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import tushare as ts
import pandas as pd

pro = ts.pro_api(os.environ['TUSHARE_TOKEN'])
ts_code = '600313.SH'

print("="*50)
print("农发种业(600313) 股票分析报告")
print("="*50)

# Daily行情
try:
    daily = pro.daily(ts_code=ts_code, start_date='20260101', end_date='20260308')
    if not daily.empty:
        latest = daily.iloc[0]
        prev = daily.iloc[1] if len(daily) > 1 else latest
        print(f"\n【最新行情】(2026-03-06)")
        print(f"  收盘价: {latest['close']:.2f} 元")
        print(f"  涨跌幅: {latest['pct_chg']:.2f}%")
        print(f"  涨跌额: {latest['change']:.2f}")
        print(f"  成交量: {latest['vol']/10000:.2f} 万手")
        print(f"  成交额: {latest['amount']/10000:.2f} 万元")
        print(f"  最高: {latest['high']:.2f}")
        print(f"  最低: {latest['low']:.2f}")
        print(f"  开盘: {latest['open']:.2f}")
except Exception as e:
    print('DAILY_ERR:', str(e))

# daily_basic
try:
    db = pro.daily_basic(ts_code=ts_code, start_date='20260101', end_date='20260308')
    if not db.empty:
        latest = db.iloc[0]
        print(f"\n【市值数据】")
        print(f"  总市值: {latest['total_mv']/10000:.2f} 亿元")
        print(f"  流通市值: {latest['circ_mv']/10000:.2f} 亿元")
        print(f"  换手率: {latest['turnover_rate']:.2f}%")
except Exception as e:
    print('DB_ERR:', str(e))

# stock_basic
try:
    sb = pro.stock_basic(ts_code=ts_code)
    if not sb.empty:
        row = sb.iloc[0]
        print(f"\n【公司基本信息】")
        print(f"  股票名称: {row['name']}")
        print(f"  所属行业: {row['industry']}")
        print(f"  上市日期: {row['list_date']}")
except Exception as e:
    print('SB_ERR:', str(e))

# stock_company
try:
    sc = pro.stock_company(exchange='SSE')
    row = sc[sc['ts_code'] == ts_code].iloc[0] if not sc[sc['ts_code'] == ts_code].empty else None
    if row is not None:
        print(f"\n【主营业务】")
        print(f"  {row['business_scope'][:300]}...")
except Exception as e:
    print('SC_ERR:', str(e))

# fina_indicator
try:
    fi = pro.fina_indicator(ts_code=ts_code, start_date='20240101', end_date='20260308')
    if not fi.empty:
        latest = fi.iloc[0]
        print(f"\n【财务指标】(2025年三季报)")
        print(f"  ROE(净资产收益率): {latest['roe']:.2f}%")
        print(f"  毛利率: {latest['grossprofit_margin']:.2f}%")
        print(f"  净利率: {latest['netprofit_margin']:.2f}%")
        print(f"  资产负债率: {latest['debt_to_assets']:.2f}%")
except Exception as e:
    print('FI_ERR:', str(e))

print("\n" + "="*50)
