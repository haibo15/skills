"""
列出所有缺少完整业务档案的股票，生成JSON清单
"""
import json
from pathlib import Path

reports_dir = Path(r'D:\openclaw_workspace\skills\multi-agent-research\reports')

missing_bp = []

for d in reports_dir.iterdir():
    if not d.is_dir():
        continue
    
    # 找到研报文件
    report_files = list(d.glob('reports/*.md'))
    if not report_files:
        continue
    
    # 检查研报中的 {{#if business_profile_available}} 块
    content = report_files[0].read_text(encoding='utf-8')
    import re
    m = re.search(r'\{\{#if business_profile_available\}\}(.*?)\{\{/if\}\}', content, re.DOTALL)
    
    if not m or len(m.group(1)) < 200:
        # 缺少完整BP
        stock_code = d.name.split('_')[0]
        stock_name = '_'.join(d.name.split('_')[1:])
        missing_bp.append({
            'code': stock_code,
            'name': stock_name,
            'market': 'SH' if stock_code.startswith('SH') else 'SZ' if stock_code.startswith('SZ') else 'BJ',
            'dir': d.name
        })

# 按市场+代码排序
missing_bp.sort(key=lambda x: (x['market'], x['code']))

# 写入JSON文件
output = {
    'total': len(missing_bp),
    'missing_count': len(missing_bp),
    'missing_stocks': missing_bp
}

json_file = Path(r'D:\openclaw_workspace\temp\missing_bp_stocks.json')
with json_file.open('w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"缺失BP股票总数: {len(missing_bp)}")
print(f"清单已写入: {json_file}")

# 统计
shanghai = [s for s in missing_bp if s['market'] == 'SH']
shenzhen = [s for s in missing_bp if s['market'] == 'SZ']
beijing = [s for s in missing_bp if s['market'] == 'BJ']
print(f"沪市: {len(shanghai)}, 深市: {len(shenzhen)}, 北交所: {len(beijing)}")
