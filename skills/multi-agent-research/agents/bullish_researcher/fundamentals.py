"""基本面指标：与空头一致的主力 PE 口径。"""

import os
import sys
from typing import Dict, Optional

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
