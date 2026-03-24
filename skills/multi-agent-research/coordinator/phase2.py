"""
Phase 2: 多头 + 空头 + 风控 + 组合决策
=========================================
【2026-03-24 重构自 coordinator.py】
"""

import os
import asyncio
import logging
from typing import Dict, Tuple, Any

# 路径设置
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)

from coordinator.logging_utils import setup_logging
_logger = logging.getLogger(__name__)

# ============================================================================
# 导入 Phase 2 研究员
# ============================================================================
try:
    from agents.bullish_researcher.agent import analyze_bullish
    _BULL_AVAILABLE = True
except ImportError:
    _BULL_AVAILABLE = False

try:
    from agents.bearish_researcher.agent import analyze_bearish
    _BEAR_AVAILABLE = True
except ImportError:
    _BEAR_AVAILABLE = False

try:
    from agents.risk_manager.agent import calculate_risk_metrics
    _RISK_AVAILABLE = True
except ImportError:
    _RISK_AVAILABLE = False

try:
    from agents.portfolio_manager.agent import make_portfolio_decision
    _PORT_AVAILABLE = True
except ImportError:
    _PORT_AVAILABLE = False

# ============================================================================
# 导入协调器共享模块
# ============================================================================
from coordinator.retry_policy import run_thread_with_retries
from coordinator.quote_fallback import resolve_current_price
from agents.shared.business_profile_loader import resolve_business_profile_md


# ============================================================================
# Phase 2 主函数
# ============================================================================
async def run_phase2(
    stock_code: str,
    stock_name: str,
    phase1_results: Dict,
    max_concurrency: int = 1,
    phase0_results: Dict = None,
) -> Tuple[Dict, Dict, Dict, Dict]:
    """
    Phase 2：多头/空头在 max_concurrency>=2 时可并行；
    风控与组合经理始终串行。
    """
    bull_data = {}
    bear_data = {}
    risk_data = {}
    port_data  = {}

    fund = phase1_results.get("fundamental", {})
    tech = phase1_results.get("technical", {})
    sent = phase1_results.get("sentiment", {})
    news = phase1_results.get("news", {})

    bp_md, _bp_ok = resolve_business_profile_md(stock_code, phase0_results)

    # 解析现价
    current_price, _price_src = resolve_current_price(tech, stock_code)
    if current_price:
        _logger.info(f"[Phase2] 现价 {_price_src} → {current_price}")
    else:
        _logger.warning("[Phase2] 无法解析现价，将跳过风控与组合经理")

    # ---- 多头 + 空头 ----
    try:
        if max_concurrency >= 2 and _BULL_AVAILABLE and _BEAR_AVAILABLE:
            _logger.info(f"[Phase2] 多头研究员 + 空头研究员（并行）→ {stock_name}")
            bull_data, bear_data = await asyncio.gather(
                run_thread_with_retries(
                    "bullish",
                    analyze_bullish,
                    (stock_code, stock_name, fund, tech, sent, news, bp_md),
                    mode="raise_only",
                ),
                run_thread_with_retries(
                    "bearish",
                    analyze_bearish,
                    (stock_code, stock_name, fund, tech, sent, news, bp_md),
                    mode="raise_only",
                ),
                return_exceptions=True,
            )
            if isinstance(bull_data, Exception):
                _logger.warning(f"[Phase2] WARN - 多头分析师异常: {bull_data}")
                bull_data = {}
            if isinstance(bear_data, Exception):
                _logger.warning(f"[Phase2] WARN - 空头分析师异常: {bear_data}")
                bear_data = {}
            if bull_data:
                _logger.info(f"[Phase2]   OK | 多头评分={bull_data.get('bullish_score','?')}")
            if bear_data:
                _logger.info(f"[Phase2]   OK | 空头评分={bear_data.get('bearish_score','?')}")
        else:
            if _BULL_AVAILABLE:
                _logger.info(f"[Phase2] 多头研究员 → {stock_name}")
                try:
                    bull_data = await run_thread_with_retries(
                        "bullish",
                        analyze_bullish,
                        (stock_code, stock_name, fund, tech, sent, news, bp_md),
                        mode="raise_only",
                    )
                    if bull_data:
                        _logger.info(f"[Phase2]   OK | 多头评分={bull_data.get('bullish_score','?')}")
                except Exception as e:
                    _logger.warning(f"[Phase2] WARN - 多头分析师异常: {e}")
            if _BEAR_AVAILABLE:
                _logger.info(f"[Phase2] 空头研究员 → {stock_name}")
                try:
                    bear_data = await run_thread_with_retries(
                        "bearish",
                        analyze_bearish,
                        (stock_code, stock_name, fund, tech, sent, news, bp_md),
                        mode="raise_only",
                    )
                    if bear_data:
                        _logger.info(f"[Phase2]   OK | 空头评分={bear_data.get('bearish_score','?')}")
                except Exception as e:
                    _logger.warning(f"[Phase2] WARN - 空头分析师异常: {e}")
    except Exception as e:
        _logger.warning(f"[Phase2] WARN - 多头/空头分析师异常: {e}")

    # ---- 风控 + 组合经理（串行）----
    if _RISK_AVAILABLE and current_price:
        try:
            _logger.info(f"[Phase2] 风险管理师 → {stock_name}")
            risk_data = await run_thread_with_retries(
                "risk",
                calculate_risk_metrics,
                (stock_code, stock_name, current_price, fund, tech, bull_data, bear_data, bp_md),
                mode="raise_only",
            )
            if risk_data:
                _logger.info(
                    f"[Phase2]   OK | 风险等级={risk_data.get('risk_assessment',{}).get('overall_risk_level','?')}"
                )
        except Exception as e:
            _logger.warning(f"[Phase2] WARN - 风控模块异常: {e}")

    if _PORT_AVAILABLE and current_price:
        try:
            _logger.info(f"[Phase2] 组合经理 → {stock_name}")
            port_data = await run_thread_with_retries(
                "portfolio",
                make_portfolio_decision,
                (
                    stock_code,
                    stock_name,
                    current_price,
                    fund,
                    tech,
                    sent,
                    news,
                    bull_data,
                    bear_data,
                    risk_data,
                    bp_md,
                ),
                mode="raise_only",
            )
            if port_data:
                dec = port_data.get("decision") or {}
                _logger.info(
                    f"[Phase2]   OK | 决策={dec.get('decision', '?')} | "
                    f"综合评分={dec.get('total_score', '?')}"
                )
        except Exception as e:
            _logger.warning(f"[Phase2] WARN - 组合经理异常: {e}")

    return bull_data, bear_data, risk_data, port_data
