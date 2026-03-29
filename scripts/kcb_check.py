# -*- coding: utf-8 -*-
import sys, os, json
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')
from batch_runner.manifest import load_manifest, print_manifest_summary
from batch_runner.paths import SPLIT_MANIFESTS
# Load 科创板 manifest
manifest_path = SPLIT_MANIFESTS.get('科创板')
with open(manifest_path, 'r', encoding='utf-8') as f:
    data = json.load(f)
total = len(data.get('stocks', {}))
completed = sum(1 for v in data.get('stocks', {}).values() if v.get('status') == 'completed')
failed = sum(1 for v in data.get('stocks', {}).values() if v.get('status') == 'failed')
pending = sum(1 for v in data.get('stocks', {}).values() if v.get('status') == 'pending')
print(f'科创板 manifest: total={total}, completed={completed}, failed={failed}, pending={pending}')