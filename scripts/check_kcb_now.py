import json, os, glob

reports = r'D:\openclaw_workspace\skills\multi-agent-research\reports'
for fname in os.listdir(reports):
    if fname.startswith('batch_manifest_') and fname.endswith('.json'):
        fpath = os.path.join(reports, fname)
        with open(fpath, 'rb') as f:
            raw = f.read()
        text = raw.decode('utf-8', errors='replace')
        if '688' in text and '科创板' in text:
            start = text.find('{')
            d = json.loads(text[start:])
            stocks = d.get('stocks', {})
            total = len(stocks)
            completed = sum(1 for s in stocks.values() if isinstance(s, dict) and s.get('status') == 'completed')
            pending = sum(1 for s in stocks.values() if isinstance(s, dict) and s.get('status') == 'pending')
            last = d.get('last_updated', '?')
            print(f"File: {fname}")
            print(f"  Total={total} Done={completed} Pending={pending}")
            print(f"  Last updated: {last}")
            done_list = [(code, info.get('name','?')) for code, info in stocks.items() if info.get('status')=='completed']
            print(f"  Last 5 completed: {done_list[-5:]}")
