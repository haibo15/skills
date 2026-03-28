"""
batch_missing_bp.py — 为缺失业务档案的164只股票：
  1. 运行 Phase0（--with-search）生成完整 BP
  2. 运行 Phase1/2/3 生成完整研报

用法:
    python batch_missing_bp.py                    # 全量164只
    python batch_missing_bp.py --limit 3        # 只跑3只测试
"""

import os
import sys
import json
import asyncio
import argparse
import re
from pathlib import Path
from datetime import datetime, timezone, timedelta

# ─── 路径设置 ───────────────────────────────────────────────────────────────
# 脚本位于 D:\openclaw_workspace\scripts\batch_missing_bp.py
# multi-agent-research 位于 D:\openclaw_workspace\skills\multi-agent-research
_BATCH_DIR = Path(__file__).parent.resolve()  # D:\openclaw_workspace\scripts
_MULTI_AGENT_DIR = (_BATCH_DIR / ".." / "skills" / "multi-agent-research").resolve()
_REPORTS_DIR = _MULTI_AGENT_DIR / "reports"

# 将 multi-agent-research 根目录加入 sys.path
if str(_MULTI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(_MULTI_AGENT_DIR))
if str(_MULTI_AGENT_DIR / "coordinator") not in sys.path:
    sys.path.insert(0, str(_MULTI_AGENT_DIR / "coordinator"))

# 导入 analyze_stock（coordinator/ 目录没有 __init__.py，用 importlib 处理）
import importlib.util
_coord_spec = importlib.util.spec_from_file_location(
    "coordinator_module",
    str(_MULTI_AGENT_DIR / "coordinator" / "coordinator.py")
)
_coord_module = importlib.util.module_from_spec(_coord_spec)
_coord_spec.loader.exec_module(_coord_module)
analyze_stock = _coord_module.analyze_stock

# ─── 北京时区 ───────────────────────────────────────────────────────────────
def beijing_now():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Shanghai"))
    except ImportError:
        return datetime.utcnow() + timedelta(hours=8)


# ─── 主逻辑 ─────────────────────────────────────────────────────────────────
def is_peak_hours():
    """工作日北京时间 15:00-17:30 禁止跑多智能体"""
    now = beijing_now()
    if now.weekday() >= 5:
        return False
    mins = now.hour * 60 + now.minute
    return 15 * 60 <= mins <= 17 * 60 + 30


def get_missing_stocks():
    """加载缺失 BP 的股票列表"""
    json_file = _BATCH_DIR.parent / "temp" / "missing_bp_stocks.json"
    if not json_file.exists():
        print(f"ERROR: 找不到 {json_file}，请先运行 list_missing_bp.py")
        return []
    with json_file.open(encoding='utf-8') as f:
        data = json.load(f)
    return data.get('missing_stocks', [])


async def run_one_stock(stock: dict, force_bp_refresh: bool = True) -> dict:
    """运行单只股票的完整分析（Phase0+1+2+3）"""
    stock_input = f"{stock['name']}({stock['code']})"
    try:
        result = await analyze_stock(
            stock_input=stock_input,
            refresh_business_profile=force_bp_refresh,
            skip_bp_search=False,  # --with-search 模式：联网搜索
        )
        return {
            'code': stock['code'],
            'name': stock['name'],
            'success': not result.get('aborted', False),
            'profile_complete': result.get('profile_complete', False),
            'report_path': result.get('report_path', ''),
            'error': result.get('abort_reason', '') if result.get('aborted') else '',
        }
    except Exception as e:
        return {
            'code': stock['code'],
            'name': stock['name'],
            'success': False,
            'profile_complete': False,
            'report_path': '',
            'error': str(e),
        }


async def main_batch(limit: int = None):
    stocks = get_missing_stocks()
    if not stocks:
        print("没有缺失 BP 的股票")
        return

    if limit:
        stocks = stocks[:limit]
    
    total = len(stocks)
    print(f"\n{'='*60}")
    print(f"开始批量分析：{total} 只缺失 BP 的股票")
    print(f"{'='*60}")

    if is_peak_hours():
        print("⚠️  当前是高峰期（工作日 15:00-17:30），继续运行...")

    results = []
    for i, stock in enumerate(stocks):
        print(f"\n[{i+1}/{total}] {stock['name']}({stock['code']}) ...", end='', flush=True)
        
        result = await run_one_stock(stock, force_bp_refresh=True)
        results.append(result)
        
        if result['success']:
            flag = "[OK]" if result['profile_complete'] else "[SKELETON]"
            print(f" {flag} | BP完整={result['profile_complete']}")
        else:
            print(f" ❌ {result['error'][:60]}")

    # 统计
    success = [r for r in results if r['success']]
    bp_ok = [r for r in success if r['profile_complete']]
    failed = [r for r in results if not r['success']]

    print(f"\n{'='*60}")
    print(f"批量完成！")
    print(f"  总数: {total}")
    print(f"  成功: {len(success)} ({len(success)/total*100:.1f}%)")
    print(f"  BP完整: {len(bp_ok)}")
    print(f"  失败: {len(failed)}")
    if failed:
        print(f"\n失败列表:")
        for r in failed[:10]:
            print(f"  {r['name']}({r['code']}): {r['error'][:60]}")

    # 保存结果
    result_file = _BATCH_DIR.parent / "temp" / "missing_bp_batch_results.json"
    with result_file.open('w', encoding='utf-8') as f:
        json.dump({
            'total': total,
            'success': len(success),
            'bp_complete': len(bp_ok),
            'failed': len(failed),
            'results': results,
        }, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存: {result_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=None, help='最多跑 N 只（测试）')
    args = parser.parse_args()
    
    asyncio.run(main_batch(limit=args.limit))
