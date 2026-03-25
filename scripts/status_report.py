import json
with open(r'D:\openclaw_workspace\skills\multi-agent-research\reports\batch_manifest.json', encoding='utf-8') as f:
    m = json.load(f)

stocks = m.get('stocks', {})
complete = sum(1 for i in stocks.values() if i.get('status') == 'completed' and i.get('profile_complete'))
llm_filled = sum(1 for i in stocks.values() if i.get('status') == 'completed' and not i.get('profile_complete'))
failed = sum(1 for i in stocks.values() if i.get('status') == 'failed')
pending = sum(1 for i in stocks.values() if i.get('status') == 'pending')
total = len(stocks)
print(f"Total stocks: {total}")
print(f"Completed: {complete + llm_filled}")
print(f"  - Complete (LLM wrote): {complete}")
print(f"  - Filled by LLM (no search): {llm_filled}")
print(f"Failed: {failed}")
print(f"Pending: {pending}")
