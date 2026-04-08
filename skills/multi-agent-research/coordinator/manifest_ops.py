"""
batch_manifest_*.json 与单股研报完成状态同步。
"""

import json
import logging
import os
from typing import Optional

from report_generator.time_utils import now_shanghai

from coordinator.paths import COORD_DIR
from coordinator.stock_input import _get_stock_name_from_list

_logger = logging.getLogger(__name__)


def _manifest_pure_code(stock_code: str) -> str:
    s = str(stock_code).strip().upper()
    for p in ("SH", "SZ", "BJ"):
        if s.startswith(p):
            return s[len(p) :]
    return s


def _manifest_market_for_pure_code(pure_code: str) -> str:
    if not pure_code:
        return "沪市主板"
    s = str(pure_code).strip().upper()
    if s.startswith("HK") and len(s) == 7 and s[2:].isdigit():
        return "港股"
    if len(s) == 5 and s.isdigit():
        return "港股"
    if pure_code.startswith("688"):
        return "科创板"
    if pure_code.startswith("300"):
        return "创业板"
    if pure_code.startswith("92"):
        return "北交所"
    if pure_code.startswith(("600", "601", "603", "605", "689")):
        return "沪市主板"
    if pure_code.startswith(("000", "001", "002", "003", "301", "302")):
        return "深市主板"
    if pure_code.startswith("0"):
        return "深市主板"
    if pure_code.startswith("3"):
        return "深市主板"
    if pure_code.startswith("6"):
        return "沪市主板"
    return "深市主板"


def _manifest_ts_code(pure_code: str, market: str) -> str:
    if market == "港股":
        s = str(pure_code).strip().upper()
        if s.startswith("HK") and len(s) == 7 and s[2:].isdigit():
            return f"{s[2:]}.HK"
        if len(s) == 5 and s.isdigit():
            return f"{s}.HK"
        return f"{pure_code}.HK"
    if market in ("沪市主板", "科创板"):
        return f"{pure_code}.SH"
    if market == "北交所":
        return f"{pure_code}.BJ"
    return f"{pure_code}.SZ"


def _manifest_win_report_path(path: str) -> str:
    if not path:
        return ""
    try:
        return os.path.abspath(path).replace("/", "\\")
    except Exception:
        return path or ""


def _recount_manifest_root(data: dict) -> None:
    st = data.get("stocks") or {}
    data["completed"] = sum(1 for v in st.values() if v.get("status") == "completed")
    data["pending"] = sum(1 for v in st.values() if v.get("status") == "pending")
    data["failed"] = sum(1 for v in st.values() if v.get("status") == "failed")
    data["total"] = len(st)
    data["last_updated"] = now_shanghai().strftime("%Y-%m-%d %H:%M:%S")


def update_manifest_for_stock(
    stock_code: str,
    profile_complete: bool = True,
    report_path: Optional[str] = None,
    error: str = "",
    completed: bool = True,
    stock_name: Optional[str] = None,
) -> None:
    """
    研报生成后，更新对应市场的 batch_manifest_*.json 中该股票的台账行。
    """
    pure_code = _manifest_pure_code(stock_code)
    market = _manifest_market_for_pure_code(pure_code)

    manifest_map = {
        "沪市主板": os.path.join(COORD_DIR, "reports", "batch_manifest_沪市主板.json"),
        "深市主板": os.path.join(COORD_DIR, "reports", "batch_manifest_深市主板.json"),
        "科创板": os.path.join(COORD_DIR, "reports", "batch_manifest_科创板.json"),
        "创业板": os.path.join(COORD_DIR, "reports", "batch_manifest_创业板.json"),
        "北交所": os.path.join(COORD_DIR, "reports", "batch_manifest_北交所.json"),
    }

    manifest_path = manifest_map.get(market)
    if not manifest_path or not os.path.exists(manifest_path):
        _logger.debug(f"[Manifest] 无对应 manifest 文件: {market}")
        return

    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        _logger.warning(f"[Manifest] 加载失败 {manifest_path}: {e}")
        return

    stocks = data.get("stocks") or {}
    if pure_code not in stocks:
        _logger.debug(f"[Manifest] 股票 {pure_code} 不在 manifest 中，跳过")
        return

    old = stocks[pure_code]
    display = (
        (stock_name or "").strip()
        or old.get("stock_name")
        or old.get("name")
        or _get_stock_name_from_list(pure_code)
        or pure_code
    )
    ts_code = old.get("ts_code") or _manifest_ts_code(pure_code, market)
    attempts = int(old.get("attempts") or 0) + 1
    last_attempt = now_shanghai().strftime("%Y-%m-%d %H:%M:%S")

    if completed:
        status = "completed"
        err = ""
        prof = bool(profile_complete)
        rp = (
            _manifest_win_report_path(report_path)
            if report_path
            else (old.get("report_path") or "")
        )
    else:
        status = "failed"
        prof = bool(old.get("profile_complete", False))
        rp = _manifest_win_report_path(report_path) if report_path else (old.get("report_path") or "")
        err = (error or old.get("error") or "")[:500]

    new_entry = {
        "status": status,
        "name": display,
        "stock_name": display,
        "market": market,
        "ts_code": ts_code,
        "attempts": attempts,
        "last_attempt": last_attempt,
        "error": err,
        "report_path": rp,
        "profile_complete": prof,
    }
    stocks[pure_code] = new_entry
    data["stocks"] = stocks
    _recount_manifest_root(data)

    try:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        _logger.info(f"[Manifest] 已同步: {pure_code} → {market} (status={status})")
    except Exception as e:
        _logger.warning(f"[Manifest] 写入失败 {manifest_path}: {e}")
