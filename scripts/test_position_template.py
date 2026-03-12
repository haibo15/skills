#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试每日持仓模板"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 测试数据（模拟今天的数据）
data = {
    'date': '2026-03-12',
    'weekday': '周四',
    'total_market': '103.81',
    'total_profit': '+30.53',
    'total_profit_pct': '+41.7%',
    'up_count': '2',
    'down_count': '6',
    'flat_count': '0',
    'stock_details': '''### 世纪华通 (002602)
- 现价：17.28元 | 涨跌：-2.54%
- 成本：19.91元 | 浮盈亏：-13.21%
- 判断：到纪律位附近 | 动作：先处理

### 小鹏汽车-W (09868.HK)
- 现价：76.75港币 | 涨跌：+2.13%
- 成本：63.83港币 | 浮盈亏：+20.24%
- 判断：利润丰厚 | 动作：该减一部分

### 券商ETF (159842)
- 现价：1.067元 | 涨跌：0.00%
- 成本：1.110元 | 浮盈亏：-3.87%
- 判断：继续持有 | 动作：拿着''',
    'stock_summary': '世纪华通-13%、小鹏汽车+20%、券商ETF-4%...',
    'to_sell': '世纪华通',
    'to_reduce': '小鹏汽车',
    'to_hold': '券商ETF、云天化、中概互联',
    'no_buy': '洁雅股份',
    'conclusion': '世纪华通触发12%止损线，需处理；小鹏汽车盈利丰厚可考虑减仓'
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

# 测试3个模板
print("=" * 60)
print("📱 飞书版 (daily-position-feishu.md)")
print("=" * 60)
feishu_tmpl = load_template('daily-position-feishu')
print(render(feishu_tmpl, **data))

print("\n" + "=" * 60)
print("📋 wolai版 (daily-position-wolai.md)")
print("=" * 60)
wolai_tmpl = load_template('daily-position-wolai')
print(render(wolai_tmpl, **data))

print("\n" + "=" * 60)
print("💾 memory版 (daily-position-memory.md)")
print("=" * 60)
memory_tmpl = load_template('daily-position-memory')
print(render(memory_tmpl, **data))
