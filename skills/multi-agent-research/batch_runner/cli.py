"""命令行参数与 main。"""

import argparse
import json
import os
import signal

from .manifest import (
    load_manifest,
    manifest_market_for_pure_code,
    manifest_pure_code,
    manifest_ts_code,
    new_empty_manifest,
    print_manifest_summary,
    save_manifest,
)
from .paths import (
    DEFAULT_WINDOW_END,
    DEFAULT_WINDOW_START,
    SPLIT_MANIFESTS,
)
from .runner import run_batch, write_completion_report
from .state import request_stop
from .stock_list import get_stock_list
from .window import beijing_now, is_in_window, wait_until_window_start


def parse_args():
    parser = argparse.ArgumentParser(description="A股全量批量分析调度器")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="跑全量")
    group.add_argument("--status", action="store_true", help="查看当前进度")
    group.add_argument("--retry-failed", action="store_true", help="重试失败的股票")

    parser.add_argument("--limit", type=int, default=None, help="最多跑 N 只（测试用）")
    parser.add_argument("--reset", action="store_true", help="清除所有状态，重新开始")
    parser.add_argument(
        "--window-start",
        default=DEFAULT_WINDOW_START,
        help=f"窗口开始时间（默认 {DEFAULT_WINDOW_START}）",
    )
    parser.add_argument(
        "--window-end",
        default=DEFAULT_WINDOW_END,
        help=f"窗口结束时间（默认 {DEFAULT_WINDOW_END}）",
    )
    parser.add_argument("--no-sleep", action="store_true", help="不等待窗口，立即开始")
    parser.add_argument(
        "--force-refresh-bp",
        action="store_true",
        help="强制刷新 Phase0 骨架档案（覆盖磁盘已有档案）",
    )
    parser.add_argument(
        "--market",
        default=None,
        help="只跑指定市场（沪市主板/深市主板/科创板/创业板/北交所）",
    )
    parser.add_argument(
        "--from-manifest-only",
        action="store_true",
        help="只使用manifest已有股票，不从Tushare追加新股（配合--market使用）",
    )

    parser.add_argument(
        "--codes",
        help="直接指定待分析股票代码列表，逗号分隔，如: 600519,000858,300750",
    )

    parser.add_argument(
        "--pick",
        type=int,
        default=None,
        help="从指定 manifest 中挑选 N 只未完成的股票（配合 --manifest 使用）",
    )

    parser.add_argument(
        "--all-incomplete",
        action="store_true",
        help="把指定 manifest 中所有未完成的股票全部跑完（配合 --manifest 使用）",
    )

    parser.add_argument(
        "--manifest",
        choices=["沪市主板", "深市主板", "科创板", "创业板", "北交所"],
        help="指定 manifest 板块（沪市主板/深市主板/科创板/创业板/北交所）",
    )

    return parser.parse_args()


def _run_manifest_from_stocks(stocks: list, manifest: dict, args):
    """
    模式A/B/C 的公共逻辑：
    初始化 manifest 条目 → 窗口判断 → 执行 batch
    """

    if not stocks:
        print("[BATCH] 没有需要分析的股票")
        return

    def on_interrupt(signum, frame):
        request_stop()
        print("\n[BATCH] 收到 Ctrl+C，下一只完成后停止...")

    signal.signal(signal.SIGINT, on_interrupt)
    signal.signal(signal.SIGTERM, on_interrupt)

    existing_codes = set(manifest.get("stocks", {}).keys())
    for s in stocks:
        c = manifest_pure_code(s["code"])
        if c not in existing_codes:
            mkt = manifest_market_for_pure_code(c)
            nm = s.get("name", c)
            manifest["stocks"][c] = {
                "status": "pending",
                "name": nm,
                "stock_name": nm,
                "market": mkt,
                "ts_code": s.get("ts_code") or manifest_ts_code(c, mkt),
                "attempts": 0,
                "last_attempt": "",
                "error": "",
                "report_path": "",
                "profile_complete": False,
            }

    manifest["total"] = len(stocks)
    manifest["pending"] = sum(
        1 for info in manifest["stocks"].values() if info.get("status") == "pending"
    )
    manifest["completed"] = sum(
        1 for info in manifest["stocks"].values() if info.get("status") == "completed"
    )
    manifest["failed"] = sum(
        1 for info in manifest["stocks"].values() if info.get("status") == "failed"
    )
    save_manifest(manifest)

    print_manifest_summary(manifest)

    if not args.no_sleep:
        now = beijing_now()
        if not is_in_window(now, args.window_start, args.window_end):
            wait_until_window_start(args.window_start, args.window_end)
        else:
            print(f"[BATCH] 当前在窗口内（{args.window_start}-{args.window_end}），立即开始")
    else:
        print(f"[BATCH] --no-sleep，跳过窗口等待")

    try:
        run_batch(
            stocks=stocks,
            manifest=manifest,
            window_start=args.window_start,
            window_end=args.window_end,
            limit=args.limit,
            force_refresh_bp=args.force_refresh_bp,
        )
    except Exception as e:
        print(f"\n[BATCH] 运行异常: {e}")
        import traceback

        traceback.print_exc()
        write_completion_report("error", manifest)


def main():
    args = parse_args()

    def on_interrupt(signum, frame):
        request_stop()
        print("\n[BATCH] 收到 Ctrl+C，下一只完成后停止...")

    signal.signal(signal.SIGINT, on_interrupt)
    signal.signal(signal.SIGTERM, on_interrupt)

    manifest = load_manifest()

    if args.status:
        print_manifest_summary(manifest)
        return

    if args.reset:
        manifest = new_empty_manifest()
        save_manifest(manifest)
        print("[BATCH] 进度已清除，重新开始")

    if args.codes:
        code_list = [c.strip() for c in args.codes.split(",") if c.strip()]
        all_stocks = get_stock_list()
        code_to_stock = {s["code"]: s for s in all_stocks}
        stocks = []
        for c in code_list:
            if c in code_to_stock:
                stocks.append(code_to_stock[c])
            else:
                found = False
                for prefix in ("SZ", "SH"):
                    prefixed = c if c.startswith(prefix) else f"{prefix}{c}"
                    if prefixed in code_to_stock:
                        stocks.append(code_to_stock[prefixed])
                        found = True
                        break
                if not found:
                    print(f"[BATCH] 警告: 找不到股票 {c}，跳过")
        print(f"[BATCH] 模式A: 直接指定 {len(stocks)} 只股票")
        _run_manifest_from_stocks(stocks, manifest, args)

    elif args.pick is not None:
        if not args.manifest:
            print("[BATCH] 错误: --pick 需要配合 --manifest 使用")
            return
        manifest_path = SPLIT_MANIFESTS.get(args.manifest)
        if not manifest_path or not os.path.exists(manifest_path):
            print(f"[BATCH] 错误: 找不到 {args.manifest} 的 manifest 文件")
            return
        with open(manifest_path, "r", encoding="utf-8") as f:
            m_data = json.load(f)
        pending = [
            {
                "code": code,
                "name": info.get("name", code),
                "market": info.get("market", args.manifest),
            }
            for code, info in m_data.get("stocks", {}).items()
            if info.get("status") == "pending"
        ]
        stocks = pending[: args.pick]
        print(f"[BATCH] 模式B: 从 {args.manifest} 挑选 {len(stocks)} 只未完成的")
        _run_manifest_from_stocks(stocks, manifest, args)

    elif args.all_incomplete:
        if not args.manifest:
            print("[BATCH] 错误: --all-incomplete 需要配合 --manifest 使用")
            return
        manifest_path = SPLIT_MANIFESTS.get(args.manifest)
        if not manifest_path or not os.path.exists(manifest_path):
            print(f"[BATCH] 错误: 找不到 {args.manifest} 的 manifest 文件")
            return
        with open(manifest_path, "r", encoding="utf-8") as f:
            m_data = json.load(f)
        stocks = [
            {
                "code": code,
                "name": info.get("name", code),
                "market": info.get("market", args.manifest),
            }
            for code, info in m_data.get("stocks", {}).items()
            if info.get("status") == "pending"
        ]
        print(f"[BATCH] 模式C: {args.manifest} 全部未完成的 {len(stocks)} 只")
        _run_manifest_from_stocks(stocks, manifest, args)

    else:
        stocks = get_stock_list()

        if args.market:
            market_filter = args.market
            stocks = [s for s in stocks if s.get("market") == market_filter]
            print(f"[BATCH] 只跑市场: {market_filter}，共 {len(stocks)} 只")

        if args.from_manifest_only and args.market:
            split_manifest_path = SPLIT_MANIFESTS.get(args.market)
            if split_manifest_path and os.path.exists(split_manifest_path):
                with open(split_manifest_path, "r", encoding="utf-8") as f:
                    split_data = json.load(f)
                stocks = [
                    {"code": code, "name": info.get("name", ""), "market": args.market}
                    for code, info in split_data.get("stocks", {}).items()
                    if info.get("status") == "pending"
                ]
                print(f"[BATCH] 从manifest加载待跑股票: {len(stocks)} 只（不追加新股）")
            else:
                print(f"[BATCH] 警告: 找不到 {args.market} 的manifest文件")

        existing_codes = set(manifest.get("stocks", {}).keys())

        for s in stocks:
            if s["code"] not in existing_codes:
                manifest["stocks"][s["code"]] = {
                    "status": "pending",
                    "name": s["name"],
                    "market": s.get("market", ""),
                    "attempts": 0,
                    "last_attempt": "",
                    "error": "",
                    "report_path": "",
                    "profile_complete": False,
                }

        manifest["total"] = len(stocks)
        manifest["pending"] = sum(
            1 for info in manifest["stocks"].values() if info.get("status") == "pending"
        )
        manifest["completed"] = sum(
            1 for info in manifest["stocks"].values() if info.get("status") == "completed"
        )
        manifest["failed"] = sum(
            1 for info in manifest["stocks"].values() if info.get("status") == "failed"
        )
        save_manifest(manifest)

        print_manifest_summary(manifest)

        if not args.no_sleep:
            now = beijing_now()
            if not is_in_window(now, args.window_start, args.window_end):
                wait_until_window_start(args.window_start, args.window_end)
            else:
                print(f"[BATCH] 当前在窗口内（{args.window_start}-{args.window_end}），立即开始")
        else:
            print(f"[BATCH] --no-sleep，跳过窗口等待")

        if args.all or args.retry_failed:
            try:
                run_batch(
                    stocks=stocks,
                    manifest=manifest,
                    window_start=args.window_start,
                    window_end=args.window_end,
                    limit=args.limit,
                    force_refresh_bp=args.force_refresh_bp,
                )
            except Exception as e:
                print(f"\n[BATCH] 运行异常: {e}")
                import traceback

                traceback.print_exc()
                write_completion_report("error", manifest)
        else:
            print_manifest_summary(manifest)
            print("用法示例：")
            print("  python batch_runner.py --all                    # 跑全量")
            print("  python batch_runner.py --all --limit 10        # 跑前10只")
            print("  python batch_runner.py --status                # 看进度")
            print("  python batch_runner.py --retry-failed          # 重试失败股票")
            print("  python batch_runner.py --codes 600519,000858  # 模式A：直接指定")
            print("  python batch_runner.py --pick 50 --manifest 创业板  # 模式B")
            print("  python batch_runner.py --manifest 科创板 --all-incomplete  # 模式C")
