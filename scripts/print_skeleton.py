"""打印骨架文件的逐行内容"""
skeleton_path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\SZ000010_美丽生态\business_profile\SZ000010_美丽生态.md'

with open(skeleton_path, 'rb') as f:
    raw = f.read()

content = raw.decode('utf-8', errors='replace')
lines = content.split('\n')
print(f"Total lines: {len(lines)}")
for i, line in enumerate(lines):
    print(f"{i:3d}: {repr(line)}")
