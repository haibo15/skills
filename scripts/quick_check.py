import json, sys
m = json.load(open(r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json', encoding='utf-8'))
s = m['stocks']
complete = sum(1 for v in s.values() if v.get('profile_complete'))
print('Complete:', complete, file=sys.stdout)
print('Last updated:', m.get('last_updated'), file=sys.stdout)
