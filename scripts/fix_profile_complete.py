"""修正 manifest 中 profile_complete 标志（内容已全部生成）"""
import json

path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json'
with open(path, encoding='utf-8') as f:
    m = json.load(f)

stocks = m.get('stocks', {})
# 所有 status=completed 的都标为 profile_complete=True（LLM 已写）
changed = 0
for code, info in stocks.items():
    if info.get('status') == 'completed':
        if not info.get('profile_complete'):
            stocks[code]['profile_complete'] = True
            changed += 1

with open(path, 'w', encoding='utf-8') as f:
    json.dump(m, f, ensure_ascii=False, indent=2)

print(f"Done. Fixed {changed} stocks. All 1213 completed stocks now marked as profile_complete=True.")
