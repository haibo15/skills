"""
reports/reports_index.json 的读写、增量更新与从磁盘全量重建。

替代原 index.md 索引；schema 与 scripts/build_reports_index_from_index_md.py 一致。
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional

from batch_runner.manifest import manifest_market_for_pure_code, manifest_pure_code
from batch_runner.paths import REPORTS_DIR
from report_generator.helpers import canonical_reports_folder_code
from report_generator.time_utils import now_shanghai

from coordinator.paths import REPORTS_BASE

_logger = logging.getLogger(__name__)

REPORTS_INDEX_PATH = os.path.join(REPORTS_BASE, "reports_index.json")
SCHEMA_VERSION = 1
_TZ8 = timezone(timedelta(hours=8))


def _now_iso() -> str:
    return datetime.now(_TZ8).isoformat(timespec="seconds")


def _atomic_write_json(path: str, obj: Any) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _empty_payload() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "source": "live",
        "generated_at": _now_iso(),
        "note": "由 coordinator 维护；板块 market 见 batch_runner.manifest.manifest_market_for_pure_code（含港股五位码）",
        "entry_count": 0,
        "entries": [],
    }


def load_reports_index() -> dict:
    if not os.path.exists(REPORTS_INDEX_PATH):
        return _empty_payload()
    try:
        with open(REPORTS_INDEX_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "entries" not in data:
            return _empty_payload()
        return data
    except Exception as e:
        _logger.warning("[reports_index] load failed, using empty: %s", e)
        return _empty_payload()


def save_reports_index(payload: dict) -> None:
    entries = payload.get("entries") or []
    payload["entry_count"] = len(entries)
    payload["schema_version"] = SCHEMA_VERSION
    payload["generated_at"] = _now_iso()
    _atomic_write_json(REPORTS_INDEX_PATH, payload)


def _relative_path_for_index(report_path: str, stock_code: str) -> str:
    _REL_REPORT_PATH = re.compile(r"/reports/([^/]+)/reports/([^/]+\.md)$", re.IGNORECASE)
    if not report_path:
        ts_fb = now_shanghai().strftime("%Y%m%d_%H%M")
        return f"{canonical_reports_folder_code(stock_code)}_{ts_fb}.md"
    normalized = report_path.replace("\\", "/")
    m = _REL_REPORT_PATH.search(normalized)
    if m:
        folder, fname = m.group(1), m.group(2)
        return f"{folder}/reports/{fname}"
    return os.path.basename(normalized) or f"{stock_code}.md"


def _find_entry_index(entries: List[dict], stock_code: str) -> Optional[int]:
    target = manifest_pure_code(stock_code)
    for i, e in enumerate(entries):
        dc = e.get("display_code") or ""
        plain = e.get("stock_code_plain") or manifest_pure_code(dc)
        if plain == target or manifest_pure_code(dc) == target:
            return i
    return None


def update_reports_index(
    stock_code: str,
    display_name: str,
    report_path: str,
    bull: Dict,
    bear: Dict,
    risk: Dict,
    _port: Dict,
) -> None:
    """每次研报生成后追加一行（与旧 index.md 语义一致：新记录插在该股表格最上方）。"""
    bull_s = bull.get("bullish_score", 50) if bull else 50
    bear_s = bear.get("bearish_score", 50) if bear else 50
    overall = round(bull_s * 0.6 + (100 - bear_s) * 0.4, 1)
    diff = bull_s - bear_s
    if diff > 15:
        decision = "买入"
    elif diff < -15:
        decision = "减仓"
    else:
        decision = "持有"
    rlvl = "N/A"
    if risk:
        rlvl = risk.get("risk_assessment", {}).get("overall_risk_level", "N/A")
    now = now_shanghai().strftime("%Y-%m-%d %H:%M")
    rel_path = _relative_path_for_index(report_path, stock_code)
    code_canon = canonical_reports_folder_code(stock_code)
    pure = manifest_pure_code(stock_code)
    market = manifest_market_for_pure_code(pure)

    row = {
        "time_shanghai": now,
        "relative_link": rel_path,
        "stock_name": display_name,
        "display_code": code_canon,
        "overall_score": overall,
        "overall_score_raw": f"**{overall}**",
        "decision": decision,
        "bull": str(bull_s),
        "bear": str(bear_s),
        "risk_level": rlvl,
    }

    try:
        payload = load_reports_index()
        entries: List[dict] = list(payload.get("entries") or [])
        idx = _find_entry_index(entries, stock_code)

        if idx is None:
            entries.insert(
                0,
                {
                    "display_name": display_name,
                    "display_code": code_canon,
                    "stock_code_plain": pure,
                    "market": market,
                    "rows": [row],
                },
            )
        else:
            ent = entries[idx]
            ent["display_name"] = display_name
            ent["display_code"] = code_canon
            ent["stock_code_plain"] = pure
            ent["market"] = market
            rows = list(ent.get("rows") or [])
            rows.insert(0, row)
            ent["rows"] = rows
            entries[idx] = ent

        payload["entries"] = entries
        payload["source"] = "live"
        save_reports_index(payload)
        _logger.info("[reports_index] updated: %s", display_name)
    except Exception as e:
        _logger.warning("[reports_index] update failed: %s", e)


def rebuild_reports_index_from_disk() -> None:
    """从 reports 下各股票目录扫描最新研报，重写 reports_index.json（对齐原 rebuild_index 逻辑）。"""
    skip = {
        "index.md",
        "index.html",
        "reports_index.json",
        "batch_manifest_沪市主板.json",
        "batch_manifest_深市主板.json",
        "batch_manifest_科创板.json",
        "batch_manifest_创业板.json",
        "batch_manifest_北交所.json",
        "stock_list_沪市主板.json",
        "stock_list_深市主板.json",
        "stock_list_科创板.json",
        "stock_list_创业板.json",
        "stock_list_北交所.json",
        "assets",
    }

    def fc(t):
        for i, ch in enumerate(t):
            if "\u4e00" <= ch <= "\u9fff":
                j = i
                while j < len(t) and "\u4e00" <= t[j] <= "\u9fff":
                    j += 1
                return t[i:j]
        return t.strip()

    def gs(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                c = f.read()
            s = {"score": "N/A", "decision": "N/A", "bull": "N/A", "bear": "N/A", "risk": "N/A"}
            m = re.search(r"\*\*([\d.]+)/100\*\*", c)
            s["score"] = f"**{m.group(1)}**" if m else s["score"]
            m = re.search(r"\*\*\u51b3\u7b56\uff1a\*\*\s*([^\n]+)", c)
            s["decision"] = fc(m.group(1)) if m else s["decision"]
            m = re.search(r"\|\s*\u591a\u5934\s*\|\s*([\d.]+)", c)
            s["bull"] = m.group(1) if m else s["bull"]
            m = re.search(r"\|\s*\u7a7a\u5934\s*\|\s*([\d.]+)", c)
            s["bear"] = m.group(1) if m else s["bear"]
            m = re.search(r"\|\s*\u98ce\u63a7\s*\|\s*\d+\s*\|\s*[^|\s]+\s*([^\s|])", c)
            s["risk"] = m.group(1).strip() if m else s["risk"]
            return s
        except Exception:
            return s

    def score_float(raw: str):
        m = re.search(r"([\d.]+)", str(raw).replace("*", ""))
        try:
            return float(m.group(1)) if m else None
        except Exception:
            return None

    stocks = {}
    for folder in os.listdir(REPORTS_DIR):
        if folder in skip:
            continue
        fp = os.path.join(REPORTS_DIR, folder)
        if not os.path.isdir(fp):
            continue
        rd = os.path.join(fp, "reports")
        if not os.path.exists(rd):
            continue
        nm = folder.split("_", 1)[1] if "_" in folder else folder[:8]
        cd = folder.split("_")[0]
        mds = [
            (f, re.match(r"([A-Z]{2}\d{6})_(\d{8})_(\d{4})\.md", f))
            for f in os.listdir(rd)
            if f.endswith(".md")
        ]
        vl = [(f, m.group(2), m.group(3)) for f, m in mds if m]
        if not vl:
            continue
        vl.sort(key=lambda x: x[1] + x[2], reverse=True)
        f, dt, tm = vl[0]
        s = gs(os.path.join(rd, f))
        dt_fmt = f"{dt[:4]}-{dt[4:6]}-{dt[6:8]}"
        tm_fmt = f"{tm[:2]}:{tm[2:]}"
        stocks[folder] = {
            "name": nm,
            "code": cd,
            "date": dt,
            "time": tm,
            "date_fmt": dt_fmt,
            "time_fmt": tm_fmt,
            "file": f,
            "scores": s,
        }

    entries = []
    for folder in sorted(stocks.keys(), key=lambda f: stocks[f]["date"] + stocks[f]["time"], reverse=True):
        d = stocks[folder]
        s = d["scores"]
        lp = f'{folder}/reports/{d["file"]}'
        pure = manifest_pure_code(d["code"])
        market = manifest_market_for_pure_code(pure)
        os_raw = s["score"]
        entries.append(
            {
                "display_name": d["name"],
                "display_code": d["code"],
                "stock_code_plain": pure,
                "market": market,
                "rows": [
                    {
                        "time_shanghai": f'{d["date_fmt"]} {d["time_fmt"]}',
                        "relative_link": lp,
                        "stock_name": d["name"],
                        "display_code": d["code"],
                        "overall_score": score_float(os_raw),
                        "overall_score_raw": os_raw,
                        "decision": s["decision"],
                        "bull": s["bull"],
                        "bear": s["bear"],
                        "risk_level": s["risk"],
                    }
                ],
            }
        )

    payload = {
        "schema_version": SCHEMA_VERSION,
        "source": "rebuild_from_disk",
        "generated_at": _now_iso(),
        "note": "全量扫描 reports/*/reports/*.md 各目录最新文件；与旧 rebuild_index 一致",
        "entry_count": len(entries),
        "entries": entries,
    }
    try:
        _atomic_write_json(REPORTS_INDEX_PATH, payload)
    except Exception as e:
        _logger.warning("[reports_index] rebuild failed: %s", e)
