#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
补全骨架档案脚本
只跑 Phase0（联网填充业务档案），不跑 Phase1/2/3
更新 manifest 中对应股票的 profile_complete 状态
"""
import asyncio
import json
import os
import sys
import logging

# UTF-8 输出（兼容 Windows GBK 控制台）
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.buffer)
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.buffer)

BATCH_DIR = r"D:\openclaw_workspace\skills\multi-agent-research"
MANIFEST_PATH = os.path.join(BATCH_DIR, "reports", "batch_manifest.json")
LIMIT = 200  # 每次最多补多少只

sys.path.insert(0, BATCH_DIR)

# 初始化日志（只打印关键信息）
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger()


def load_manifest():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_manifest(m):
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)


async def fill_single(code: str, name: str) -> bool:
    """对单只股票运行 Phase0（联网填充），返回是否成功"""
    try:
        from coordinator.phase0 import run_phase0
        result = await run_phase0(code, name, force_refresh=True)
        if result.get("success"):
            pc = result.get("profile_complete", False)
            logger.info(f"  OK | {name}({code}) | complete={pc}")
            return pc
        else:
            logger.warning(f"  FAIL | {name}({code}) | {result.get('error', 'unknown')}")
            return False
    except Exception as e:
        logger.error(f"  EXCEPTION | {name}({code}) | {e}")
        return False


async def main():
    manifest = load_manifest()
    stocks = manifest.get("stocks", {})

    # 找出已完成但档案骨架的
    incomplete = [
        (code, info) for code, info in stocks.items()
        if info.get("status") == "completed" and not info.get("profile_complete")
    ]

    total = len(incomplete)
    to_fill = incomplete[:LIMIT]

    print(f"\n{'='*50}")
    print(f"  Fill incomplete profiles (limit={LIMIT})")
    print(f"  Total to fill: {total} | This batch: {len(to_fill)}")
    print(f"{'='*50}\n")

    if not to_fill:
        print("No incomplete profiles found!")
        return

    # 加载 Phase0 所需模块
    from coordinator.logging_utils import setup_logging
    setup_logging()

    updated = 0
    for code, info in to_fill:
        name = info.get("name", "") or code
        ok = await fill_single(code, name)
        stocks[code]["profile_complete"] = ok
        updated += 1
        # 每10只保存一次进度
        if updated % 10 == 0:
            save_manifest(manifest)
            print(f"  [Progress saved {updated}/{len(to_fill)}]")

    # 最终保存
    save_manifest(manifest)

    complete_count = sum(1 for code, _ in to_fill if stocks[code].get("profile_complete"))
    print(f"\n{'='*50}")
    print(f"  Done! Filled: {updated} stocks")
    print(f"  Complete profiles: {complete_count} | Skeleton remained: {updated - complete_count}")
    print(f"{'='*50}")


if __name__ == "__main__":
    asyncio.run(main())
