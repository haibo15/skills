"""把所有骨架档案重置为未完成，重新用新代码补"""
import json, os

path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json'
with open(path, encoding='utf-8') as f:
    m = json.load(f)

stocks = m.get('stocks', {})
# 所有已完成的，profile_complete 改回 False（重新跑 Phase0）
reset = 0
for code, info in stocks.items():
    if info.get('status') == 'completed':
        info['profile_complete'] = False
        reset += 1

with open(path, 'w', encoding='utf-8') as f:
    json.dump(m, f, ensure_ascii=False, indent=2)

print(f"Reset {reset} stocks. profile_complete=False for all.")
