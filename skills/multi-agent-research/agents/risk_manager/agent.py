"""
风险管理师 (Risk Manager)
=======================
仓位计算、止损体系、组合风控。

使用方法：
    sessions_spawn(
        runtime="subagent",
        task="使用风险管理师角色，基于以下数据计算仓位和止损：{analyst_data}",
        env={}
    )
"""

import sys
import io
from datetime import datetime
from typing import Dict, Any, Optional

# 潜在跌幅过小视为无效，避免除零
_MIN_DOWNSIDE_PCT = 1e-9

# 无多头情景时的中性默认胜率（避免缺数据时与 17/15 结构稳定得到负期望）
_DEFAULT_WIN_NEUTRAL = 0.50


def _default_support_levels(current_price: float) -> list:
    """无近期低点时，用现价比例估算参考支撑（非固定魔法价）。"""
    return [
        round(current_price * 0.93, 2),
        round(current_price * 0.88, 2),
        round(current_price * 0.82, 2),
    ]


def _liquidity_risk_from_technical(technical_data: Optional[Dict]) -> tuple:
    """
    流动性风险：优先用量比/量价描述；无数据则「未知」。
    返回 (label, detail) label ∈ {低, 中, 高, 未知}
    """
    if not technical_data or not technical_data.get("success"):
        return "未知", "无技术面数据"
    vol = technical_data.get("data", {}).get("volume", {})
    ratio = vol.get("volume_ratio")
    analysis = str(vol.get("analysis", "") or "")
    try:
        r = float(ratio) if ratio is not None else None
    except (TypeError, ValueError):
        r = None
    if r is None:
        return "未知", "无量比"
    if r < 0.65 or "缩量" in analysis:
        return "高", "量比偏低或缩量，冲击成本与滑点风险上升"
    if r > 1.3 or "放量" in analysis:
        return "低", "量能与量比相对充足"
    return "中", "量能一般"


def _risk_confidence_score(
    fund_ok: bool,
    tech_ok: bool,
    inputs_degraded: bool,
) -> tuple:
    """置信度与简短理由。"""
    base = 52
    reasons = []
    if fund_ok:
        base += 12
        reasons.append("基本面可用")
    else:
        reasons.append("基本面缺失")
    if tech_ok:
        base += 12
        reasons.append("技术面可用")
    else:
        reasons.append("技术面缺失")
    if not inputs_degraded:
        base += 10
        reasons.append("多空情景齐全")
    else:
        reasons.append("多空情景不完整")
    return min(92, base), "；".join(reasons)


def _safe_float_pe(raw: Any, default: Optional[float] = None) -> Optional[float]:
    """PE 等数值可能为字符串，统一转 float。"""
    if raw is None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        return default


def kelly_formula(upside_pct: float, downside_pct: float, win_prob: float) -> Dict:
    """
    半凯利公式计算最优仓位
    
    Args:
        upside_pct: 潜在涨幅（百分比，如 20 表示 20%）
        downside_pct: 潜在跌幅（百分比，如 -15 表示 -15%）
        win_prob: 获胜概率（0-1）
    
    Returns:
        仓位建议字典。负期望（凯利≤0）时 recommended 为 0，不设「试仓下限」。
    """
    down = abs(float(downside_pct)) if downside_pct is not None else 0.0
    up = abs(float(upside_pct)) if upside_pct is not None else 0.0
    try:
        p = float(win_prob)
    except (TypeError, ValueError):
        p = 0.45
    p = max(0.0, min(1.0, p))
    q = 1.0 - p

    if down < _MIN_DOWNSIDE_PCT:
        return {
            "full_kelly": 0.0,
            "half_kelly": 0.0,
            "simple_estimate": 0.0,
            "recommended": 0.0,
            "max_allowed": 0.25,
            "min_required": 0.0,
            "kelly_invalid_reason": "downside_pct≈0，无法定义赔率",
        }

    b = up / down
    kelly = (b * p - q) / b
    half_k_raw = kelly / 2.0
    half_kelly = max(0.0, half_k_raw)
    simple_position = min(0.5, max(0.0, (up / down) * p * 0.5))

    # 正期望：半凯利上限 20%；负期望：0（不强制 5% 试仓）
    if half_kelly <= 0.0:
        rec = 0.0
    else:
        rec = min(0.2, half_kelly)

    return {
        "full_kelly": max(0.0, kelly),
        "half_kelly": half_kelly,
        "simple_estimate": simple_position,
        "recommended": rec,
        "max_allowed": 0.25,
        "min_required": 0.0,
    }


def calculate_risk_metrics(stock_code: str, stock_name: str,
                          current_price: float,
                          fundamental_data: Dict = None,
                          technical_data: Dict = None,
                          bullish_data: Dict = None,
                          bearish_data: Dict = None,
                          business_profile_md: str = "") -> Dict:
    """
    计算风控指标
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        current_price: 当前价格
        fundamental_data: 基本面数据
        technical_data: 技术面数据
        bullish_data: 多头数据
        bearish_data: 空头数据
        business_profile_md: Phase0 公司业务档案（用于监测清单与业务风险提醒）
    """
    # 多空情景是否齐全（缺一则用中性默认胜率，且标记 inputs_degraded）
    has_bull = bool(bullish_data and bullish_data.get("bull_case"))
    has_bear = bool(bearish_data and bearish_data.get("bear_case"))
    inputs_degraded = not (has_bull and has_bear)
    if inputs_degraded:
        if not has_bull and not has_bear:
            degraded_reason = "缺少多头与空头情景"
        elif not has_bull:
            degraded_reason = "缺少多头情景"
        else:
            degraded_reason = "缺少空头情景"
    else:
        degraded_reason = ""

    result = {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "current_price": current_price,
        "timestamp": datetime.now().strftime("%Y-%m-%d"),
        "inputs_degraded": inputs_degraded,
    }

    # 提取关键数据
    upside = 17  # 默认潜在涨幅
    downside = 15  # 默认潜在跌幅

    if has_bull:
        try:
            upside = float(bullish_data["bull_case"]["base_case"]["upside_pct"])
        except (KeyError, TypeError, ValueError):
            pass
    if has_bear:
        try:
            downside = abs(float(bearish_data["bear_case"]["base_case"]["downside_pct"]))
        except (KeyError, TypeError, ValueError):
            pass

    if has_bull:
        try:
            win_prob = float(bullish_data["bull_case"]["base_case"]["probability"]) / 100.0
            win_prob = max(0.0, min(1.0, win_prob))
        except (KeyError, TypeError, ValueError):
            win_prob = _DEFAULT_WIN_NEUTRAL
    else:
        # 无多头情景：不用默认 0.45（易与 17/15 结构组合成负期望），改用中性胜率
        win_prob = _DEFAULT_WIN_NEUTRAL

    # 计算仓位
    kelly_result = kelly_formula(upside, downside, win_prob)

    result["position_calculator"] = {
        "inputs_degraded": inputs_degraded,
        "inputs_degraded_reason": degraded_reason if inputs_degraded else None,
        "upside_pct": upside,
        "downside_pct": downside,
        "win_probability": win_prob,
        **kelly_result,
    }
    
    # 风险等级评估
    risk_score = 50
    
    # PE风险（数值安全比较）
    if fundamental_data and fundamental_data.get('success'):
        raw_pe = fundamental_data.get('data', {}).get('basic_info', {}).get('pe')
        pe = _safe_float_pe(raw_pe, 50.0)
        if pe is not None:
            if pe > 80:
                risk_score += 15
            if pe > 100:
                risk_score += 10
    
    # 技术面风险 + 布林宽度（波动标签与加分共用同一计算）
    vol_label = "未知"
    boll_width_pct: Optional[float] = None
    if technical_data and technical_data.get('success'):
        td = technical_data.get('data', {})
        if td.get('ma排列') == '空头排列':
            risk_score += 10
        macd = td.get('macd', {}).get('signal', '')
        if isinstance(macd, str) and '死叉' in macd:
            risk_score += 5

        boll = td.get('boll', {})
        upper = boll.get('upper', 0)
        lower = boll.get('lower', 0)
        try:
            u = float(upper) if upper is not None else 0.0
            lo = float(lower) if lower is not None else 0.0
        except (TypeError, ValueError):
            u, lo = 0.0, 0.0
        if u and lo and u > lo:
            boll_width_pct = (u - lo) / lo * 100
            if boll_width_pct > 20:
                risk_score += 10
                vol_label = "高"
            elif boll_width_pct > 10:
                vol_label = "中"
            else:
                vol_label = "低"
    
    liq_label, liq_detail = _liquidity_risk_from_technical(technical_data)
    fund_ok = bool(fundamental_data and fundamental_data.get("success"))
    tech_ok = bool(technical_data and technical_data.get("success"))
    conf_score, conf_reason = _risk_confidence_score(fund_ok, tech_ok, inputs_degraded)

    result["risk_assessment"] = {
        "overall_risk_level": "高" if risk_score > 60 else "中" if risk_score > 40 else "低",
        "risk_score": min(100, risk_score),
        "volatility": vol_label,
        "boll_width_pct": round(boll_width_pct, 2) if boll_width_pct is not None else None,
        "liquidity_risk": liq_label,
        "liquidity_note": liq_detail,
    }

    # 止损计划（支撑：优先近期低点，否则现价比例）
    support_levels = _default_support_levels(current_price)
    if technical_data and technical_data.get("success"):
        levels = technical_data.get("data", {}).get("key_levels", {})
        supports = levels.get("recent_lows_3", [])
        if supports:
            try:
                support_levels = [float(x) for x in supports[:3]]
            except (TypeError, ValueError):
                pass
    
    # 主要止损位：近期低点下方5%
    if support_levels:
        primary_stop = round(support_levels[0] * 0.95, 2)
    else:
        primary_stop = round(current_price * 0.85, 2)
    
    result["stop_loss_plan"] = {
        "hard_stop": {
            "price": primary_stop,
            "pct_from_current": f"-{round((current_price - primary_stop) / current_price * 100, 1)}%" if current_price and current_price > 0 else "N/A",
            "action": "无条件止损离场"
        },
        "trailing_stop": {
            "method": "移动止损",
            "activation_pct": 10,
            "description": f"从持仓最高点({current_price})回落10%触发"
        },
        "time_stop": {
            "days": 21,
            "action": "21个交易日后无论盈亏重新评估"
        }
    }
    
    # 仓位建议
    recommended_pct = kelly_result["recommended"] * 100
    min_pos_note = "0%（负期望，不设试仓下限）" if kelly_result["recommended"] <= 0 else "5%"
    result["portfolio_advice"] = {
        "recommended_position_pct": f"{round(recommended_pct, 1)}%",
        "max_position_pct": "15%",
        "min_position_pct": min_pos_note,
        "current_portfolio_concentration": "需评估",
        "suggested_total_position": "不超过50%总仓位",
        "hedge_suggestion": "配置20%指数ETF对冲"
    }
    
    alert_price = round(current_price * 0.95, 2)
    result["monitoring_metrics"] = {
        "daily": ["股价变动", "成交量", "是否跌破MA5"],
        "weekly": ["持仓逻辑", "技术趋势", "基本面更新"],
        "alerts": [
            f"放量跌破约{alert_price}（现价下约5%）",
            "北向资金连续流出",
            "行业政策重大利空",
        ],
    }
    
    # 应急预案
    result["emergency_protocol"] = {
        "market_crash": "保留50%现金，不逆势加仓",
        "single_stock_crash": "开盘即止损",
        "liquidity_crisis": "优先卖出非核心持仓"
    }
    
    result["risk_confidence"] = conf_score
    result["risk_confidence_note"] = conf_reason

    result["business_profile_available"] = bool(business_profile_md and business_profile_md.strip())
    if result["business_profile_available"]:
        mm = result.get("monitoring_metrics") or {}
        alerts = list(mm.get("alerts") or [])
        alerts.append("对照业务档案中的政策/单品/客户依赖等因子")
        mm["alerts"] = alerts
        result["monitoring_metrics"] = mm

    invalid = kelly_result.get("kelly_invalid_reason")
    if invalid:
        result["final_verdict"] = (
            f"不建议新建仓：{invalid}；若已持仓须严格执行止损。"
        )
    elif inputs_degraded and kelly_result["recommended"] <= 0:
        result["final_verdict"] = (
            f"多空情景不完整（{degraded_reason}），半凯利结果参考价值有限；"
            f"建议补全多空研究后再定仓。若已持仓须严格执行止损。"
        )
    elif not inputs_degraded and kelly_result["recommended"] <= 0:
        result["final_verdict"] = (
            "不建议新建仓：半凯利≤0（负期望或赔率不利）；若已持仓须严格执行止损。"
        )
    elif inputs_degraded:
        result["final_verdict"] = (
            f"多空情景不完整（{degraded_reason}），半凯利约{recommended_pct:.0f}%为参考；"
            f"上限{kelly_result['max_allowed']*100:.0f}%，须严格执行止损；建议补全情景后复核。"
        )
    else:
        result["final_verdict"] = (
            f"可以买入，仓位约{recommended_pct:.0f}%-{kelly_result['max_allowed']*100:.0f}%（上限），必须严格执行止损"
        )
    
    return result


def main(stock_code: str, stock_name: str = "", current_price: float = None):
    """测试主函数"""
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    print("=" * 60)
    print(f"[RISK MANAGER] 风险管理师启动: {stock_name}({stock_code})")
    print("=" * 60)
    
    if current_price is None:
        current_price = 17.04
    
    result = calculate_risk_metrics(stock_code, stock_name, current_price)
    
    pos = result["position_calculator"]
    print(f"\n[仓位计算]")
    print(f"  潜在涨幅: +{pos['upside_pct']}%")
    print(f"  潜在跌幅: -{pos['downside_pct']}%")
    print(f"  获胜概率: {pos['win_probability']*100:.0f}%")
    print(f"  半凯利仓位: {pos['recommended']*100:.1f}%")
    
    risk = result["risk_assessment"]
    print(f"\n[风险评估]")
    print(f"  风险等级: {risk['overall_risk_level']}")
    print(f"  风险评分: {risk['risk_score']}/100")
    
    stop = result["stop_loss_plan"]
    print(f"\n[止损计划]")
    print(f"  硬止损位: {stop['hard_stop']['price']} ({stop['hard_stop']['pct_from_current']})")
    print(f"  移动止损: 从高点回落{stop['trailing_stop']['activation_pct']}%")
    print(f"  时间止损: {stop['time_stop']['days']}个交易日")
    
    print(f"\n[最终建议]")
    print(f"  {result['final_verdict']}")
    
    print(f"\n{'=' * 60}")
    
    return result


if __name__ == "__main__":
    stock_code = sys.argv[1] if len(sys.argv) > 1 else "002602"
    stock_name = sys.argv[2] if len(sys.argv) > 2 else "世纪华通"
    price = float(sys.argv[3]) if len(sys.argv) > 3 else 17.04
    main(stock_code, stock_name, price)
