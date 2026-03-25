import json, sys
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')

with open(r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json', encoding='utf-8') as f:
    m = json.load(f)

stocks = m.get('stocks', {})
incomplete = [(code, info) for code, info in stocks.items()
              if info.get('status') == 'completed' and not info.get('profile_complete')]

print(f'档案骨架只需补 Phase0 的股票: {len(incomplete)} 只')
for code, info in incomplete[:10]:
    print(f'  {code} : {info.get("name","")}')
