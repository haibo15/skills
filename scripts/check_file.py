import os
path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\SZ000010_美丽生态\business_profile\SZ000010_美丽生态.md'
if os.path.exists(path):
    content = open(path, encoding='utf-8', errors='replace').read()
    print(f"Length: {len(content)}")
    print("--- First 1500 chars ---")
    print(content[:1500])
    print("--- Last 500 chars ---")
    print(content[-500:])
else:
    print(f"File not found: {path}")
