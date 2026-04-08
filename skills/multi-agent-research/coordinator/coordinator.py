"""
主协调器 (Coordinator) - 精简版
================================
多智能体投研框架的核心编排脚本。

模块划分 (2026-03-24 重构):
- logging_utils.py: 日志配置
- file_ops.py: 文件操作
- quote_fallback.py: 行情兜底
- retry_policy.py: 重试策略
- phase0.py: Phase 0 — 公司研究员（含 MiniMax 联网搜索填充）
- phase1.py: Phase 1 — 基本面 + 技术 + 情绪 + 新闻
- phase2.py: Phase 2 — 多头 + 空头 + 风控 + 组合
- coordinator.py: 主流程（analyze_stock + main）

使用方法：
    python coordinator.py 002602
    python coordinator.py 世纪华通(002602)
    python coordinator.py --refresh-profile 002602   # 强制重写 Phase0 业务档案（联网填充）

【2026-03-25 更新】Phase0 LLM 联网填充已恢复，每次运行自动联网搜索并生成完整档案。
"""

import os
import sys
import asyncio
import logging
from datetime import datetime
from typing import Dict, Optional
from zoneinfo import ZoneInfo

# 路径设置
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)
sys.path.insert(0, _BASE_DIR)

# 日志配置（自动初始化）
from coordinator.logging_utils import setup_logging
_logger = logging.getLogger(__name__)

# ============================================================================
# 导入 Phase 0/1/2（各自独立）
# ============================================================================
from coordinator.phase0 import run_phase0
from coordinator.phase1 import run_phase1
from coordinator.phase2 import run_phase2

# ============================================================================
# 导入文件操作
# ============================================================================
from coordinator.file_ops import parse_stock_input, save_report

# ============================================================================
# 工具函数
# ============================================================================
_BJ_TZ = ZoneInfo("Asia/Shanghai")


def _env_truthy(name: str) -> bool:
    v = os.environ.get(name, "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _resolve_business_profile_force_refresh(explicit: Optional[bool]) -> bool:
    if explicit is not None:
        return bool(explicit)
    return _env_truthy("BUSINESS_PROFILE_FORCE_REFRESH")


def is_beijing_weekday_peak_hours(now=None) -> bool:
    """工作日（周一至周五）北京时间 15:00–17:30（含边界）。"""
    tz = _BJ_TZ
    if now is None:
        n = datetime.now(tz)
    elif now.tzinfo is None:
        n = now.replace(tzinfo=tz)
    else:
        n = now.astimezone(tz)
    if n.weekday() >= 5:
        return False
    minutes = n.hour * 60 + n.minute
    return 15 * 60 <= minutes <= 17 * 60 + 30


def get_effective_max_concurrency() -> int:
    """FORCE_SERIAL=true -> 1（全串行）；否则为 2。"""
    if _env_truthy("FORCE_SERIAL"):
        return 1
    return 2


def log_scheduler_mode(max_concurrency: int) -> None:
    _logger.info(
        f"[Scheduler] max_concurrency={max_concurrency} | "
        f"FORCE_SERIAL={_env_truthy('FORCE_SERIAL')} | "
        f"beijing_peak_window={is_beijing_weekday_peak_hours()}"
    )


# ============================================================================
# 主流程
# ============================================================================
async def analyze_stock(
    stock_input: str,
    save: bool = True,
    refresh_business_profile: Optional[bool] = None,
    skip_bp_search: bool = True,
    *,
    phase1_no_mcp: bool = False,
    profile_only: bool = False,
) -> Dict:
    """
    完整分析流程：Phase 0 → Phase 1 → Phase 2 → Phase 3；
    基本面失败则跳过后续阶段。

    skip_bp_search=True  (默认): 跳过联网搜索，只用 LLM 训练知识
    skip_bp_search=False (用户要求): 联网搜索获取最新实时数据

    phase1_no_mcp: 港股专用；为 True 时 Phase1 不调用 mcporter 联网（对应旧 ``--no-search``）。
    profile_only: 为 True 时仅跑 Phase0（刷新业务档案）后返回，不跑 Phase1/2/3。
    """
    stock_code, stock_name = parse_stock_input(stock_input)

    max_concurrency = get_effective_max_concurrency()
    log_scheduler_mode(max_concurrency)

    _logger.info("=" * 40)
    _logger.info(f"[START] Multi-Agent Research: {stock_code} {stock_name}")
    _logger.info("=" * 40)

    # ---- Phase 0：公司研究员 ----
    _logger.info(f"[Phase0] 开始 - 公司业务研究 → {stock_name}")
    t_phase0 = datetime.now()
    phase0 = await run_phase0(stock_code, stock_name, force_refresh=refresh_business_profile, skip_search=skip_bp_search)
    _logger.info(f"[Phase0] 完成，耗时 {(datetime.now()-t_phase0).total_seconds():.1f}s")

    if phase0.get("stock_name"):
        stock_name = str(phase0["stock_name"]).strip() or stock_name

    if profile_only:
        disp = phase0.get("stock_name") or stock_name
        return {
            "stock_code": stock_code,
            "stock_name": disp,
            "phase0": phase0,
            "profile_complete": phase0.get("profile_complete", False),
            "phase1": {},
            "bull": {},
            "bear": {},
            "risk": {},
            "port": {},
            "report_path": "",
            "aborted": False,
            "profile_only": True,
            "total_time_s": (datetime.now() - t_phase0).total_seconds(),
        }

    # ---- Phase 1 ----
    _logger.info(f"[Phase1] 开始 - 基本面 + 技术分析 → {stock_name}")
    t0 = datetime.now()
    phase1 = await run_phase1(
        stock_code,
        stock_name,
        max_concurrency,
        phase0,
        phase1_no_mcp=phase1_no_mcp,
    )
    _logger.info(f"[Phase1] 完成，耗时 {(datetime.now()-t0).total_seconds():.1f}s")

    if not phase1.get("fundamental", {}).get("success"):
        _logger.error("[ABORT] 基本面失败 — 跳过 Phase2/Phase3，不写研报")
        return {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "phase0": phase0,
            "profile_complete": phase0.get("profile_complete", False),
            "phase1": phase1,
            "bull": {},
            "bear": {},
            "risk": {},
            "port": {},
            "report_path": "",
            "aborted": True,
            "abort_reason": "fundamental_failed",
        }

    # ---- Phase 2 ----
    _logger.info(f"[Phase2] 开始 - 辩论 + 风控 + 组合 → {stock_name}")
    t1 = datetime.now()
    bull, bear, risk, port = await run_phase2(stock_code, stock_name, phase1, max_concurrency, phase0)
    _logger.info(f"[Phase2] 完成，耗时 {(datetime.now()-t1).total_seconds():.1f}s")

    # ---- Phase 3 ----
    report_path = ""
    if save:
        _logger.info("[Phase3] 开始 - 生成研报...")
        t2 = datetime.now()
        md, report_path = save_report(stock_code, stock_name, phase1, bull, bear, risk, port, phase0)
        _logger.info(f"[Phase3] 完成，耗时 {(datetime.now()-t2).total_seconds():.1f}s")
        _logger.info(f"REPORT_PATH: {report_path}")

    return {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "phase0": phase0,
        "profile_complete": phase0.get("profile_complete", False),
        "phase1": phase1,
        "bull": bull,
        "bear": bear,
        "risk": risk,
        "port": port,
        "report_path": report_path,
        "aborted": False,
    }


def main(
    stock_input: str,
    refresh_business_profile: Optional[bool] = None,
    skip_bp_search: bool = True,
    save: bool = True,
    *,
    phase1_no_mcp: bool = False,
    profile_only: bool = False,
):
    """同步入口。

    skip_bp_search=True (默认): 只用 LLM 训练知识写档案
    skip_bp_search=False: 联网搜索后再写档案
    """
    try:
        result = asyncio.run(
            analyze_stock(
                stock_input,
                refresh_business_profile=refresh_business_profile,
                skip_bp_search=skip_bp_search,
                save=save,
                phase1_no_mcp=phase1_no_mcp,
                profile_only=profile_only,
            )
        )
        if result and result.get("aborted"):
            _logger.error(
                f"[DONE] 已终止: {result.get('abort_reason')} | "
                f"{result['stock_name']}({result['stock_code']})"
            )
        elif result:
            _logger.info(f"[DONE] 分析完成: {result['stock_name']}({result['stock_code']})")
        return result
    except Exception as e:
        _logger.error(f"[ERROR] 分析异常: {e}")
        import traceback; traceback.print_exc()
        return None


if __name__ == "__main__":
    import sys as _sys

    argv = _sys.argv[1:]
    refresh_bp: Optional[bool] = None
    with_search: bool = False
    profile_only: bool = False
    filtered: list = []
    for a in argv:
        if a in ("--refresh-profile", "--refresh-bp"):
            profile_only = True
            refresh_bp = True
        elif a == "--with-search":
            with_search = True
            refresh_bp = True  # --with-search 也强制刷新骨架
        else:
            filtered.append(a)

    if not filtered:
        print("""
╔══════════════════════════════════════════════════════════╗
║     Multi-Agent Research Framework - Coordinator        ║
╠══════════════════════════════════════════════════════════╣
║  Usage: python coordinator.py [options] <stock>          ║
║                                                          ║
║  Options:                                                ║
║    --refresh-profile, --refresh-bp  只刷新档案（不生成研报）║
║    --with-search                  Phase0联网搜索+LLM降级   ║
║                                        生成完整研报       ║
║                                                          ║
║  默认行为（无选项）：                                     ║
║    Phase0 复用缓存骨架档案 → 直接生成研报（节省token） ║
║                                                          ║
║  Examples:                                               ║
║    python coordinator.py 002602                          ║
║    python coordinator.py --with-search 002602            ║
║    python coordinator.py --refresh-profile 002602        ║
║    python coordinator.py 世纪华通(002602)                 ║
╚══════════════════════════════════════════════════════════╝
        """)
        _sys.exit(1)

    stock = " ".join(filtered)
    main(
        stock,
        refresh_business_profile=refresh_bp,
        skip_bp_search=not with_search,
        save=not profile_only,
        profile_only=profile_only,
    )
