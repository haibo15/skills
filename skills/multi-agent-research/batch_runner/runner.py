"""单只执行、主循环与完成报告。"""

import asyncio
import json
import os
import sys
from typing import Optional

from .manifest import (
    mark_done,
    mark_failed,
    manifest_pure_code,
    print_manifest_summary,
    recount_combined_manifest,
    running_stock_entry,
    save_manifest,
)
from .paths import COMPLETION_REPORT_PATH, MAX_CONSECUTIVE_ERRORS, SKILL_ROOT_STR
from .state import is_stop_requested
from .window import beijing_now, time_to_stop


def run_single_stock(code: str, name: str, force_refresh: bool = False) -> dict:
    """
    运行单只股票分析（调用 coordinator analyze_stock）。
    返回 {"success": bool, "error": str, "report_path": str}
    """
    try:
        if SKILL_ROOT_STR not in sys.path:
            sys.path.insert(0, SKILL_ROOT_STR)

        from coordinator.coordinator import analyze_stock

        result = asyncio.run(
            analyze_stock(
                stock_input=f"{name}({code})",
                refresh_business_profile=force_refresh,
                skip_bp_search=True,
            )
        )

        if result.get("aborted"):
            return {
                "success": False,
                "error": f"aborted: {result.get('user_message', 'unknown')}",
                "report_path": "",
                "profile_complete": False,
            }

        report_path = result.get("report_path", "")
        profile_complete = result.get("profile_complete", False)
        return {
            "success": True,
            "error": "",
            "report_path": report_path,
            "profile_complete": profile_complete,
        }

    except Exception as e:
        return {"success": False, "error": str(e), "report_path": ""}


def run_batch(
    stocks: list,
    manifest: dict,
    window_start: str,
    window_end: str,
    limit: Optional[int] = None,
    force_refresh_bp: bool = False,
):
    """
    主批处理循环。

    策略：
    - 优先跑未完成的（pending）
    - 失败股票最多重试3次
    - 连续5只失败则暂停
    - 窗口结束后不开新任务
    """
    m_stocks = manifest.get("stocks", {})

    pending = []
    retry = []

    for s in stocks:
        code = manifest_pure_code(s["code"])
        info = m_stocks.get(code, {})
        status = info.get("status", "pending")
        attempts = info.get("attempts", 0)

        if status == "completed":
            continue
        elif status == "failed" and attempts < 3:
            retry.append(s)
        elif status == "pending":
            pending.append(s)
        else:
            continue

    todo = pending + retry
    if limit:
        todo = todo[:limit]

    if not todo:
        print("[BATCH] 没有需要分析的股票（全部已完成或重试次数超限）")
        return

    total = len(todo)
    print(f"[BATCH] 本轮待跑: {total} 只（pending={len(pending)}，retry={len(retry)}）")

    consecutive_errors = 0
    stopped_early = False

    for i, stock in enumerate(todo):
        if is_stop_requested():
            print(f"\n[BATCH] 收到中断信号，正在停止...")
            stopped_early = True
            break

        now = beijing_now()
        if time_to_stop(now, window_start, window_end):
            print(f"\n[BATCH] 窗口结束时间已到（{window_end}），停止开启新任务")
            stopped_early = True
            break

        code = manifest_pure_code(stock["code"])
        name = stock["name"]
        market = stock.get("market", "")

        print(f"\n[BATCH] [{i+1}/{total}] {name}({code}) {market} ...", end="", flush=True)

        was_pending = code not in m_stocks or m_stocks.get(code, {}).get("status") == "pending"
        old_row = m_stocks.get(code, {})
        m_stocks[code] = running_stock_entry(code, name, old_row)
        manifest["stocks"] = m_stocks
        save_manifest(manifest)

        result = run_single_stock(code, name, force_refresh=was_pending and force_refresh_bp)

        if result["success"]:
            flag = "" if result.get("profile_complete") else " [骨架]"
            mkt = mark_done(code, name, result, manifest)
            m_stocks[code] = manifest["stocks"][code]
            print(f" [OK]{flag} {result['report_path']} [{mkt}]")
            consecutive_errors = 0
        else:
            mkt = mark_failed(code, name, result["error"], manifest)
            m_stocks[code] = manifest["stocks"][code]
            print(f" [FAIL] {result['error'][:80]} [{mkt}]")
            consecutive_errors += 1

        if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
            print(f"\n[BATCH] 连续{consecutive_errors}只失败，暂停。修复后重试。")
            break

    manifest["stocks"] = m_stocks
    recount_combined_manifest(manifest)
    save_manifest(manifest)
    print_manifest_summary(manifest)

    if is_stop_requested():
        reason = "interrupted"
    elif stopped_early:
        reason = "window_end"
    else:
        reason = "all_done"
    write_completion_report(reason, manifest)


def write_completion_report(
    reason: str,
    manifest: dict = None,
) -> None:
    """批次结束时写入完成报告，供主会话检测并推送飞书通知"""
    if manifest is None:
        manifest = {}

    m_stocks = manifest.get("stocks", {})
    complete_count = sum(1 for v in m_stocks.values() if v.get("profile_complete"))
    done = manifest.get("completed", 0)
    fail = manifest.get("failed", 0)

    report = {
        "completion_time": beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
        "reason": reason,
        "total": manifest.get("total", 0),
        "completed": done,
        "failed": fail,
        "profile_complete": complete_count,
        "profile_incomplete": done - complete_count,
        "pending": manifest.get("pending", 0),
        "last_completed_code": manifest.get("last_completed_code", ""),
    }

    out_dir = os.path.dirname(COMPLETION_REPORT_PATH)
    os.makedirs(out_dir, exist_ok=True)
    with open(COMPLETION_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    reason_cn = {
        "window_end": "窗口时间到自然结束",
        "all_done": "全部股票分析完成",
        "interrupted": "被中断",
        "error": "运行异常",
    }.get(reason, reason)

    print(f"\n{'='*50}")
    print(f"  批处理 {reason_cn}！")
    print(f"  完成: {done} 只 | 失败: {fail} 只")
    if done > 0:
        print(f"  档案完整: {complete_count} | 档案骨架: {done - complete_count}")
    print(f"  最新完成: {report['last_completed_code']}")
    print(f"{'='*50}")
    print(f"  通知报告已写入: {COMPLETION_REPORT_PATH}")
    print(f"{'='*50}\n")
