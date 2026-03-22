"""
综合财务评分：成长性 35% + 盈利能力 30% + 估值 25% + 质量 10%。
质量维度：经营现金流/净利润、资产负债率、预告与快报相对正式报表的可信度；
估值子项在同业 PE/PB 粗分位可用时做相对行业偏贵/偏便宜修正。
"""

from typing import Any, Dict, Optional, Tuple


def _legacy_fs_from_basic_info(fund: Dict[str, Any]) -> float:
    """无完整 pipeline 时的回退：仅用 basic_info 的 pe / roe。"""
    m = fund.get("data", {}).get("basic_info", {})
    pe = m.get("pe")
    roe = m.get("roe")
    s = 50.0
    if pe is not None:
        try:
            pv = float(pe)
            s += max(-20, min(10, 20 - min(pv, 50)))
        except (TypeError, ValueError):
            pass
    if roe is not None:
        try:
            rv = float(roe)
            s += max(-10, min(15, rv - 10))
        except (TypeError, ValueError):
            pass
    return round(max(0, min(100, s)), 1)


def _score_quality(metrics: dict) -> int:
    """质量分 0–100：现金流成色、杠杆、预告/快报可信度。"""
    s = 50

    ocf = metrics.get("ocf_to_netprofit")
    if ocf is not None:
        try:
            v = float(ocf)
            if v >= 1.2:
                s += 18
            elif v >= 0.9:
                s += 10
            elif v >= 0.5:
                s += 4
            elif v >= 0:
                s -= 8
            else:
                s -= 18
        except (TypeError, ValueError):
            pass

    da = metrics.get("debt_to_assets_pct")
    if da is not None:
        try:
            d = float(da)
            if d < 35:
                s += 10
            elif d < 50:
                s += 4
            elif d < 65:
                s -= 4
            elif d < 75:
                s -= 12
            else:
                s -= 20
        except (TypeError, ValueError):
            pass

    fvr = metrics.get("forecast_vs_report") or {}
    if fvr.get("comparable"):
        st = fvr.get("status")
        if st == "below_forecast_low":
            s -= 22
        elif st == "within_range":
            s += 8
        elif st == "above_forecast_high":
            s += 4

    evr = metrics.get("express_vs_report") or {}
    if evr.get("compared"):
        pct = evr.get("revision_diff_pct")
        if pct is not None:
            try:
                p = float(pct)
                if p < -15:
                    s -= 18
                elif p < -8:
                    s -= 10
                elif p < 0:
                    s -= 4
                elif p > 5:
                    s += 6
            except (TypeError, ValueError):
                pass

    ct = metrics.get("cash_to_st_debt")
    if ct is not None:
        try:
            c = float(ct)
            if c >= 1.2:
                s += 6
            elif c < 0.4:
                s -= 8
        except (TypeError, ValueError):
            pass

    return max(0, min(100, s))


def _apply_industry_percentile_to_valuation(s_val: int, metrics: dict) -> int:
    """同业 PE/PB 粗分位：分位高≈相对同行偏贵 → 估值减分。"""
    ip = metrics.get("industry_percentile") or {}
    if not ip.get("ok"):
        return s_val
    pe_p = ip.get("pe_ttm_percentile")
    pb_p = ip.get("pb_percentile")
    if pe_p is not None:
        try:
            pp = float(pe_p)
            if pp >= 90:
                s_val -= 18
            elif pp >= 75:
                s_val -= 10
            elif pp >= 60:
                s_val -= 4
            elif pp <= 10:
                s_val += 10
            elif pp <= 25:
                s_val += 5
        except (TypeError, ValueError):
            pass
    if pb_p is not None:
        try:
            bp = float(pb_p)
            if bp >= 90:
                s_val -= 8
            elif bp >= 75:
                s_val -= 4
            elif bp <= 15:
                s_val += 4
        except (TypeError, ValueError):
            pass
    return max(0, min(100, s_val))


def calculate_financial_score(metrics: dict) -> dict:
    """
    计算综合财务评分。

    Returns:
        dict: total, growth_score, profitability_score, valuation_score, quality_score
    """
    s_growth = 50
    s_profit = 50
    s_val = 50

    # =========================================================================
    # 1. 成长性
    # =========================================================================
    yoy_rev = metrics.get("yoy_revenue")
    if yoy_rev is not None:
        if yoy_rev > 30:
            s_growth += 18
        elif yoy_rev > 20:
            s_growth += 13
        elif yoy_rev > 10:
            s_growth += 7
        elif yoy_rev > 0:
            s_growth += 3
        elif yoy_rev > -5:
            s_growth -= 5
        else:
            s_growth -= 18

    yoy_np = metrics.get("yoy_net_profit")
    if yoy_np is not None:
        if yoy_np > 40:
            s_growth += 22
        elif yoy_np > 20:
            s_growth += 14
        elif yoy_np > 10:
            s_growth += 7
        elif yoy_np > 0:
            s_growth += 3
        elif yoy_np > -10:
            s_growth -= 8
        else:
            s_growth -= 22

    yoy_eps = metrics.get("yoy_eps")
    if yoy_eps is not None:
        if yoy_eps > 30:
            s_growth += 8
        elif yoy_eps > 15:
            s_growth += 4
        elif yoy_eps > 0:
            s_growth += 1
        elif yoy_eps > -10:
            s_growth -= 4
        else:
            s_growth -= 10

    eps_qoq = metrics.get("eps_qoq")
    if eps_qoq is not None:
        if eps_qoq > 20:
            s_growth += 5
        elif eps_qoq > 10:
            s_growth += 3
        elif eps_qoq > 0:
            s_growth += 1
        elif eps_qoq > -10:
            s_growth -= 3
        else:
            s_growth -= 7

    rev_trend = metrics.get("revenue_trend", "")
    np_trend = metrics.get("net_profit_trend", "")
    if rev_trend == "accelerating":
        s_growth += 5
    elif rev_trend == "decelerating":
        s_growth -= 8
    elif rev_trend == "volatile":
        s_growth -= 3
    if np_trend == "accelerating":
        s_growth += 7
    elif np_trend == "decelerating":
        s_growth -= 12
    elif np_trend == "volatile":
        s_growth -= 4

    s_growth = max(0, min(100, s_growth))

    # =========================================================================
    # 2. 盈利能力
    # =========================================================================
    roe = metrics.get("roe")
    if roe is not None:
        if roe > 25:
            s_profit += 25
        elif roe > 20:
            s_profit += 18
        elif roe > 15:
            s_profit += 10
        elif roe > 10:
            s_profit += 3
        elif roe > 5:
            s_profit -= 8
        else:
            s_profit -= 18

    yoy_roe = metrics.get("yoy_roe")
    if yoy_roe is not None:
        if yoy_roe > 30:
            s_profit += 8
        elif yoy_roe > 15:
            s_profit += 5
        elif yoy_roe > 0:
            s_profit += 2
        elif yoy_roe > -10:
            s_profit -= 5
        else:
            s_profit -= 12

    roe_trend = metrics.get("roe_trend", "")
    if roe_trend == "accelerating" or roe_trend == "stable":
        s_profit += 5
    elif roe_trend == "decelerating":
        s_profit -= 12

    gm = metrics.get("gross_margin")
    if gm is not None:
        if gm > 50:
            s_profit += 8
        elif gm > 30:
            s_profit += 3
        elif gm > 15:
            s_profit -= 5
        else:
            s_profit -= 10

    s_profit = max(0, min(100, s_profit))

    # =========================================================================
    # 3. 估值（绝对 + 同业分位修正）
    # =========================================================================
    pe_main = None
    if metrics.get("pe_dynamic_est"):
        pe_main = metrics["pe_dynamic_est"]
    elif metrics.get("pe_ttm"):
        pe_main = metrics["pe_ttm"]
    elif metrics.get("pe"):
        pe_main = metrics["pe"]

    if pe_main is not None:
        if pe_main < 0:
            s_val -= 15
        elif pe_main < 15:
            s_val += 10
        elif pe_main < 25:
            s_val += 5
        elif pe_main < 35:
            s_val += 0
        elif pe_main < 50:
            s_val -= 10
        elif pe_main < 70:
            s_val -= 20
        else:
            s_val -= 25

    if metrics.get("pb") is not None:
        pb = metrics["pb"]
        if 1 <= pb <= 3:
            s_val += 5
        elif pb < 1:
            s_val += 8
        elif 3 < pb <= 5:
            s_val += 0
        elif 5 < pb <= 8:
            s_val -= 8
        else:
            s_val -= 15

    if metrics.get("ps_ttm") is not None:
        ps = metrics["ps_ttm"]
        if ps < 2:
            s_val += 5
        elif ps < 5:
            s_val += 2
        elif ps < 10:
            s_val -= 5
        else:
            s_val -= 10

    if metrics.get("dv_ttm") is not None:
        dv = metrics["dv_ttm"]
        if dv > 5:
            s_val += 8
        elif dv > 3:
            s_val += 5
        elif dv > 1:
            s_val += 0
        elif dv > 0:
            s_val -= 5

    s_val = _apply_industry_percentile_to_valuation(s_val, metrics)

    # =========================================================================
    # 4. 质量（现金流/负债/预告快报）
    # =========================================================================
    s_quality = _score_quality(metrics)

    total = round(
        s_growth * 0.35 + s_profit * 0.30 + s_val * 0.25 + s_quality * 0.10,
        1,
    )

    return {
        "total": max(0, min(100, total)),
        "growth_score": s_growth,
        "profitability_score": s_profit,
        "valuation_score": s_val,
        "quality_score": s_quality,
    }


def fundamental_score_result(
    fund: Optional[Dict[str, Any]],
) -> Tuple[float, str, Optional[Dict[str, Any]]]:
    """
    统一入口：一次 ``calculate_key_metrics`` + ``calculate_financial_score``。

    Returns:
        (fs, source, scores)：``scores`` 仅在 pipeline 成功时为
        ``calculate_financial_score`` 的 dict；否则为 ``None``。
        source：``pipeline`` | ``legacy`` | ``none``。
    """
    if not fund or not fund.get("success"):
        return 50.0, "none", None
    try:
        from .key_metrics import calculate_key_metrics

        metrics = calculate_key_metrics(fund)
        scores = calculate_financial_score(metrics)
        total = scores.get("total")
        if total is not None:
            fs = float(round(max(0, min(100, float(total))), 1))
            return fs, "pipeline", scores
    except Exception:
        pass
    leg = _legacy_fs_from_basic_info(fund)
    return leg, "legacy", None


def score_fundamental_from_fund(fund: Optional[Dict[str, Any]]) -> Tuple[float, str]:
    """
    仅需要综合分时使用；与 :func:`fundamental_score_result` 同源。

    Returns:
        (fs, source)：source 为 ``pipeline`` | ``legacy`` | ``none``。
    """
    fs, src, _ = fundamental_score_result(fund)
    return fs, src
