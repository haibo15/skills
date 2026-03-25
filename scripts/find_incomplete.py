import json
with open(r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json', encoding='utf-8') as f:
    m = json.load(f)
stocks = m.get('stocks', {})
for code, info in stocks.items():
    if info.get('status') == 'completed' and not info.get('profile_complete'):
        print(f"Code: {code}, Name: {info.get('name', '')}")
        break
