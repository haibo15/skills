# -*- coding: utf-8 -*-
import os
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import tushare as ts
import pandas as pd

pro = ts.pro_api(os.environ['TUSHARE_TOKEN'])
ts_code = '600313.SH'

# income - 利润表
print("="*50)
print("【利润表数据】")
print("="*50)
try:
    inc = pro.income(ts_code=ts_code, start_date='20240101', end_date='20260308')
    if not inc.empty:
        inc = inc.sort_values('end_date', ascending=False)
        latest = inc.iloc[0]
        print(f"报告期: {latest['end_date']}")
        print(f"营业收入: {latest['revenue']/100000000:.2f} 亿元")
        print(f"净利润: {latest['netprofit']/100000000:.2f} 亿元")
        print(f"扣非净利润: {latest['deducted_profit']/100000000:.2f} 亿元")
except Exception as e:
    print('INCOME_ERR:', str(e))

# 近年财务数据
print("\n" + "="*50)
print("【近三年主要财务数据】")
print("="*50)
try:
    fi = pro.fina_indicator(ts_code=ts_code)
    if not fi.empty:
        fi = fi.sort_values('end_date', ascending=False).head(5)
        for _, row in fi.iterrows():
            print(f"\n{row['end_date']}:")
            print(f"  ROE: {row['roe']:.2f}%")
            rev = row.get('revenue')
            if pd.notna(rev):
                print(f"  营收: {rev/100000000:.2f}亿")
            else:
                print(f"  营收: N/A")
except Exception as e:
    print('FI_ERR:', str(e))

# 十大股东
print("\n" + "="*50)
print("【十大股东】")
print("="*50)
try:
    holders = pro.top10_holders(ts_code=ts_code, end_date='20250331')
    if not holders.empty:
        holders = holders.head(10)
        for _, row in holders.iterrows():
            print(f"  {row['holder_name']}: {row['hold_ratio']:.2f}%")
except Exception as e:
    print('HOLDERS_ERR:', str(e))

# 机构持仓
print("\n" + "="*50)
print("【机构持仓(2025Q3)】")
print("="*50)
try:
    inst = pro.top10_holders(ts_code=ts_code, end_date='20250930')
    if not inst.empty:
        inst_total = inst[inst['holder_name'].str.contains('基金|保险|社保|券商', na=False)]
        if not inst_total.empty:
            print(f"  机构持股合计: {inst_total['hold_ratio'].sum():.2f}%")
        else:
            print("  暂无机构持仓数据")
except Exception as e:
    print('INST_ERR:', str(e))

print("\n" + "="*50)
