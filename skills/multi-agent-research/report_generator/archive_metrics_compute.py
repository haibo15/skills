"""
单季度指标计算（依赖 fundamental_analyst 时可算 YoY/QoQ/趋势与基本面分）。
"""

import os
import sys
from typing import Dict, List

_AGENTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _AGENTS_DIR not in sys.path:
    sys.path.insert(0, _AGENTS_DIR)

try:
    from agents.fundamental_analyst.metrics import (
        _convert_cumulative_to_single,
        _pct_change,
        _detect_trend,
    )

    CALC_AVAILABLE = True
except ImportError:
    _convert_cumulative_to_single = None  # type: ignore
    _pct_change = None  # type: ignore
    _detect_trend = None  # type: ignore
    CALC_AVAILABLE = False


def compute_period_metrics(
    income_single: List[Dict], target_item: Dict, latest_metrics: Dict
) -> Dict:
    """
    为指定季度计算指标（用于历史季度存档）

    income_single: 去重并转当季值后的收入列表（按end_date倒序）
    target_item: 目标季度的当季数据字典
    latest_metrics: 最新季度的完整指标（用于取估值、ROE等不变指标）
    """
    if not CALC_AVAILABLE:
        return {}

    metrics = {}
    target_end_type = target_item.get("end_type", "")
    target_year = target_item.get("year", 0)

    metrics["revenue"] = target_item.get("revenue")
    metrics["n_income"] = target_item.get("n_income")
    metrics["basic_eps"] = target_item.get("basic_eps")

    yoy_rev = None
    yoy_np = None
    yoy_eps = None
    for prev in income_single[1:]:
        if prev.get("end_type") == target_end_type and prev.get("year") == target_year - 1:
            yoy_rev = _pct_change(target_item.get("revenue", 0), prev.get("revenue", 0))
            yoy_np = _pct_change(target_item.get("n_income", 0), prev.get("n_income", 0))
            yoy_eps = _pct_change(target_item.get("basic_eps", 0), prev.get("basic_eps", 0))
            break
    metrics["yoy_revenue"] = yoy_rev
    metrics["yoy_net_profit"] = yoy_np
    metrics["yoy_eps"] = yoy_eps

    idx = None
    for i, item in enumerate(income_single):
        if item.get("end_date") == target_item.get("end_date") and item.get("end_type") == target_end_type:
            idx = i
            break
    if idx is not None and idx + 1 < len(income_single):
        prev_q = income_single[idx + 1]
        metrics["qoq_revenue"] = _pct_change(target_item.get("revenue", 0), prev_q.get("revenue", 0))
        metrics["qoq_net_profit"] = _pct_change(target_item.get("n_income", 0), prev_q.get("n_income", 0))
        metrics["eps_qoq"] = _pct_change(target_item.get("basic_eps", 0), prev_q.get("basic_eps", 0))
    else:
        metrics["qoq_revenue"] = None
        metrics["qoq_net_profit"] = None
        metrics["eps_qoq"] = None

    all_revs = [x.get("revenue") for x in income_single]
    all_nps = [x.get("n_income") for x in income_single]
    all_eps = [x.get("basic_eps") for x in income_single]
    tgt_idx = None
    for i, x in enumerate(income_single):
        if (
            x.get("end_date") == target_item.get("end_date")
            and x.get("end_type") == target_end_type
        ):
            tgt_idx = i
            break
    if tgt_idx is not None:
        rev_series = all_revs[tgt_idx:]
        np_series = all_nps[tgt_idx:]
        eps_series = all_eps[tgt_idx:]
        metrics["revenue_trend"] = _detect_trend(rev_series) if len(rev_series) >= 3 else "insufficient_data"
        metrics["net_profit_trend"] = _detect_trend(np_series) if len(np_series) >= 3 else "insufficient_data"
        metrics["eps_trend"] = _detect_trend(eps_series) if len(eps_series) >= 3 else "insufficient_data"
    else:
        metrics["revenue_trend"] = "insufficient_data"
        metrics["net_profit_trend"] = "insufficient_data"
        metrics["eps_trend"] = "insufficient_data"

    metrics["pe_dynamic_est"] = latest_metrics.get("pe_dynamic_est")
    metrics["pe_ttm"] = latest_metrics.get("pe_ttm")
    metrics["pe"] = latest_metrics.get("pe")
    metrics["pb"] = latest_metrics.get("pb")
    metrics["ps_ttm"] = latest_metrics.get("ps_ttm")
    metrics["dv_ttm"] = latest_metrics.get("dv_ttm")
    metrics["eps_annual_est"] = latest_metrics.get("eps_annual_est")
    metrics["roe"] = latest_metrics.get("roe")
    metrics["gross_margin"] = latest_metrics.get("gross_margin")

    for k in (
        "industry_percentile",
        "forecast_vs_report",
        "express_vs_report",
        "ocf_to_netprofit",
        "debt_to_assets_pct",
        "cash_to_st_debt",
    ):
        v = latest_metrics.get(k)
        if v is not None:
            metrics[k] = v
    try:
        from agents.fundamental_analyst.financial_score import calculate_financial_score

        sc = calculate_financial_score(metrics)
        metrics["financial_score"] = sc["total"]
        metrics["financial_score_breakdown"] = {
            "growth": sc["growth_score"],
            "profitability": sc["profitability_score"],
            "valuation": sc["valuation_score"],
            "quality": sc.get("quality_score"),
        }
    except Exception:
        metrics["financial_score"] = latest_metrics.get("financial_score")
        metrics["financial_score_breakdown"] = latest_metrics.get("financial_score_breakdown")

    return metrics
