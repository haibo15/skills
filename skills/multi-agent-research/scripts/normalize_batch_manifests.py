"""
Normalize the five split batch_manifest_*.json files to one schema:

Root (fixed order): stocks, completed, pending, failed, total, last_updated

Each stock (fixed order):
  status, name, stock_name, market, ts_code, attempts, last_attempt,
  error, report_path, profile_complete

Drops per-stock keys not in schema (e.g. last_updated on 沪市 rows).
"""
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"

FILES = [
    "batch_manifest_北交所.json",
    "batch_manifest_创业板.json",
    "batch_manifest_沪市主板.json",
    "batch_manifest_科创板.json",
    "batch_manifest_深市主板.json",
]


def bj_now():
    return datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")


def normalize_stock(code: str, rec: dict) -> dict:
    nm = rec.get("name") or rec.get("stock_name") or code
    sn = rec.get("stock_name") or rec.get("name") or code
    return {
        "status": rec.get("status") or "pending",
        "name": nm,
        "stock_name": sn,
        "market": rec.get("market") or "",
        "ts_code": rec.get("ts_code") or "",
        "attempts": int(rec.get("attempts") or 0),
        "last_attempt": rec.get("last_attempt") or "",
        "error": rec.get("error") or "",
        "report_path": rec.get("report_path") or "",
        "profile_complete": bool(rec.get("profile_complete", False)),
    }


def main() -> int:
    for fname in FILES:
        path = REPORTS / fname
        if not path.exists():
            print("skip missing", fname, file=sys.stderr)
            continue
        data = json.load(open(path, encoding="utf-8"))
        raw = data.get("stocks") or {}
        stocks = {code: normalize_stock(code, rec) for code, rec in raw.items()}
        out = {
            "stocks": stocks,
            "completed": sum(1 for v in stocks.values() if v["status"] == "completed"),
            "pending": sum(1 for v in stocks.values() if v["status"] == "pending"),
            "failed": sum(1 for v in stocks.values() if v["status"] == "failed"),
            "total": len(stocks),
            "last_updated": bj_now(),
        }
        unknown = [v["status"] for v in stocks.values() if v["status"] not in ("completed", "pending", "failed")]
        if unknown:
            print("WARN", fname, "nonstandard status sample:", set(unknown), file=sys.stderr)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(fname, "stocks", out["total"], "ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
