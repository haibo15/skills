#!/usr/bin/env python3
"""同步 portfolio.md 到 xueqiu-summary 和 stock-monitor。"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(r"D:\openclaw_workspace")
PORTFOLIO_MD = ROOT / "portfolio.md"
XUEQIU_PORTFOLIO = ROOT / "skills" / "xueqiu-summary" / "portfolio.json"
STOCK_MONITOR_WATCHLIST = ROOT / "skills" / "stock-monitor" / "watchlist.json"


class SyncError(Exception):
 pass


def parse_number(text: str) -> float:
 cleaned = text.replace(",", "").replace("~", "").strip()
 if not cleaned:
 raise SyncError(f"无法解析数字: {text!r}")
 return float(cleaned)


def parse_date(text: str) -> str:
 match = re.search(r"最后更新[:：]\s*(\d{4}-\d{2}-\d{2})", text)
 if not match:
 raise SyncError("portfolio.md 中未找到“最后更新”日期")
 return match.group(1)


def normalize_code(code_cell: str) -> tuple[str, str]:
 value = code_cell.strip().upper()
 if "." not in value:
 raise SyncError(f"股票代码格式不对: {code_cell}")
 code, suffix = value.split(".",1)
 return code, suffix


def extract_table_rows(text: str) -> list[dict[str, Any]]:
 lines = text.splitlines()
 header_index = None
 for i, line in enumerate(lines):
 if line.strip().startswith("| 股票代码 "):
 header_index = i
 break

 if header_index is None:
 raise SyncError("portfolio.md 中未找到持仓表格")

 rows: list[dict[str, Any]] = []
 for line in lines[header_index +2 :]:
 stripped = line.strip()
 if not stripped.startswith("|"):
 break

 cells = [c.strip() for c in stripped.strip("|").split("|")]
 if len(cells) <4:
 continue
 if cells[0].startswith("---"):
 continue
 if "." not in cells[0]:
 continue

 code, suffix = normalize_code(cells[0])
 rows.append(
 {
 "raw_code": cells[0],
 "code": code,
 "suffix": suffix,
 "name": cells[1],
 "shares": int(round(parse_number(cells[2]))),
 "cost": parse_number(cells[3]),
 }
 )

 if not rows:
 raise SyncError("持仓表格为空")
 return rows


def to_xueqiu_position(row: dict[str, Any]) -> dict[str, Any]:
 suffix = row["suffix"]
 code = row["code"]

 if suffix == "SH":
 symbol = f"SH{code}"
 market = "A"
 elif suffix == "SZ":
 symbol = f"SZ{code}"
 market = "A"
 elif suffix == "HK":
 symbol = code
 market = "HK"
 elif suffix == "US":
 symbol = code
 market = "US"
 else:
 raise SyncError(f"不支持的市场后缀: {suffix}")

 return {
 "symbol": symbol,
 "name": row["name"],
 "market": market,
 "shares": row["shares"],
 "cost": row["cost"],
 }


def detect_stock_type(name: str) -> str:
 return "etf" if "ETF" in name.upper() else "individual"


def default_alerts(stock_type: str) -> dict[str, Any]:
 if stock_type == "etf":
 return {
 "cost_pct_above":15.0,
 "cost_pct_below": -12.0,
 "change_pct_above":2.0,
 "change_pct_below": -2.0,
 "volume_surge":1.8,
 }
 return {
 "cost_pct_above":15.0,
 "cost_pct_below": -12.0,
 "change_pct_above":4.0,
 "change_pct_below": -4.0,
 "volume_surge":2.0,
 }


def market_for_monitor(suffix: str) -> str:
 mapping = {
 "SH": "sh",
 "SZ": "sz",
 "HK": "hk",
 }
 if suffix not in mapping:
 raise SyncError(f"stock-monitor 暂不支持市场: {suffix}")
 return mapping[suffix]


def load_existing_monitor_watchlist() -> dict[str, dict[str, Any]]:
 if not STOCK_MONITOR_WATCHLIST.exists():
 return {}

 try:
 data = json.loads(STOCK_MONITOR_WATCHLIST.read_text(encoding="utf-8"))
 except Exception as exc:
 raise SyncError(f"读取 stock-monitor/watchlist.json失败: {exc}") from exc

 if not isinstance(data, list):
 raise SyncError("stock-monitor/watchlist.json 格式错误，应为数组")

 return {str(item.get("code")): item for item in data if isinstance(item, dict) and item.get("code")}


def to_stock_monitor_item(row: dict[str, Any], existing: dict[str, Any] | None = None) -> dict[str, Any]:
 existing = existing or {}
 stock_type = existing.get("type") or detect_stock_type(row["name"])
 return {
 "code": row["code"],
 "name": row["name"],
 "market": market_for_monitor(row["suffix"]),
 "type": stock_type,
 "shares": row["shares"],
 "cost": row["cost"],
 "alerts": existing.get("alerts") or default_alerts(stock_type),
 }


def build_payloads() -> dict[str, Any]:
 portfolio_text = PORTFOLIO_MD.read_text(encoding="utf-8")
 updated = parse_date(portfolio_text)
 rows = extract_table_rows(portfolio_text)
 existing_watchlist = load_existing_monitor_watchlist()

 xueqiu_payload = {
 "updated": updated,
 "positions": [to_xueqiu_position(row) for row in rows],
 }
 stock_monitor_payload = [
 to_stock_monitor_item(row, existing_watchlist.get(row["code"])) for row in rows
 ]

 return {
 "updated": updated,
 "rows": rows,
 "xueqiu_payload": xueqiu_payload,
 "stock_monitor_payload": stock_monitor_payload,
 }


def sync(check_only: bool = False) -> dict[str, Any]:
 payloads = build_payloads()

 if not check_only:
 XUEQIU_PORTFOLIO.write_text(
 json.dumps(payloads["xueqiu_payload"], ensure_ascii=False, indent=2) + "\n",
 encoding="utf-8",
 )
 STOCK_MONITOR_WATCHLIST.write_text(
 json.dumps(payloads["stock_monitor_payload"], ensure_ascii=False, indent=2) + "\n",
 encoding="utf-8",
 )

 return {
 "updated": payloads["updated"],
 "count": len(payloads["rows"]),
 "names": [row["name"] for row in payloads["rows"]],
 "xueqiu_path": str(XUEQIU_PORTFOLIO),
 "stock_monitor_path": str(STOCK_MONITOR_WATCHLIST),
 "check_only": check_only,
 }


def main() -> None:
 parser = argparse.ArgumentParser(description="同步股票持仓到相关 skill")
 parser.add_argument("--check", action="store_true", help="只检查，不写文件")
 args = parser.parse_args()

 result = sync(check_only=args.check)
 print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
 main()
