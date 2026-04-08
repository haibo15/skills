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
from coordinator.market_kind import is_hk_stock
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
# 港股 Phase1（与 A 股同一编排；仅数据源不同，基本面见 hk.fundamental_data）
# ============================================================================
async def _run_phase1_hk(
    stock_code: str,
    stock_name: str,
    max_concurrency: int,
    bp_md: str,
    ctx: RetryContext,
    phase1_no_mcp: bool,
) -> Dict[str, Any]:
    from coordinator.hk.fundamental_data import (
        get_hk_fundamental_data,
        get_hk_fundamental_data_minimal,
    )
    from coordinator.hk.technical_bundle import get_hk_technical_data
    from coordinator.hk.search_data import search_hk_news, search_hk_sentiment
    from coordinator.hk.news_enrich import enrich_hk_news_for_pipeline, persist_hk_news_snapshot

    results: Dict[str, Any] = {
        "fundamental": {"success": False},
        "technical": {"success": False},
        "sentiment": {"zt_count": 0, "dt_count": 0, "sentiment_temperature": 50},
        "news": {"success": False},
    }

    try:
        _logger.info(f"[Phase1/HK] 基本面（非 Tushare）→ {stock_name}")

        def _hk_fund():
            if phase1_no_mcp:
                return get_hk_fundamental_data_minimal(stock_code, stock_name)
            return get_hk_fundamental_data(stock_code, stock_name, bp_md)

        fund_res = await run_thread_with_retries(
            "fundamental",
            _hk_fund,
            tuple(),
            mode="fundamental",
            ctx=ctx,
        )
        results["fundamental"] = fund_res if fund_res else {"success": False}
        if not results["fundamental"].get("success"):
            _logger.error("[Phase1/HK]   FAIL - 基本面")
            return results
        bi = results["fundamental"].get("data", {}).get("basic_info", {})
        _logger.info(
            f"[Phase1/HK]   OK | {bi.get('name','?')} | market={bi.get('market','港股')}"
        )
    except Exception as e:
        _logger.error(f"[Phase1/HK] ERROR - 基本面异常: {e}")
        results["fundamental"] = {"success": False, "error": str(e)}
        return results

    async def _tech_hk():
        def _call_tech():
            return get_hk_technical_data(
                stock_code, "daily", bp_md, stock_name=stock_name
            )

        return await run_thread_with_retries(
            "technical",
            _call_tech,
            tuple(),
            mode="dict_success",
            ctx=ctx,
        )

    async def _sent_hk():
        if phase1_no_mcp:

            def _sent_skip():
                return {
                    "success": True,
                    "sentiment_temperature": 50.0,
                    "sentiment_label": "中性",
                    "data": {
                        "social_sentiment": {
                            "source": "none",
                            "item_count": 0,
                            "sentiment_temperature": 50,
                        },
                        "xueqiu_sentiment": {
                            "source": "xueqiu",
                            "sentiment_temperature": None,
                            "fetch_error": "已跳过（--no-search）",
                        },
                    },
                }

            return await run_thread_with_retries(
                "sentiment", _sent_skip, tuple(), mode="raise_only", ctx=ctx
            )

        return await run_thread_with_retries(
            "sentiment",
            search_hk_sentiment,
            (stock_name, stock_code),
            mode="raise_only",
            ctx=ctx,
        )

    try:
        if max_concurrency >= 2:
            _logger.info(f"[Phase1/HK] 技术 + 情绪（并行）→ {stock_name}")
            tech_res, sent_res = await asyncio.gather(
                _tech_hk(), _sent_hk(), return_exceptions=True
            )
        else:
            _logger.info(f"[Phase1/HK] 技术 → {stock_name}")
            tech_res = await _tech_hk()
            _logger.info(f"[Phase1/HK] 情绪 → {stock_name}")
            sent_res = await _sent_hk()

        if isinstance(tech_res, Exception):
            _logger.error(f"[Phase1/HK] ERROR - 技术异常: {tech_res}")
            tech_res = {"success": False}
        if isinstance(sent_res, Exception):
            _logger.warning(f"[Phase1/HK] WARN - 情绪异常: {sent_res}")
            sent_res = None

        results["technical"] = tech_res if tech_res else {"success": False}
        if results["technical"].get("success"):
            td = results["technical"].get("data", {})
            _logger.info(
                f"[Phase1/HK]   OK | Price={td.get('current_price','?')} | {td.get('ma排列','?')}"
            )
        else:
            _logger.warning("[Phase1/HK]   FAIL - 技术")

        if sent_res:
            results["sentiment"] = sent_res
            _logger.info(
                f"[Phase1/HK]   OK | 情绪温度={sent_res.get('sentiment_temperature','?')}"
            )
        else:
            _logger.warning("[Phase1/HK]   FAIL - 情绪")
    except Exception as e:
        _logger.warning(f"[Phase1/HK] WARN - 技术/情绪异常: {e}")

    cooldown = float(os.environ.get("TAVILY_POST_429_COOLDOWN_SEC", "5"))
    if ctx.tavily_429_hits > 0:
        _logger.info(f"[Phase1] Tavily 429 冷却 {cooldown}s 后再跑新闻")
        await asyncio.sleep(cooldown)

    if os.environ.get("SKIP_NEWS_SEARCH", "0") == "1":
        _logger.info("[Phase1/HK] 新闻 → 跳过（SKIP_NEWS_SEARCH=1）")
        results["news"] = {"success": True, "data": {"news_count": 0}}
    elif phase1_no_mcp:
        _hk_raw_empty: Dict[str, Any] = {"success": True, "news": []}
        results["news"] = enrich_hk_news_for_pipeline(_hk_raw_empty)
        results["news"]["stock_code"] = stock_code
        results["news"]["stock_name"] = stock_name
        persist_hk_news_snapshot(_hk_raw_empty, stock_code, stock_name)
        if _hk_raw_empty.get("news_snapshot_path"):
            results["news"]["news_snapshot_path"] = _hk_raw_empty["news_snapshot_path"]
        if _hk_raw_empty.get("news_snapshot_error"):
            results["news"]["news_snapshot_error"] = _hk_raw_empty["news_snapshot_error"]
    else:
        try:
            _logger.info(f"[Phase1/HK] 新闻 → {stock_name}")

            def _hk_news():
                return search_hk_news(stock_name, stock_code)

            news_raw = await run_thread_with_retries(
                "news",
                _hk_news,
                tuple(),
                mode="dict_success",
                ctx=ctx,
            )
            nr = news_raw if isinstance(news_raw, dict) else {}
            results["news"] = enrich_hk_news_for_pipeline(nr)
            results["news"]["stock_code"] = stock_code
            results["news"]["stock_name"] = stock_name
            persist_hk_news_snapshot(nr, stock_code, stock_name)
            if nr.get("news_snapshot_path"):
                results["news"]["news_snapshot_path"] = nr["news_snapshot_path"]
            if nr.get("news_snapshot_error"):
                results["news"]["news_snapshot_error"] = nr["news_snapshot_error"]
            nc = len(nr.get("news") or [])
            _logger.info(f"[Phase1/HK]   OK | 新闻条目约 {nc} 条")
        except Exception as e:
            _logger.warning(f"[Phase1/HK] WARN - 新闻异常: {e}")

    _strip_phase1_internal_flags(results)
    return results


# ============================================================================
# Phase 1 主函数
# ============================================================================
async def run_phase1(
    stock_code: str,
    stock_name: str,
    max_concurrency: int = 1,
    phase0_results: Dict = None,
    *,
    phase1_no_mcp: bool = False,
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

    ctx = RetryContext()
    bp_md, _bp_ok = resolve_business_profile_md(stock_code, phase0_results)

    if is_hk_stock(stock_code):
        return await _run_phase1_hk(
            stock_code,
            stock_name,
            max_concurrency,
            bp_md,
            ctx,
            phase1_no_mcp,
        )

    if not _PHASE1_OK:
        _logger.warning("[WARN] Phase 1 agents not available")
        return results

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
