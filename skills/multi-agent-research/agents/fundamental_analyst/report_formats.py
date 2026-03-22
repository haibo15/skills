"""
业绩预告 / 业绩快报 展示用结构化输出。
"""

from typing import Dict, List


def format_forecast(forecast_list: List[Dict]) -> Dict:
    """
    格式化业绩预告数据，提取关键信息

    Args:
        forecast_list: 业绩预告列表（来自 get_forecast）

    Returns:
        格式化后的业绩预告信息字典
    """
    if not forecast_list:
        return {"has_forecast": False}

    # 取最新一条
    latest = forecast_list[0]

    ftype = latest.get("type", "")
    p_min = latest.get("p_change_min")
    p_max = latest.get("p_change_max")
    np_min = latest.get("net_profit_min")   # 万元
    np_max = latest.get("net_profit_max")   # 万元
    last_np = latest.get("last_parent_net")  # 万元（去年同期）
    ann_date = latest.get("ann_date", "")
    end_date = latest.get("end_date", "")
    summary = latest.get("summary", "")
    reason = latest.get("change_reason", "")

    # 预告类型判断
    positive_types = {"预增", "扭亏", "续盈", "略增"}
    negative_types = {"预减", "首亏", "续亏", "略减"}

    if ftype in positive_types:
        signal = "positive"
        signal_emoji = "✅"
    elif ftype in negative_types:
        signal = "negative"
        signal_emoji = "⚠️"
    else:
        signal = "neutral"
        signal_emoji = "—"

    # 预告净利润范围（亿元）
    if np_min is not None and np_max is not None:
        np_range = f"{np_min/10000:.2f}亿 ~ {np_max/10000:.2f}亿"
    elif np_max is not None:
        np_range = f"≤{np_max/10000:.2f}亿"
    elif np_min is not None:
        np_range = f"≥{np_min/10000:.2f}亿"
    else:
        np_range = "—"

    # 变动幅度
    if p_min is not None and p_max is not None:
        p_range = f"{p_min:.1f}% ~ {p_max:.1f}%"
    elif p_max is not None:
        p_range = f"≤{p_max:.1f}%"
    elif p_min is not None:
        p_range = f"≥{p_min:.1f}%"
    else:
        p_range = "—"

    # 预告期标识（Q1/Q2/Q3/Q4）
    period_map = {"0331": "Q1", "0630": "Q2", "0930": "Q3", "1231": "Q4"}
    period_str = ""
    if end_date and len(end_date) >= 6:
        period_str = period_map.get(end_date[4:], "")

    # 公告日期格式化
    ann_str = f"{ann_date[:4]}-{ann_date[4:6]}-{ann_date[6:8]}" if ann_date and len(ann_date) >= 8 else ann_date

    return {
        "has_forecast": True,
        "period": period_str,
        "end_date": end_date,
        "ann_date": ann_str,
        "type": ftype,
        "type_signal": signal,
        "signal_emoji": signal_emoji,
        "p_range": p_range,
        "np_range": np_range,
        "last_net_profit": round(last_np/10000, 2) if last_np is not None else None,
        "summary": summary,
        "reason": reason,
    }


def format_express(express_list: List[Dict]) -> Dict:
    """
    格式化业绩快报（取公告日最新一条）。
    """
    if not express_list:
        return {"has_express": False}

    latest = express_list[0]
    end_date = latest.get("end_date", "")
    ann_date = latest.get("ann_date", "")
    ann_str = (
        f"{ann_date[:4]}-{ann_date[4:6]}-{ann_date[6:8]}"
        if ann_date and len(ann_date) >= 8
        else ann_date
    )
    period_map = {"0331": "Q1", "0630": "Q2", "0930": "Q3", "1231": "Q4"}
    period_str = period_map.get(end_date[4:], "") if end_date and len(end_date) >= 8 else ""

    return {
        "has_express": True,
        "period": period_str,
        "end_date": end_date,
        "ann_date": ann_str,
        "revenue": latest.get("revenue"),
        "n_income": latest.get("n_income"),
        "diluted_eps": latest.get("diluted_eps"),
        "diluted_roe": latest.get("diluted_roe"),
        "yoy_dedu_np": latest.get("yoy_dedu_np"),
        "perf_summary": latest.get("perf_summary") or "",
    }
