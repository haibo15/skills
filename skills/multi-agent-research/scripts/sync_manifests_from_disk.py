"""
Scan reports/* stock dirs; for manifest rows whose folder exists on disk,
refresh profile_complete, report_path, and status (completed iff profile+report).

Skips rows with status 'running' (leave batch in-flight untouched).
Rows with no matching folder are unchanged.
"""
import json
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
DIR_PAT = re.compile(r"^(SH|SZ|BJ)(\d{6})_.+")

MANIFESTS = [
    ("batch_manifest_科创板.json", "SH"),
    ("batch_manifest_沪市主板.json", "SH"),
    ("batch_manifest_创业板.json", "SZ"),
    ("batch_manifest_深市主板.json", "SZ"),
    ("batch_manifest_北交所.json", "BJ"),
]


def win_path(p: Path) -> str:
    return str(p.resolve()).replace("/", "\\")


def bj_now():
    return datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")


def build_index():
    buckets = {}
    for p in REPORTS.iterdir():
        if not p.is_dir():
            continue
        m = DIR_PAT.match(p.name)
        if not m:
            continue
        key = (m.group(1), m.group(2))
        buckets.setdefault(key, []).append(p)
    return {k: sorted(v, key=lambda x: x.name)[0] for k, v in buckets.items()}


def apply_disk(folder: Path, rec: dict) -> None:
    bp = folder / "business_profile"
    has_profile = bool(bp.is_dir() and list(bp.glob("*.md")))
    rec["profile_complete"] = has_profile
    rd = folder / "reports"
    rmds = list(rd.glob("*.md")) if rd.is_dir() else []
    if rmds:
        rec["report_path"] = win_path(max(rmds, key=lambda x: x.stat().st_mtime))
    else:
        rec["report_path"] = ""
    if rec.get("status") == "running":
        return
    if has_profile and rec["report_path"]:
        rec["status"] = "completed"
    else:
        rec["status"] = "pending"


def main() -> int:
    if not REPORTS.is_dir():
        print("No reports dir", REPORTS, file=sys.stderr)
        return 1
    idx = build_index()
    for fname, exch in MANIFESTS:
        path = REPORTS / fname
        if not path.exists():
            continue
        data = json.load(open(path, encoding="utf-8"))
        st = data.get("stocks") or {}
        touched = 0
        for code, rec in st.items():
            folder = idx.get((exch, code))
            if folder is None:
                continue
            apply_disk(folder, rec)
            touched += 1
        data["total"] = len(st)
        data["completed"] = sum(1 for v in st.values() if v.get("status") == "completed")
        data["pending"] = sum(1 for v in st.values() if v.get("status") == "pending")
        data["failed"] = sum(1 for v in st.values() if v.get("status") == "failed")
        data["last_updated"] = bj_now()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(
            fname,
            "folder_hits",
            touched,
            "completed",
            data["completed"],
            "pending",
            data["pending"],
            "failed",
            data["failed"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
