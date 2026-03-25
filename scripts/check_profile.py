import os, glob, json

base = r'D:\openclaw_workspace\skills\multi-agent-research\reports'
manifest_path = os.path.join(base, 'batch_manifest.json')

with open(manifest_path, encoding='utf-8') as f:
    m = json.load(f)

stocks = m.get('stocks', {})

# Check 5 completed stocks
checked = 0
skeleton_count = 0
for code, info in stocks.items():
    if info.get('status') != 'completed':
        continue
    name = info.get('name', code)
    # Find the directory
    candidates = glob.glob(os.path.join(base, f'*_{name}', 'business_profile', '*.md'))
    if not candidates:
        continue
    md_path = candidates[0]
    with open(md_path, encoding='utf-8', errors='replace') as f:
        content = f.read()
    # Check if it's a skeleton (no content beyond the main table)
    has_core_business = '核心业务一句话' in content and len(content) > 2000
    is_skeleton = '（待研究填写）' in content or len(content) < 1500
    status = '骨架' if is_skeleton else '完整' if has_core_business else '未知'
    print(f"{code} ({name}): {status}, len={len(content)}, path={os.path.basename(os.path.dirname(md_path))}")
    checked += 1
    if is_skeleton:
        skeleton_count += 1
    if checked >= 10:
        break

print(f"\n骨架: {skeleton_count}/{checked}")
