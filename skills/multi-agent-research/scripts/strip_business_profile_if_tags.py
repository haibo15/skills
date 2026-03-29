"""
一次性清理：从已生成的研报 .md 中删除未展开的模板标记行
  {{#if business_profile_available}}
  {{/if}}
仅处理包含前者标记的文件；后者按整行删除（与模板结构一致）。
"""
from __future__ import annotations

import os
import re
import sys

_SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_ROOT = os.path.join(_SKILL_ROOT, "reports")

OPEN_LINE = re.compile(r"^\s*\{\{#if business_profile_available\}\}\s*$", re.MULTILINE)
CLOSE_LINE = re.compile(r"^\s*\{\{/if\}\}\s*$", re.MULTILINE)
MARKER = "{{#if business_profile_available}}"


def main() -> int:
    changed = 0
    scanned = 0
    for dirpath, _, filenames in os.walk(REPORTS_ROOT):
        for name in filenames:
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            scanned += 1
            try:
                with open(path, encoding="utf-8") as f:
                    text = f.read()
            except OSError:
                continue
            if MARKER not in text:
                continue
            new = OPEN_LINE.sub("", text)
            new = CLOSE_LINE.sub("", new)
            if new == text:
                continue
            try:
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(new)
            except OSError as e:
                print(f"write fail: {path}: {e}", file=sys.stderr)
                return 1
            changed += 1
    print(f"scanned {scanned} md under reports/, updated {changed} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
