"""技术面与均线/MACD 一致的一条风险描述。"""

from typing import Any, Dict, Optional


def technical_risk_item(technical_data: Optional[Dict]) -> Dict[str, Any]:
    """与 technical_data.data 中均线/MACD 一致的一条技术面风险。"""
    if not technical_data or not technical_data.get("success"):
        return {
            "risk": "技术面数据不足，趋势与动量风险需人工复核",
            "severity": "中",
            "probability": 45,
            "potential_impact": "-12%",
            "early_warning_signals": ["补齐行情与指标数据"],
        }

    d = technical_data.get("data") or {}
    ma = d.get("ma排列") or ""
    macd_sig = ""
    macd = d.get("macd") or {}
    if isinstance(macd, dict):
        macd_sig = str(macd.get("signal", "") or "")

    if ma == "空头排列":
        return {
            "risk": "技术面：均线空头排列，中期趋势偏弱",
            "severity": "高",
            "probability": 68,
            "potential_impact": "-18%",
            "early_warning_signals": ["均线空头排列", macd_sig or "MACD 弱势"],
        }
    if ma == "多头排列":
        sev = "中" if ("死叉" in macd_sig) else "中低"
        prob = 52 if ("死叉" in macd_sig) else 38
        return {
            "risk": "技术面：均线多头格局仍在，空头需警惕趋势反抽与假跌破",
            "severity": sev,
            "probability": prob,
            "potential_impact": "-12%" if ("死叉" in macd_sig) else "-8%",
            "early_warning_signals": [macd_sig or "MACD 状态", "关键均线支撑"],
        }
    return {
        "risk": "技术面：均线混乱排列，方向不明，假突破/来回洗盘风险",
        "severity": "中",
        "probability": 55,
        "potential_impact": "-12%",
        "early_warning_signals": [macd_sig or "MACD 待确认", "等待均线收敛后再判断趋势"],
    }
