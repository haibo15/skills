"""基本面指标提取、盈利质量与同业分位等空头信号。"""

import os
import sys
from typing import Any, Dict, List, Optional, Tuple

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

try:
    from agents.fundamental_analyst.agent import calculate_key_metrics

    _METRICS_OK = True
except ImportError:
    _METRICS_OK = False


def get_fundamental_metrics(
    fundamental_data: Dict, technical_data: Optional[Dict] = None
) -> Dict:
    """提取完整基本面指标（优先动态PE，其次TTM）"""
    if not fundamental_data or not fundamental_data.get("success"):
        return {}

    if _METRICS_OK:
        metrics = calculate_key_metrics(fundamental_data)
    else:
        metrics = {}

    current_price = None
    if technical_data and technical_data.get("success"):
        try:
            current_price = float(technical_data.get("data", {}).get("current_price", 0))
        except (TypeError, ValueError):
            current_price = None

    eps_annual = metrics.get("eps_annual_est")
    pe_ttm = metrics.get("pe_ttm")
    pe_static = metrics.get("pe")
    if current_price and eps_annual and eps_annual > 0:
        metrics["pe_dynamic_calc"] = round(current_price / eps_annual, 2)
    else:
        metrics["pe_dynamic_calc"] = None

    if metrics.get("pe_dynamic_calc") is not None:
        metrics["pe_main"] = metrics["pe_dynamic_calc"]
        metrics["pe_main_type"] = "动态(预估)"
    elif pe_ttm is not None:
        metrics["pe_main"] = pe_ttm
        metrics["pe_main_type"] = "TTM"
    elif pe_static is not None:
        metrics["pe_main"] = pe_static
        metrics["pe_main_type"] = "静态"
    else:
        metrics["pe_main"] = None
        metrics["pe_main_type"] = ""

    return metrics


def quality_signals_for_bearish(
    metrics: Dict[str, Any],
) -> Tuple[List[Dict], int, Dict[str, Any]]:
    """
    基于预告对齐、经营现金流/净利润比、同行业 PE 分位，生成空头额外风险条与评分修正。
    返回 (extra_key_risks, score_delta, earnings_quality_payload)。
    """
    payload: Dict[str, Any] = {
        "forecast_vs_report": metrics.get("forecast_vs_report"),
        "ocf_to_netprofit": metrics.get("ocf_to_netprofit"),
        "industry_percentile": metrics.get("industry_percentile"),
    }
    extra: List[Dict] = []
    delta = 0

    fvr = metrics.get("forecast_vs_report") or {}
    if fvr.get("comparable"):
        st = fvr.get("status")
        if st == "below_forecast_low":
            extra.append(
                {
                    "risk": "正式净利润低于业绩预告下限，存在业绩 miss 与预期落空风险",
                    "severity": "高",
                    "probability": 65,
                    "potential_impact": "-25%",
                    "early_warning_signals": ["预告区间失守", "下修盈利预测"],
                }
            )
            delta += 14
        elif st == "above_forecast_high":
            extra.append(
                {
                    "risk": "正式业绩高于预告上限，需甄别非经常性因素与可持续性",
                    "severity": "中",
                    "probability": 35,
                    "potential_impact": "-8%",
                    "early_warning_signals": ["预告偏保守", "关注一次性收益"],
                }
            )
            delta += 2

    ocf = metrics.get("ocf_to_netprofit")
    if ocf is not None:
        try:
            ocf_f = float(ocf)
        except (TypeError, ValueError):
            ocf_f = None
        if ocf_f is not None:
            if ocf_f < 0:
                extra.append(
                    {
                        "risk": "经营活动现金流净额为负或相对净利润极差，盈利质量与回款风险突出",
                        "severity": "高",
                        "probability": 60,
                        "potential_impact": "-20%",
                        "early_warning_signals": ["现金流背离利润", "营运资本恶化"],
                    }
                )
                delta += 18
            elif ocf_f < 0.5:
                extra.append(
                    {
                        "risk": "经营现金流相对净利润明显偏弱，利润含金量不足",
                        "severity": "中高",
                        "probability": 55,
                        "potential_impact": "-15%",
                        "early_warning_signals": ["OCF/净利润偏低", "应收与存货占用"],
                    }
                )
                delta += 12
            elif ocf_f < 0.8:
                extra.append(
                    {
                        "risk": "经营现金流相对净利润偏弱，需持续观察回款与营运资本",
                        "severity": "中",
                        "probability": 45,
                        "potential_impact": "-10%",
                        "early_warning_signals": ["现金流略弱于利润"],
                    }
                )
                delta += 6

    ip = metrics.get("industry_percentile") or {}
    if ip.get("ok"):
        pe_pct = ip.get("pe_ttm_percentile")
        try:
            pe_pct_f = float(pe_pct) if pe_pct is not None else None
        except (TypeError, ValueError):
            pe_pct_f = None
        if pe_pct_f is not None and pe_pct_f > 80:
            extra.append(
                {
                    "risk": "相对同业偏贵：PE(TTM) 在当日同行业截面中分位较高，估值回归与杀估值风险",
                    "severity": "中高",
                    "probability": 55,
                    "potential_impact": "-18%",
                    "early_warning_signals": ["同业估值对比偏贵", "业绩增速需匹配高估值"],
                }
            )
            delta += 8

    return extra, delta, payload
