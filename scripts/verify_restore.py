"""验证恢复结果：随机抽3只股票检查"""
import random
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

import restore_bp_from_reports as r

reports_dir = Path(r'D:\openclaw_workspace\skills\multi-agent-research\reports')
stock_dirs = [d for d in reports_dir.iterdir() if d.is_dir()]
samples = random.sample(stock_dirs, 3)

for stock_dir in samples:
    print(f"\n{'='*50}")
    print(f"股票: {stock_dir.name}")
    
    # 检查BP文件
    bp_dir = stock_dir / 'business_profile'
    bp_files = list(bp_dir.glob('*.md'))
    
    if bp_files:
        bp_content = bp_files[0].read_text(encoding='utf-8')
        print(f"BP文件: {bp_files[0].name}")
        print(f"BP大小: {len(bp_content)} 字符")
        print(f"骨架标记: {'有' if '_（待研究填写）_' in bp_content else '无'}")
        # 显示核心业务描述部分
        lines = bp_content.split('\n')
        for i, line in enumerate(lines):
            if '核心业务一句话描述' in line:
                # 下一行有实际内容
                if i+1 < len(lines):
                    next_line = lines[i+1].strip()
                    if next_line and '_' not in next_line and '（待' not in next_line:
                        print(f"核心业务: {next_line[:60]}...")
                break
    else:
        print("无BP文件")
