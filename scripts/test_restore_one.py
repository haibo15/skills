"""测试：只恢复一只股票 (SH600483 福能股份)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import restore_bp_from_reports as r

stock_dir = Path(r'D:\openclaw_workspace\skills\multi-agent-research\reports\SH600483_福能股份')
success, msg = r.process_stock(stock_dir)
print(f"Result: {success}, {msg}")

if success:
    bp_file = stock_dir / 'business_profile' / 'SH600483_福能股份.md'
    if bp_file.exists():
        content = bp_file.read_text(encoding='utf-8')
        print(f"BP file size: {len(content)} chars")
        print(f"Has 骨架 markers: {'_（待研究填写）_' in content}")
