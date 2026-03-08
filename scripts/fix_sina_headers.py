import re

# 读取文件
with open('D:/openclaw_workspace/skills/stock-monitor/scripts/monitor.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 找到session.headers.update那行，添加Referer
old = 'self.session.headers.update({"User-Agent": "Mozilla/5.0"})'

new = '''self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://finance.sina.com.cn/"
        })'''

content = content.replace(old, new)

# 写回
with open('D:/openclaw_workspace/skills/stock-monitor/scripts/monitor.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('修复完成')
