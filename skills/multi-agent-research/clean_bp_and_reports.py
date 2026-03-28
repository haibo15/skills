# -*- coding: utf-8 -*-
"""
清理BP源文件和研报中的骨架内容。

BP清理策略：
- 找到第二个 # 公司业务档案： 标题（双文档拼接）
- 保留从第二个文档开始的所有内容
- 对单文档文件，清理占位符文本

使用方法：
    python clean_bp_and_reports.py
"""
import os, re, json

REPORTS_BASE = r'D:\openclaw_workspace\skills\multi-agent-research\reports'
HEADER_RE = re.compile(r'# \u516c\u53f8\u4e1a\u52a1\u6863\u6848\uff1a')

def load_missing_stocks():
    path = r'D:\openclaw_workspace\temp\missing_bp_stocks.json'
    with open(path, encoding='utf-8') as f:
        return json.load(f)['missing_stocks']

def clean_placeholders(content):
    """清理占位符文本"""
    content = re.sub(r'\n*_\u8bf7\u5206\u6790\u5e08\u586b\u5199_\n*', '\n', content)
    content = re.sub(r'\n*_\uff08\u5f85\u7814\u7a76\u586b\u5199\uff09_\n*', '\n', content)
    content = re.sub(r'\n*_\uff08\u5f85\u8054\u7f51\u641c\u7d22\u8865\u586b\uff09_\n*', '\n', content)
    content = re.sub(r'\n*_\uff08\u65e0 Tushare \u6570\u636e\uff09_\n*', '\n', content)
    content = re.sub(r'\n*_\uff08\u65e0\u6570\u636e\uff09_\n*', '\n', content)
    content = re.sub(r'\n+', '\n', content)
    return content.strip() + '\n' if content.strip() else content

def clean_bp_file(bp_path):
    """清理BP文件"""
    with open(bp_path, 'r', encoding='utf-8') as f:
        content = f.read()
    original = content

    matches = list(HEADER_RE.finditer(content))
    if len(matches) >= 2:
        # 双文档拼接：保留第二个文档
        content = content[matches[1].start():]
    else:
        # 单文档：只清理占位符
        pass

    content = clean_placeholders(content)
    if content != original:
        with open(bp_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return len(original) - len(content)
    return 0

def clean_report_file(report_path):
    """清理研报中的骨架BP内容"""
    with open(report_path, 'r', encoding='utf-8') as f:
        content = f.read()
    original = content

    for marker in ['\n## \U0001f3e0 公司业务档案\n', '\n## \U0001f3e0 公司业务档案']:
        idx = content.find(marker)
        if idx >= 0:
            break
    else:
        return 0

    remaining = content[idx + 4:]
    dash_match = re.search(r'\n---\n(?=\n## [^\n])', remaining)
    if not dash_match:
        return 0

    bp_section_end = idx + 4 + dash_match.end()
    bp_section = content[idx:dash_match.start()]

    has_placeholder = (
        '_(\u5f85\u7814\u7a76\u586b\u5199)_' in bp_section or
        '_\uff08\u5f85\u8054\u7f51\u641c\u7d22\u8865\u586b\uff09_' in bp_section or
        '\u7814\u7a76\u7f6e\u4fe1\u5ea6\uff1a50' in bp_section or
        '\u7814\u7a76\u7f6e\u4fe1\u5ea6\uff1a60' in bp_section
    )
    if not has_placeholder:
        return 0

    content = content[:idx] + content[bp_section_end:]
    content = re.sub(r'\n{3,}', '\n\n', content)
    if content != original:
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return len(original) - len(content)
    return 0

# 主流程
if __name__ == '__main__':
    import sys
    if os.path.exists(r'D:\openclaw_workspace\temp\missing_bp_stocks.json'):
        stocks = load_missing_stocks()
        print(f"Loaded {len(stocks)} stocks from missing_bp_stocks.json\n")
        for s in stocks:
            bp_dir = os.path.join(REPORTS_BASE, s['dir'], 'business_profile')
            if os.path.isdir(bp_dir):
                for fn in os.listdir(bp_dir):
                    if not fn.endswith('.md'): continue
                    removed = clean_bp_file(os.path.join(bp_dir, fn))
                    if removed > 0:
                        print(f"  [BP] {s['code']}: -{removed} chars")
            reports_dir = os.path.join(REPORTS_BASE, s['dir'], 'reports')
            if os.path.isdir(reports_dir):
                for fn in os.listdir(reports_dir):
                    if not fn.endswith('.md'): continue
                    removed = clean_report_file(os.path.join(reports_dir, fn))
                    if removed > 0:
                        print(f"  [RP] {s['code']}: -{removed} chars")
        print("\nDone.")
    else:
        # 全量扫描
        print("Scanning all reports...")
        for folder in os.listdir(REPORTS_BASE):
            reports_dir = os.path.join(REPORTS_BASE, folder, 'reports')
            bp_dir = os.path.join(REPORTS_BASE, folder, 'business_profile')
            if os.path.isdir(bp_dir):
                for fn in os.listdir(bp_dir):
                    if not fn.endswith('.md'): continue
                    removed = clean_bp_file(os.path.join(bp_dir, fn))
                    if removed > 0:
                        print(f"  [BP] {folder}: -{removed} chars")
            if os.path.isdir(reports_dir):
                for fn in os.listdir(reports_dir):
                    if not fn.endswith('.md'): continue
                    removed = clean_report_file(os.path.join(reports_dir, fn))
                    if removed > 0:
                        print(f"  [RP] {folder}: -{removed} chars")
        print("\nDone.")
