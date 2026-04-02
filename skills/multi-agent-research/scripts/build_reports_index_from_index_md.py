"""
从 reports/index.md 解析并生成 reports/reports_index.json（全量覆盖）。

用途：
- 迁移 / 补历史：在改用「只写 reports_index.json」之前，把当前 index.md 全量导入 JSON。
- 日常索引已由 coordinator.reports_index_json 维护，一般无需再跑本脚本。

板块划分与 batch_runner.manifest.manifest_market_for_pure_code 一致。
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

# 技能根目录（本脚本位于 scripts/）
_SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(_SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(_SKILL_ROOT))

from batch_runner.manifest import manifest_market_for_pure_code, manifest_pure_code  # noqa: E402

SECTION_RE = re.compile(r"^##\s+(.+)（(.+)）\s*$")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")


def _is_table_sep(line: str) -> bool:
    s = line.strip()
    if not s.startswith("|"):
        return False
    inner = [c.strip() for c in s.split("|") if c.strip()]
    if not inner:
        return False
    return all(all(ch in "-: " for ch in c) for c in inner)


def _parse_row(line: str) -> dict | None:
    s = line.strip()
    if not s.startswith("|"):
        return None
    s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    inner = [p.strip() for p in s.split("|")]
    if len(inner) < 8:
        return None
    if inner[0] == "时间（北京时间）":
        return None
    time_sh = inner[0]
    name_cell = inner[1]
    display_code = inner[2]
    score_raw = inner[3].replace("*", "")
    decision = inner[4]
    bull = inner[5]
    bear = inner[6]
    risk = inner[7]
    m = LINK_RE.search(name_cell)
    rel_link = m.group(2).strip() if m else ""
    stock_name_in_cell = m.group(1).strip() if m else ""
    try:
        overall = float(score_raw)
    except ValueError:
        overall = None
    return {
        "time_shanghai": time_sh,
        "relative_link": rel_link,
        "stock_name": stock_name_in_cell,
        "display_code": display_code,
        "overall_score": overall,
        "overall_score_raw": inner[3],
        "decision": decision,
        "bull": bull,
        "bear": bear,
        "risk_level": risk,
    }


def parse_index_md(text: str) -> list[dict]:
    lines = text.splitlines()
    i = 0
    while i < len(lines) and not lines[i].strip().startswith("---"):
        i += 1
    i += 1

    entries: list[dict] = []
    while i < len(lines):
        line = lines[i]
        if not line.startswith("## "):
            i += 1
            continue
        m = SECTION_RE.match(line)
        if not m:
            i += 1
            continue
        display_name = m.group(1).strip()
        display_code = m.group(2).strip()
        i += 1
        rows: list[dict] = []
        while i < len(lines) and not lines[i].startswith("## "):
            ln = lines[i]
            if ln.strip().startswith("|"):
                if _is_table_sep(ln) or "时间（北京时间）" in ln:
                    i += 1
                    continue
                pr = _parse_row(ln)
                if pr:
                    rows.append(pr)
            i += 1
        pure = manifest_pure_code(display_code)
        market = manifest_market_for_pure_code(pure)
        entries.append(
            {
                "display_name": display_name,
                "display_code": display_code,
                "stock_code_plain": pure,
                "market": market,
                "rows": rows,
            }
        )
    return entries


def main() -> None:
    reports_dir = _SKILL_ROOT / "reports"
    md_path = reports_dir / "index.md"
    out_path = reports_dir / "reports_index.json"
    text = md_path.read_text(encoding="utf-8")
    entries = parse_index_md(text)
    tz8 = timezone(timedelta(hours=8))
    payload = {
        "schema_version": 1,
        "source": "import_from_index_md",
        "generated_at": datetime.now(tz8).isoformat(timespec="seconds"),
        "note": "板块 market 由纯数字代码按 batch_runner.manifest.manifest_market_for_pure_code 推断",
        "entry_count": len(entries),
        "entries": entries,
    }
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(out_path)
    print(f"[OK] {len(entries)} sections -> {out_path}")


if __name__ == "__main__":
    main()
