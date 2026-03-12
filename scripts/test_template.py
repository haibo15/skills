#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试模板发送 - 飞书/wolai"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import json
from datetime import datetime

# 读取模板
def load_template(name):
    with open(f'D:/openclaw_workspace/templates/{name}.md', 'r', encoding='utf-8') as f:
        return f.read()

# 填充数据
def render(template, **kwargs):
    result = template
    for key, value in kwargs.items():
        result = result.replace(f'{{{{{key}}}}}', str(value))
    return result

# 测试数据
data = {
    'date': '2026-03-12',
    'weekday': '周四',
    'summary': '今天主要测试模板发送功能～',
    'stock_content': '📉 世纪华通 -2.3%，浮亏1.2万\n📈 券商ETF +0.8%，浮盈800',
    'email_content': '📬 收到项目申报邮件（工信厅）',
    'tools_content': '🛠️ 创建了统一模板系统（3套模板）',
    'other_content': '无',
    'todo_content': '- [ ] 3月17日14:00 提醒任务',
    'conclusion': '模板测试成功！'
}

# 渲染模板
feishu_tmpl = load_template('feishu')
wolai_tmpl = load_template('wolai')

feishu_content = render(feishu_tmpl, **data)
wolai_content = render(wolai_tmpl, **data)

print("=" * 50)
print("飞书内容：")
print("=" * 50)
print(feishu_content)
print("\n" + "=" * 50)
print("wolai内容：")
print("=" * 50)
print(wolai_content)
