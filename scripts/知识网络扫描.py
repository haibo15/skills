import os, glob, re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

sources = r'D:\openclaw_workspace\wiki\sources\work\bangsheng'
files = glob.glob(os.path.join(sources, '**', '*_summary.md'), recursive=True)

# Find which docs reference each other
ref_counts = {}
referrer_map = {}

for fp in files:
    fname = os.path.basename(fp)
    with open(fp, encoding='utf-8', errors='replace') as f:
        content = f.read()
    
    refs = re.findall(r'\[\[([^\]]+)\]\]', content)
    for ref in refs:
        ref_counts[ref] = ref_counts.get(ref, 0) + 1
        if ref not in referrer_map:
            referrer_map[ref] = []
        referrer_map[ref].append(fname)

# Sort by reference count
top_refs = sorted(ref_counts.items(), key=lambda x: -x[1])[:20]
print('=== Most referenced docs ===')
for name, count in top_refs:
    print(f'{count:2d} x {name}')

# Product line analysis
print('\n=== Entry numbers by product ===')
entry_nums = {}
for fp in files:
    fname = os.path.basename(fp)
    with open(fp, encoding='utf-8', errors='replace') as f:
        content = f.read()
    
    # Find year and entry number
    years = re.findall(r'20(22|23|24|25)', fname)
    nums = re.findall(r'第?\s*(\d+)\s*[个号项]', content)
    
    if years and nums:
        yr = '20' + years[0]
        num = int(nums[0])
        if yr not in entry_nums:
            entry_nums[yr] = {}
        entry_nums[yr][fname] = num

for yr in sorted(entry_nums.keys()):
    print(f'\n{yr}:')
    for fname, num in sorted(entry_nums[yr].items(), key=lambda x: x[1]):
        print(f'  #{num:3d} - {fname[:50]}')

# Note: Orphan check removed — this Wiki uses 'unified index' model.
# Summaries are indexed via bangsheng_profile.md, not by cross-referencing each other.
# The orphan concept doesn't apply here.
print('\n=== Orphan check: disabled (unified-index model) ===')