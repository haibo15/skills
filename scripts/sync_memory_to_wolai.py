#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量同步 memory 到 wolai"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import re

# wolai 页面 ID
PAGE_ID = "wQYRXYTeMGAUmSrVeMZiz7"

# 要同步的文件列表（按日期倒序）
files = [
    "2026-03-11.md",
    "2026-03-09.md", 
    "2026-03-08.md",
    "2026-03-07.md",
    "2026-03-06.md",
    "2026-03-05.md",
    "2026-03-04.md",
    "2026-03-03.md",
    "2026-03-01.md",
    "2026-02-28.md",
    "2026-02-27.md",
]

# 日期映射
date_map = {
    "2026-03-11": ("2026-03-11", "周三"),
    "2026-03-09": ("2026-03-09", "周一"),
    "2026-03-08": ("2026-03-08", "周一"),
    "2026-03-07": ("2026-03-07", "周六"),
    "2026-03-06": ("2026-03-06", "周五"),
    "2026-03-05": ("2026-03-05", "周四"),
    "2026-03-04": ("2026-03-04", "周三"),
    "2026-03-03": ("2026-03-03", "周二"),
    "2026-03-01": ("2026-03-01", "周日"),
    "2026-02-28": ("2026-02-28", "周六"),
    "2026-02-27": ("2026-02-27", "周五"),
}

# 提取各部分内容的函数
def extract_section(content, section_name):
    """提取指定章节内容"""
    # 匹配 ## 📈 股票 或 ## 📧 邮件 等
    pattern = rf"## {section_name}\s*\n(.*?)(?=## |\Z)"
    match = re.search(pattern, content, re.DOTALL)
    if match:
        text = match.group(1).strip()
        # 清理 markdown 格式
        text = re.sub(r'### ', '', text)  # 移除三级标题
        text = re.sub(r'^- ', '', text, flags=re.MULTILINE)  # 移除列表符号
        text = re.sub(r'\[ \] ', '', text)  # 移除待办勾选
        text = text.replace('\n', '; ')  # 换行变分号
        text = re.sub(r'\s+', ' ', text)  # 多个空格变一个
        return text if text else "（无）"
    return "（无）"

def extract_summary(content):
    """提取一句话概要"""
    pattern = r"## 【一句话概要】\s*\n(.*?)(?:\n|---\n)"
    match = re.search(pattern, content)
    if match:
        return match.group(1).strip()
    return "无"

def extract_todo(content):
    """提取待办事项"""
    pattern = r"## ✅ 待办\s*\n(.*?)(?:\Z)"
    match = re.search(pattern, content, re.DOTALL)
    if match:
        text = match.group(1).strip()
        # 提取待办项
        items = re.findall(r'\[.?\]\s*(.+)', text)
        if items:
            return "; ".join([f"[ ] {item.strip()}" for item in items])
    return "（无）"

# 读取并转换每个文件
results = []
for filename in files:
    filepath = f"D:/openclaw_workspace/memory/{filename}"
    if not os.path.exists(filepath):
        print(f"跳过: {filename} (不存在)")
        continue
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    date, weekday = date_map.get(filename.replace(".md", ""), ("未知", "周四"))
    summary = extract_summary(content)
    stock = extract_section(content, "📈 股票")
    email = extract_section(content, "📧 邮件")
    tools = extract_section(content, "🛠️ 工具/Skills")
    other = extract_section(content, "📝 其他")
    todo = extract_todo(content)
    
    wolai_format = f"{date} {weekday} | {summary}\n\n📈 股票：{stock}\n📧 邮件：{email}\n🛠️ 工具：{tools}\n📝 其他：{other}\n\n✅ 待办：{todo}"
    
    results.append(wolai_format)
    print(f"✅ 转换完成: {filename}")

print("\n开始同步到 wolai...")

# 同步到 wolai
for i, content in enumerate(results):
    print(f"\n[{i+1}/{len(results)}] 同步 {files[i]}...")
    import subprocess
    result = subprocess.run(
        ['node', 'D:/openclaw_workspace/skills/wolai/scripts/create-blocks.js', PAGE_ID, content],
        capture_output=True,
        text=True,
        timeout=30,
        encoding='utf-8'
    )
    if result.returncode == 0:
        print(f"  ✅ 成功")
    else:
        print(f"  ❌ 失败: {result.stderr[:100]}")

print("\n🎉 全部完成!")
