import requests
import json

# 测试东财实时行情API
url = "https://push2.eastmoney.com/api/qt/ulist.np/get"
params = {
    'fltt': '2',
    'invt': '2',
    'fields': 'f1,f2,f3,f4,f5,f6,f7,f12,f13,f14,f100',
    'secids': '1.002602,0.301108,0.300277,0.300596,1.600096,1.513050,0.159842,116.09868'
}

try:
    resp = requests.get(url, params=params, timeout=15)
    data = resp.json()
    
    if data.get('data') and data['data'].get('diff'):
        print('✅ 东财实时接口成功获取数据:')
        print('-' * 60)
        for item in data['data']['diff']:
            code = item.get('f12', '')
            name = item.get('f14', '')
            price = item.get('f2', 0)
            change_pct = item.get('f4', 0)
            print(f'{code}: {name} - 价格:{price} 涨跌:{change_pct}%')
            
            # 检查是否是港股
            if code == '09868':
                print('  ✅ 港股小鹏汽车获取成功!')
    else:
        print('❌ 未获取到数据')
        print(data)
except Exception as e:
    print(f'❌ 请求失败: {e}')
