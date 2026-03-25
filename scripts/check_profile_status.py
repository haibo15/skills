import json
m = json.load(open(r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json', encoding='utf-8'))
stocks = m.get('stocks', {})
incomplete = [(c, i) for c, i in stocks.items() if i.get('status') == 'completed' and not i.get('profile_complete')]
complete = [(c, i) for c, i in stocks.items() if i.get('status') == 'completed' and i.get('profile_complete')]
failed = [(c, i) for c, i in stocks.items() if i.get('status') == 'failed']
pending = [(c, i) for c, i in stocks.items() if i.get('status') == 'pending')]
print(f"Completed total: {len(complete)+len(incomplete)}")
print(f"  - Profile complete: {len(complete)}")
print(f"  - Profile skeleton: {len(incomplete)}")
print(f"Failed: {len(failed)}")
print(f"Pending: {len(pending)}")
print(f"Remaining to fill: {len(incomplete)}")
