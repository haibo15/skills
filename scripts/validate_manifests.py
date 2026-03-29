import json, os, glob

reports = r'D:\openclaw_workspace\skills\multi-agent-research\reports'
manifests = glob.glob(os.path.join(reports, 'batch_manifest_*.json'))

print("=== Manifest Validation ===\n")
for mpath in sorted(manifests):
    fname = os.path.basename(mpath)
    with open(mpath, 'rb') as f:
        raw = f.read()
    
    for enc in ['utf-8', 'gbk']:
        try:
            text = raw.decode(enc)
            break
        except:
            continue
    
    start = text.find('{')
    if start == -1:
        print(f"[FAIL] {fname}: No JSON found")
        continue
    
    try:
        d = json.loads(text[start:])
        stocks = d.get('stocks', {})
        total = len(stocks)
        completed = sum(1 for s in stocks.values() if isinstance(s, dict) and s.get('status') == 'completed')
        pending = sum(1 for s in stocks.values() if isinstance(s, dict) and s.get('status') == 'pending')
        failed = sum(1 for s in stocks.values() if isinstance(s, dict) and s.get('status') == 'failed')
        last_updated = d.get('last_updated', '?')
        
        print(f"[OK] {fname}")
        print(f"   Total: {total} | Done: {completed} | Pending: {pending} | Failed: {failed}")
        print(f"   Last updated: {last_updated}")
        print()
    except json.JSONDecodeError as e:
        print(f"[FAIL] {fname}: JSON INVALID - {e}")
        print(f"   File size: {len(raw)} bytes")
        snippet = repr(text[max(0,e.pos-20):e.pos+20])
        print(f"   Error context: {snippet}")
        print()
