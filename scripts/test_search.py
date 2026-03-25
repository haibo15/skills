import sys, json
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')

from coordinator.phase0 import _run_mcporter_search

print("Testing mcporter search...")
r, failed = _run_mcporter_search("广聚能源 2025年 业绩 营收 净利润", timeout=20)
print(f"failed={failed}, result_count={len(r)}")
if r:
    for item in r[:3]:
        print(f"  Title: {item.get('title','')[:80]}")
        print(f"  Snippet: {item.get('content','')[:100]}")
        print()
else:
    print("  No results returned!")
