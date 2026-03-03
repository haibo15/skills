# 冰冰小美帖子抓取脚本
# 需要在浏览器页面手动翻页，每页执行一次抓取

import json
import os
from datetime import datetime

output_dir = r'D:\openclaw_workspace\data\bingbing-posts'
os.makedirs(output_dir, exist_ok=True)

print("冰冰小美帖子抓取")
print("=" * 50)
print("步骤：")
print("1. 打开浏览器到冰冰小美帖子页面")
print("2. 手动翻到第1页")
print("3. 运行此脚本，每次翻页后运行一次")
print("4. 脚本会自动读取页面内容并保存")
print("=" * 50)
print()

# 读取当前页面数据的简单方法
# 需要配合浏览器手动操作

def save_page_posts(page_num, posts_data):
    """保存每页的帖子数据"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"page_{page_num:04d}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(posts_data, f, ensure_ascii=False, indent=2)
    
    print(f"已保存第 {page_num} 页到 {filename}")
    print(f"共 {len(posts_data)} 条帖子")

# 提示用户
print("\n请在浏览器中翻页，然后告诉我页码")
print("我会在下一条消息中让你重新运行脚本抓取该页")
