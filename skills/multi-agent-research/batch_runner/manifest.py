"""拆分 manifest 加载、更新与 index.md 重建。"""

import json
import os

from .paths import REPORTS_DIR, SPLIT_MANIFESTS
from .window import beijing_now


def load_manifest() -> dict:
    """从拆分 manifest 文件加载并合并"""
    manifests = _load_manifests()
    combined = new_empty_manifest()
    for _, m in manifests.items():
        for code, info in m.get("stocks", {}).items():
            combined["stocks"][code] = info
    combined["total"] = len(combined["stocks"])
    combined["completed"] = sum(
        1 for v in combined["stocks"].values() if v.get("status") == "completed"
    )
    combined["failed"] = sum(1 for v in combined["stocks"].values() if v.get("status") == "failed")
    combined["pending"] = combined["total"] - combined["completed"] - combined["failed"]
    last_code = None
    for code, info in combined["stocks"].items():
        if info.get("status") == "completed":
            last_code = code
    if last_code:
        info = combined["stocks"][last_code]
        combined["last_completed_code"] = f"{info.get('stock_name', '')}({last_code})"
    updated = None
    for m in manifests.values():
        u = m.get("last_updated", "")
        if u:
            updated = max(updated or "", u)
    combined["last_updated"] = updated or ""
    return combined


def new_empty_manifest() -> dict:
    return {
        "version": 1,
        "total": 0,
        "completed": 0,
        "failed": 0,
        "pending": 0,
        "last_updated": "",
        "last_completed_code": "",
        "stocks": {},
    }


def manifest_pure_code(stock_code: str) -> str:
    """去掉 SH/SZ/BJ 前缀（勿用 lstrip('SH')）。"""
    s = str(stock_code).strip().upper()
    for p in ("SH", "SZ", "BJ"):
        if s.startswith(p):
            return s[len(p) :]
    return s


def manifest_market_for_pure_code(pure_code: str) -> str:
    """纯数字代码 → 五块 manifest 之一（与 file_ops 一致）。"""
    if not pure_code:
        return "沪市主板"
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


def manifest_ts_code(pure_code: str, market: str) -> str:
    if market in ("沪市主板", "科创板"):
        return f"{pure_code}.SH"
    if market == "北交所":
        return f"{pure_code}.BJ"
    return f"{pure_code}.SZ"


def manifest_win_report_path(path: str) -> str:
    if not path:
        return ""
    try:
        return os.path.abspath(path).replace("/", "\\")
    except Exception:
        return path or ""


def _recount_split_manifest(m: dict) -> None:
    st = m.get("stocks") or {}
    m["completed"] = sum(1 for v in st.values() if v.get("status") == "completed")
    m["failed"] = sum(1 for v in st.values() if v.get("status") == "failed")
    m["pending"] = sum(1 for v in st.values() if v.get("status") == "pending")
    m["total"] = len(st)
    m["last_updated"] = beijing_now().strftime("%Y-%m-%d %H:%M:%S")


def split_manifest_write_payload(m: dict) -> dict:
    """根级键顺序与 normalize_batch_manifests 一致。"""
    _recount_split_manifest(m)
    return {
        "stocks": m["stocks"],
        "completed": m["completed"],
        "pending": m["pending"],
        "failed": m["failed"],
        "total": m["total"],
        "last_updated": m["last_updated"],
    }


def split_manifest_filepath(market: str) -> str:
    _FN = {
        "创业板": b"batch_manifest_\xe5\x88\x9b\xe4\xb8\x9a\xe6\x9d\xbf.json",
        "沪市主板": b"batch_manifest_\xe6\xb2\xaa\xe5\xb8\x82\xe4\xb8\xbb\xe6\x9d\xbf.json",
        "深市主板": b"batch_manifest_\xe6\xb7\xb1\xe5\xb8\x82\xe4\xb8\xbb\xe6\x9d\xbf.json",
        "科创板": b"batch_manifest_\xe7\xa7\x91\xe5\x88\x9b\xe6\x9d\xbf.json",
        "北交所": b"batch_manifest_\xe5\x8c\x97\xe4\xba\xa4\xe6\x89\x80.json",
    }[market]
    return os.path.join(REPORTS_DIR, _FN.decode("utf-8"))


def recount_combined_manifest(cm: dict) -> None:
    st = cm.get("stocks") or {}
    cm["total"] = len(st)
    cm["completed"] = sum(1 for v in st.values() if v.get("status") == "completed")
    cm["failed"] = sum(1 for v in st.values() if v.get("status") == "failed")
    cm["pending"] = cm["total"] - cm["completed"] - cm["failed"]
    cm["last_updated"] = beijing_now().strftime("%Y-%m-%d %H:%M:%S")


def running_stock_entry(code: str, name: str, old: dict) -> dict:
    """内存中标记 running，字段顺序与正式条一致。"""
    pure = manifest_pure_code(code)
    mkt = manifest_market_for_pure_code(pure)
    old = old or {}
    display = (name or "").strip() or old.get("stock_name") or old.get("name") or pure
    ts_code = old.get("ts_code") or manifest_ts_code(pure, mkt)
    return {
        "status": "running",
        "name": display,
        "stock_name": display,
        "market": mkt,
        "ts_code": ts_code,
        "attempts": int(old.get("attempts") or 0),
        "last_attempt": old.get("last_attempt") or "",
        "error": old.get("error") or "",
        "report_path": old.get("report_path") or "",
        "profile_complete": bool(old.get("profile_complete", False)),
    }


def _load_manifests():
    empty = {"stocks": {}, "completed": 0, "pending": 0, "failed": 0, "total": 0, "last_updated": ""}
    return {
        k: (json.load(open(v, "r", encoding="utf-8")) if os.path.exists(v) else dict(empty))
        for k, v in SPLIT_MANIFESTS.items()
    }


def mark_done(code, name, result, combined_manifest=None):
    """成功：写回拆分 manifest + 可选合并视图"""
    pure = manifest_pure_code(code)
    market = manifest_market_for_pure_code(pure)
    manifests = _load_manifests()
    m = manifests[market]
    if pure not in m["stocks"]:
        m["stocks"][pure] = {}
    old = m["stocks"][pure]
    attempts = int(old.get("attempts", 0)) + 1
    ts = beijing_now().strftime("%Y-%m-%d %H:%M:%S")
    display = (name or "").strip() or old.get("stock_name") or old.get("name") or pure
    ts_code = old.get("ts_code") or manifest_ts_code(pure, market)
    profile_complete = bool(result.get("profile_complete", False))
    rp = manifest_win_report_path(result.get("report_path") or "")
    entry = {
        "status": "completed",
        "name": display,
        "stock_name": display,
        "market": market,
        "ts_code": ts_code,
        "attempts": attempts,
        "last_attempt": ts,
        "error": "",
        "report_path": rp,
        "profile_complete": profile_complete,
    }
    m["stocks"][pure] = entry
    manifest_path = split_manifest_filepath(market)
    payload = split_manifest_write_payload(m)
    # Atomic write: temp file + rename
    tmp_path = manifest_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, manifest_path)
    print(
        f"[FIX] _mark_done wrote {pure} to {manifest_path}, completed={payload['completed']}",
        flush=True,
    )

    if combined_manifest is not None:
        combined_manifest["stocks"][pure] = dict(entry)
        combined_manifest["last_completed_code"] = f"{display}({pure})"
        recount_combined_manifest(combined_manifest)

    rebuild_index()
    return market


def mark_failed(code, name, err, combined_manifest=None):
    pure = manifest_pure_code(code)
    market = manifest_market_for_pure_code(pure)
    manifests = _load_manifests()
    m = manifests[market]
    if pure not in m["stocks"]:
        m["stocks"][pure] = {}
    old = m["stocks"][pure]
    attempts = int(old.get("attempts", 0)) + 1
    ts = beijing_now().strftime("%Y-%m-%d %H:%M:%S")
    display = (name or "").strip() or old.get("stock_name") or old.get("name") or pure
    ts_code = old.get("ts_code") or manifest_ts_code(pure, market)
    rp = old.get("report_path") or ""
    if rp:
        rp = manifest_win_report_path(rp)
    entry = {
        "status": "failed",
        "name": display,
        "stock_name": display,
        "market": market,
        "ts_code": ts_code,
        "attempts": attempts,
        "last_attempt": ts,
        "error": (err or "")[:500],
        "report_path": rp,
        "profile_complete": bool(old.get("profile_complete", False)),
    }
    m["stocks"][pure] = entry
    manifest_path = split_manifest_filepath(market)
    payload = split_manifest_write_payload(m)
    # Atomic write: temp file + rename
    tmp_path = manifest_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, manifest_path)

    if combined_manifest is not None:
        combined_manifest["stocks"][pure] = dict(entry)
        recount_combined_manifest(combined_manifest)

    return market


def rebuild_index():
    import re as _re

    skip = {
        "index.md",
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
            m = _re.search(r"\*\*([\d.]+)/100\*\*", c)
            s["score"] = f"**{m.group(1)}**" if m else s["score"]
            m = _re.search(r"\*\*\u51b3\u7b56\uff1a\*\*\s*([^\n]+)", c)
            s["decision"] = fc(m.group(1)) if m else s["decision"]
            m = _re.search(r"\|\s*\u591a\u5934\s*\|\s*([\d.]+)", c)
            s["bull"] = m.group(1) if m else s["bull"]
            m = _re.search(r"\|\s*\u7a7a\u5934\s*\|\s*([\d.]+)", c)
            s["bear"] = m.group(1) if m else s["bear"]
            m = _re.search(r"\|\s*\u98ce\u63a7\s*\|\s*\d+\s*\|\s*[^|\s]+\s*([^\s|])", c)
            s["risk"] = m.group(1).strip() if m else s["risk"]
            return s
        except Exception:
            return s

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
            (f, _re.match(r"([A-Z]{2}\d{6})_(\d{8})_(\d{4})\.md", f))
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
    lines = [
        "# \u7814\u62a5\u5386\u53f2\u7d22\u5f15\n",
        "\n(\u6309\u80a1\u7968\u5206\u7ec4\uff0c\u6bcf\u7ec4\u5185\u6309\u65f6\u95f4\u5012\u5e8f\u6392\u5217\uff1b\u8868\u4e2d\u65f6\u95f4\u4e3a\u5317\u4eac\u65f6\u95f4\u3002\u80a1\u7968\u4ee3\u7801\u4e0e `reports/<\u4ee3\u7801>_<\u540d\u79f0>/` \u4e00\u81f4\uff1aA \u80a1\u4e3a `SH######` / `SZ######`\u3002)\n",
        "---\n",
    ]
    for folder in sorted(stocks.keys(), key=lambda f: stocks[f]["date"] + stocks[f]["time"], reverse=True):
        d = stocks[folder]
        s = d["scores"]
        lp = f'{folder}/reports/{d["file"]}'
        lines.append(f'## {d["name"]}\uff08{d["code"]}\uff09\n\n')
        lines.append(
            "| \u65f6\u95f4\uff08\u5317\u4eac\u65f6\u95f4\uff09 | \u80a1\u7968\u540d\u79f0 | \u80a1\u7968\u4ee3\u7801 | \u7efc\u5408\u8bc4\u5206 | \u51b3\u7b56 | \u591a\u5934\u8bc4\u5206 | \u7a7a\u5934\u8bc4\u5206 | \u98ce\u9669\u7b49\u7ea7 |\n"
        )
        lines.append("| ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ |\n")
        lines.append(
            f'| {d["date_fmt"]} {d["time_fmt"]} | [{d["name"]}]({lp}) | {d["code"]} | {s["score"]} | {s["decision"]} | {s["bull"]} | {s["bear"]} | {s["risk"]} |\n\n'
        )
    with open(os.path.join(REPORTS_DIR, "index.md"), "w", encoding="utf-8") as f:
        f.writelines(lines)


def save_manifest(manifest: dict):
    pass


def print_manifest_summary(manifest: dict):
    """打印进度摘要"""
    total = manifest.get("total", 0)
    done = manifest.get("completed", 0)
    fail = manifest.get("failed", 0)
    pend = manifest.get("pending", 0)
    last = manifest.get("last_completed_code", "-")
    updated = manifest.get("last_updated", "-")

    m_stocks = manifest.get("stocks", {})
    complete_count = sum(1 for v in m_stocks.values() if v.get("profile_complete"))
    incomplete_count = done - complete_count

    print(f"\n{'='*50}")
    print(f"  批量分析进度  ({updated})")
    print(f"{'='*50}")
    print(f"  总数:   {total}")
    print(f"  已完成: {done} ({done/total*100:.1f}%)" if total else "  已完成: 0")
    if done > 0:
        print(f"  档案完整: {complete_count} | 档案骨架: {incomplete_count}")
    print(f"  失败:   {fail}")
    print(f"  待跑:   {pend}")
    print(f"  最新完成: {last}")
    print(f"{'='*50}\n")
