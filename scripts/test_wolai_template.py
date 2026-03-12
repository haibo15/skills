#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试每日持仓模板"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 测试数据
data = {
    'date': '2026-03-12',
    'weekday': '周四',
    'total_market': '103.81',
    'total_profit': '+30.53',
    'total_profit_pct': '+41.7%',
    'up_count': '2',
    'down_count': '6',
    'flat_count': '0',
    'stock_details': '''📊 持仓明细

世纪华通 (002602)
- 现价17.28元，涨跌-2.54%，成本19.91元，浮亏-13.21%
- 判断：到纪律位附近 | 动作：先处理

洁雅股份 (301108)
- 现价31.04元，涨跌-0.48%，成本32.77元，浮亏-5.27%
- 判断：还在 | 动作：继续拿着

海联讯 (300277)
- 现价22.76元，涨跌-4.93%，成本23.08元，浮亏-1.40%
- 判断：还在 | 动作：继续拿着

利安隆 (300596)
- 现价49.48元，涨跌-0.96%，成本51.18元，浮亏-3.32%
- 判断：还在 | 动作：继续拿着

云天化 (600096)
- 现价41.99元，涨跌+1.92%，成本42.27元，浮亏-0.67%
- 判断：今天最强 | 动作：继续拿着

中概互联 (513050)
- 现价1.29元，涨跌0.00%，成本1.33元，浮亏-2.93%
- 判断：还在 | 动作：继续拿着

券商ETF (159842)
- 现价1.067元，涨跌0.00%，成本1.11元，浮亏-3.87%
- 判断：还在 | 动作：继续拿着

小鹏汽车-W (09868.HK)
- 现价76.75港币，涨跌+2.13%，成本63.83港币，浮盈+20.24%
- 判断：利润丰厚 | 动作：该减一部分''',
    'to_sell': '世纪华通',
    'to_reduce': '小鹏汽车',
    'to_hold': '洁雅股份、海联讯、利安隆、云天化、中概互联、券商ETF',
    'conclusion': '世纪华通触发12%止损线需关注；小鹏汽车盈利丰厚可考虑减仓；其他持仓整体稳定'
}

# 读取模板
def load_template(name):
    with open(f'D:/openclaw_workspace/templates/{name}.md', 'r', encoding='utf-8') as f:
        return f.read()

# 替换占位符
def render(template, **kwargs):
    result = template
    for key, value in kwargs.items():
        result = result.replace(f'{{{{{key}}}}}', str(value))
    return result

# 测试 wolai 模板
print("=" * 60)
print("📋 wolai版 (daily-position-wolai.md)")
print("=" * 60)
wolai_tmpl = load_template('daily-position-wolai')
print(render(wolai_tmpl, **data))
