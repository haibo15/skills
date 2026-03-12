import sys
sys.path.insert(0, '.')
from monitor import StockAlert
import json

monitor = StockAlert()

# 读取watchlist
with open('D:/openclaw_workspace/skills/stock-monitor/watchlist.json', 'r', encoding='utf-8') as f:
    watchlist = json.load(f)

print('测试东财实时接口获取行情...')
print(f'共 {len(watchlist)} 只股票')
print('-' * 50)

results = monitor.fetch_eastmoney_realtime(watchlist)

print(f'成功获取 {len(results)} 只股票行情:')
print('-' * 50)

for code, data in results.items():
    name = data.get('name', code)
    price = data.get('price', 0)
    prev = data.get('prev_close', 0)
    if prev > 0:
        change = (price - prev) / prev * 100
        print(f'{code}: {name} - 价格:{price:.2f} 昨收:{prev:.2f} 涨跌:{change:+.2f}%')
    else:
        print(f'{code}: {name} - 价格:{price:.2f}')

# 检查港股
if '09868' in results:
    print('-' * 50)
    print('✅ 港股小鹏汽车获取成功!')
else:
    print('-' * 50)
    print('❌ 港股小鹏汽车未获取到')
