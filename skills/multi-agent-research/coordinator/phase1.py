"""
Phase 1: 基本面 + 技术 + 情绪 + 新闻
=====================================
【2026-03-24 重构自 coordinator.py】
"""

import os
import asyncio
import logging
from typing import Dict, Any

# 路径设置
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)

from coordinator.logging_utils import setup_logging
_logger = logging.getLogger(__name__)

# ============================================================================
# 导入分析师
# ============================================================================
try:
    from agents.fundamental_analyst.agent import get_fundamental_data
    from agents.technical_analyst.agent import get_technical_data
    _PHASE1_OK = True
except ImportError as e:
    _PHASE1_OK = False
    _logger.warning(f"[WARN] Phase 1 agents import failed: {e}")

try:
    from agents.sentiment_analyst.agent import get_sentiment_data
    from agents.news_analyst.agent import get_news_data
except ImportError:
    _logger.warning(f"[WARN] sentiment/news analyst import failed")

# ============================================================================
# 导入协调器共享模块
# ============================================================================
from coordinator.retry_policy import RetryContext, run_thread_with_retries
from coordinator.file_ops import _resolve_display_name
from agents.shared.business_profile_loader import resolve_business_profile_md


# ============================================================================
# 内部工具
# ============================================================================
def _strip_phase1_internal_flags(phase1: Dict[str, Any]) -> None:
    """协调器内部用字段（如 Tavily 429 打标），不进入对外 JSON 与研报。"""
    for key in ("sentiment", "news"):
        sub = phase1.get(key)
        if isinstance(sub, dict):
            sub.pop("_tavily_429", None)


# ============================================================================
# Phase 1 主函数
# ============================================================================
async def run_phase1(
    stock_code: str,
    stock_name: str,
    max_concurrency: int = 1,
    phase0_results: Dict = None,
) -> Dict:
    """
    Phase 1：先基本面（失败则整单短路）；
    再按 max_concurrency 决定技术/情绪是否并行；
    新闻最后串行并带重试（避免与情绪同时打 Tavily）。
    """
    results: Dict[str, Any] = {
        "fundamental": {"success": False},
        "technical":   {"success": False},
        "sentiment":   {"zt_count": 0, "dt_count": 0, "sentiment_temperature": 50},
        "news":        {"success": False},
    }

    if not _PHASE1_OK:
        _logger.warning("[WARN] Phase 1 agents not available")
        return results

    ctx = RetryContext()
    bp_md, _bp_ok = resolve_business_profile_md(stock_code, phase0_results)

    # ---- 基本面（带重试；仍失败则整单终止）----
    try:
        _logger.info(f"[Phase1] 基本面分析师 → {stock_name}")
        fund_res = await run_thread_with_retries(
            "fundamental",
            get_fundamental_data,
            (stock_code, bp_md),
            mode="fundamental",
            ctx=ctx,
        )
        results["fundamental"] = fund_res if fund_res else {"success": False}
        if results["fundamental"].get("success"):
            bi = results["fundamental"].get("data", {}).get("basic_info", {})
            _logger.info(
                f"[Phase1]   OK | {bi.get('name','?')} | PE={bi.get('pe','?')} | ROE={bi.get('roe','?')}%"
            )
        else:
            _logger.error("[Phase1]   FAIL - 基本面数据获取失败（整单将终止）")
            return results
    except Exception as e:
        _logger.error(f"[Phase1] ERROR - 基本面分析师异常（整单将终止）: {e}")
        results["fundamental"] = {"success": False, "error": str(e)}
        return results

    # ---- 技术 + 情绪 并行/串行 ----
    async def _tech():
        return await run_thread_with_retries(
            "technical",
            get_technical_data,
            (stock_code, "daily", bp_md),
            mode="dict_success",
            ctx=ctx,
        )

    async def _sent():
        return await run_thread_with_retries(
            "sentiment",
            get_sentiment_data,
            (stock_code, stock_name, 7, bp_md),
            mode="raise_only",
            ctx=ctx,
        )

    try:
        if max_concurrency >= 2:
            _logger.info(f"[Phase1] 技术分析师 + 情绪分析师（并行）→ {stock_name}")
            tech_res, sent_res = await asyncio.gather(_tech(), _sent(), return_exceptions=True)
        else:
            _logger.info(f"[Phase1] 技术分析师 → {stock_name}")
            tech_res = await _tech()
            _logger.info(f"[Phase1] 情绪分析师 → {stock_name}")
            sent_res = await _sent()

        if isinstance(tech_res, Exception):
            _logger.error(f"[Phase1] ERROR - 技术分析师异常: {tech_res}")
            tech_res = {"success": False}
        if isinstance(sent_res, Exception):
            _logger.warning(f"[Phase1] WARN - 情绪分析师异常: {sent_res}")
            sent_res = None

        results["technical"] = tech_res if tech_res else {"success": False}
        if results["technical"].get("success"):
            td = results["technical"].get("data", {})
            _logger.info(
                f"[Phase1]   OK | 技术 Price={td.get('current_price','?')} | {td.get('ma排列','?')}"
            )
        else:
            _logger.warning(f"[Phase1]   FAIL - 技术数据获取失败")

        if sent_res:
            results["sentiment"] = sent_res
            _logger.info(
                f"[Phase1]   OK | 情绪 温度={sent_res.get('sentiment_temperature','?')} | "
                f"涨停{sent_res.get('zt_count',0)}家/跌停{sent_res.get('dt_count',0)}家"
            )
        else:
            _logger.warning(f"[Phase1]   FAIL - 情绪数据获取失败")
    except Exception as e:
        _logger.warning(f"[Phase1] WARN - 技术/情绪分析师异常: {e}")

    # 情绪或技术可能触发 429：新闻前冷却
    cooldown = float(os.environ.get("TAVILY_POST_429_COOLDOWN_SEC", "5"))
    if ctx.tavily_429_hits > 0:
        _logger.info(f"[Phase1] Tavily 429 冷却 {cooldown}s 后再跑新闻")
        await asyncio.sleep(cooldown)

    # ---- 新闻：串行 + 重试 ----
    # 环境变量 SKIP_NEWS_SEARCH=1 跳过联网搜索（搜索通道故障时提速）
    if os.environ.get("SKIP_NEWS_SEARCH", "0") == "1":
        _logger.info(f"[Phase1] 新闻 → 跳过（SKIP_NEWS_SEARCH=1）")
        results["news"] = {"success": True, "data": {"news_count": 0, "headlines": []}}
    else:
        try:
            _logger.info(f"[Phase1] 新闻分析师 → {stock_name}")
            news_display_name = _resolve_display_name(stock_code, stock_name, results)
            news_res = await run_thread_with_retries(
                "news",
                get_news_data,
                (stock_code, news_display_name, 90, 30, 30, True, bp_md),
                mode="dict_success",
                ctx=ctx,
            )
            results["news"] = news_res if news_res else {"success": False}
            nc = results["news"].get("data", {}).get("news_count", results["news"].get("news_count", 0))
            if results["news"].get("success"):
                _logger.info(f"[Phase1]   OK | 新闻 {nc} 条")
            else:
                _logger.warning(f"[Phase1]   FAIL - 新闻数据获取失败")
        except Exception as e:
            _logger.warning(f"[Phase1] WARN - 新闻分析师异常: {e}")

    _strip_phase1_internal_flags(results)
    return results
