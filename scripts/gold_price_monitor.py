# 黄金价格监控脚本 v3 - 直接输出
# -*- coding: utf-8 -*-
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
from bs4 import BeautifulSoup
import re

URL = "https://chl.cn/huilv/?gold"

def fetch_gold_price():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    resp = requests.get(URL, headers=headers, timeout=10)
    resp.encoding = 'utf-8'
    soup = BeautifulSoup(resp.text, 'html.parser')
    text = soup.get_text()
    
    result = {}
    
    patterns = {
        '投资金条': r'投资金条\s*([\d.]+)\s*元/克',
        '足金首饰': r'足金首饰、摆件类\s*([\d.]+)\s*元/克',
        '金币金章': r'金币、金章类\s*([\d.]+)\s*元/克',
        '黄金回收': r'黄金回收价格\s*([\d.]+)\s*元/克',
        '上海金现货': r'1克黄金\s*=\s*([\d.]+)\s*元人民币'
    }
    
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        if match:
            result[key] = match.group(1) + " 元/克"
    
    return result

if __name__ == '__main__':
    data = fetch_gold_price()
    print("今日黄金价格")
    print("-" * 20)
    for k, v in data.items():
        print(f"{k}: {v}")
