"""
Remove skeleton business profile sections from research reports.

The {{#if business_profile_available}}...{{/if}} block typically contains:
1. A skeleton version (with _（待研究填写）_ placeholders)
2. Sometimes a complete version (outside the block or after a --- divider)

Strategy:
- Use _（待研究填写）_ as the key skeleton marker
- This appears ONLY in the skeleton version's narrative sections
- The complete version has real content replacing these placeholders
"""

import re
import sys
from pathlib import Path


def has_skeleton_content(section_text: str) -> bool:
    """
    Check if a section is a skeleton by looking for the placeholder marker.
    The skeleton has _（待研究填写）_ in sections 1,3,4,5,7,8,9.
    The complete version replaces these with actual content.
    """
    return '_（待研究填写）_' in section_text


def remove_skeleton_bp_block(block_content: str) -> str:
    """
    Process the content inside {{#if business_profile_available}}...{{/if}}.
    
    Split by section headers and remove skeleton sections.
    Keep the intro text (the first section that doesn't start with a BP header).
    """
    # Split by business profile section headers
    parts = re.split(r'(?=\n## 🏢 公司业务档案|\n# 公司业务档案：)', block_content)
    
    kept_parts = []
    for part in parts:
        if not part.strip():
            continue
        if has_skeleton_content(part):
            # Skip skeleton sections
            continue
        kept_parts.append(part)
    
    return ''.join(kept_parts)


def process_file(filepath: Path) -> tuple[bool, str]:
    """Process a single report file."""
    try:
        content = filepath.read_text(encoding='utf-8')
    except Exception as e:
        return False, f"Read error: {e}"
    
    original_content = content
    
    # Pattern for {{#if business_profile_available}}...{{/if}} block
    pattern = r'(\{\{#if business_profile_available\}\})(.*?)(\{\{/if\}\})'
    
    def replace_block(match):
        open_tag = match.group(1)
        block_content = match.group(2)
        close_tag = match.group(3)
        
        cleaned = remove_skeleton_bp_block(block_content)
        return open_tag + cleaned + close_tag
    
    new_content = re.sub(pattern, replace_block, content, flags=re.DOTALL)
    
    if new_content != original_content:
        filepath.write_text(new_content, encoding='utf-8')
        return True, "Modified"
    else:
        return False, "No change"


def process_directory(dirpath: Path, stock_code: str = None) -> tuple[int, int, list]:
    """Process all .md files in directory recursively."""
    total = 0
    modified = 0
    errors = []
    
    target_dirs = [dirpath]
    if stock_code:
        target_dirs = [d for d in dirpath.iterdir() if d.is_dir() and stock_code in d.name]
    
    for target_dir in target_dirs:
        for md_file in target_dir.rglob("*.md"):
            total += 1
            changed, msg = process_file(md_file)
            if changed:
                modified += 1
            if msg.startswith("Read error"):
                errors.append((str(md_file), msg))
    
    return total, modified, errors


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    target = Path(sys.argv[1])
    
    if not target.exists():
        print(f"Error: {target} does not exist")
        sys.exit(1)
    
    if target.is_file():
        changed, msg = process_file(target)
        print(f"File: {target}")
        print(f"Result: {msg}")
    else:
        stock_code = sys.argv[2] if len(sys.argv) > 2 else None
        total, modified, errors = process_directory(target, stock_code)
        print(f"Directory: {target}")
        print(f"Total files: {total}")
        print(f"Modified: {modified}")
        print(f"Unchanged: {total - modified}")
        if errors:
            print(f"Errors ({len(errors)}):")
            for fp, msg in errors[:10]:
                print(f"  {fp}: {msg}")


if __name__ == "__main__":
    main()
