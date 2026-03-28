"""
Restore business_profile source files from research reports.

从研报文件 (*/reports/*.md) 的 {{#if business_profile_available}}...{{/if}} 块中
提取完整的公司业务档案内容，写回对应股票目录的 business_profile/*.md 文件。

处理逻辑：
1. 找到研报中的 {{#if business_profile_available}}...{{/if}} 块
2. 在块内找到完整的BP分节（没有 _（待研究填写）_ 骨架标记的）
3. 将完整内容写入 business_profile/<code>_<name>.md
"""

import re
import sys
from pathlib import Path


def extract_complete_bp(block_content: str) -> str:
    """
    从 {{#if business_profile_available}} 块中提取完整的BP分节。
    BP分节以 "# 公司业务档案：" 开头，完整版没有 _（待研究填写）_ 骨架标记。
    """
    # 按 "# 公司业务档案：" 分割（这是完整BP分节的标题）
    parts = re.split(r'(?=\n# 公司业务档案：)', block_content)
    
    for part in parts:
        if '# 公司业务档案：' in part:
            # 检查是否是完整版（没有骨架标记）
            if '_（待研究填写）_' not in part:
                return part
    
    return None


def process_stock(stock_dir: Path) -> tuple[bool, str]:
    """
    处理单个股票目录，从研报恢复BP源文件。
    返回 (success, message)
    """
    stock_name = stock_dir.name
    
    # 找到研报文件
    report_files = list(stock_dir.glob('reports/*.md'))
    if not report_files:
        return False, f"No report files"
    
    # 读取研报内容
    report_path = report_files[0]
    try:
        content = report_path.read_text(encoding='utf-8')
    except Exception as e:
        return False, f"Read error: {e}"
    
    # 找到 {{#if business_profile_available}}...{{/if}} 块
    pattern = r'\{\{#if business_profile_available\}\}(.*?)\{\{/if\}\}'
    m = re.search(pattern, content, re.DOTALL)
    if not m:
        return False, "No BP block in report"
    
    block = m.group(1)
    
    # 提取完整BP
    complete_bp = extract_complete_bp(block)
    if not complete_bp:
        return False, f"No complete BP in block (block_len={len(block)})"
    
    # 创建 business_profile 目录
    bp_dir = stock_dir / 'business_profile'
    bp_dir.mkdir(exist_ok=True)
    
    # 生成BP文件名
    stock_code = stock_name.split('_')[0]
    stock_name_part = '_'.join(stock_name.split('_')[1:])
    bp_file = bp_dir / f'{stock_code}_{stock_name_part}.md'
    
    # 写入BP文件
    bp_file.write_text(complete_bp, encoding='utf-8')
    
    return True, f"Restored {len(complete_bp)} chars"


def main():
    reports_dir = Path(r'D:\openclaw_workspace\skills\multi-agent-research\reports')
    
    # 获取所有股票目录
    stock_dirs = [d for d in reports_dir.iterdir() if d.is_dir()]
    total = len(stock_dirs)
    
    restored = 0
    failed = 0
    errors = []
    
    for i, stock_dir in enumerate(stock_dirs):
        success, msg = process_stock(stock_dir)
        
        if success:
            restored += 1
        else:
            failed += 1
            errors.append((stock_dir.name, msg))
        
        # 每100个报告进度
        if (i + 1) % 100 == 0:
            print(f"Progress: {i+1}/{total} | Restored: {restored} | Failed: {failed}")
    
    # 输出结果
    print(f"\n{'='*50}")
    print(f"恢复完成！")
    print(f"总股票数: {total}")
    print(f"成功恢复: {restored}")
    print(f"恢复失败: {failed}")
    
    if errors:
        print(f"\n失败列表 (前20个):")
        for name, msg in errors[:20]:
            print(f"  {name}: {msg}")
    
    # 写错误列表到文件
    if errors:
        error_file = Path(r'D:\openclaw_workspace\temp\bp_restore_errors.txt')
        with error_file.open('w', encoding='utf-8') as f:
            for name, msg in errors:
                f.write(f"{name}: {msg}\n")
        print(f"\n完整失败列表已写入: {error_file}")


if __name__ == "__main__":
    main()
