"""
从 Tushare 原始 payload 计算核心 key metrics（估值、成长、ROE、趋势等）。
"""

from .calculator_enrichment import enrich_auxiliary_metrics
from .metrics import (
    _annualize_eps,
    _analyze_qoq_momentum,
    _calc_qoq_series,
    _convert_cumulative_to_single,
    _detect_trend,
    _pct_change,
)


def calculate_key_metrics(data: dict) -> dict:
    """
    从原始数据计算关键指标（扩展版）
    包含：估值 + 成长性分析 + ROE趋势
    """
    metrics = {}

    # ---- 估值体系 ----
    valuation = data.get("data", {}).get("valuation", {})
    if valuation:
        metrics["pe_ttm"] = valuation.get("pe_ttm", None)
        metrics["pe"] = valuation.get("pe", None)
        metrics["pb"] = valuation.get("pb", None)
        metrics["ps_ttm"] = valuation.get("ps_ttm", None)
        metrics["dv_ttm"] = valuation.get("dv_ttm", None)
        metrics["current_pe"] = valuation.get("pe_ttm", valuation.get("pe", None))
        metrics["close"] = valuation.get("close", None)

    # ---- ROE（取最新一期；与 data_fetcher 一致按 end_date 降序）----
    fina_list = data.get("data", {}).get("financial_indicators", [])
    fina_list = sorted(
        fina_list,
        key=lambda x: str(x.get("end_date", "")),
        reverse=True,
    )
    if fina_list:
        lf = fina_list[0]
        metrics["roe"] = lf.get("roe", None)
        metrics["gross_margin"] = lf.get("gross_r", None)
        metrics["profit_dedt"] = lf.get("profit_dedt")
        metrics["roe_dt"] = lf.get("roe_dt")
        metrics["dtprofit_to_profit"] = lf.get("dtprofit_to_profit")
    else:
        metrics["roe"] = None
        metrics["gross_margin"] = None
        metrics["profit_dedt"] = None
        metrics["roe_dt"] = None
        metrics["dtprofit_to_profit"] = None

    # ---- 利润表（近8期，去重）----
    income_list = data.get("data", {}).get("income", [])
    income_list = sorted(income_list, key=lambda x: x.get("end_date", ""), reverse=True)
    seen_dates = set()
    income_list_deduped = []
    for item in income_list:
        d = item.get("end_date", "")
        if d not in seen_dates:
            seen_dates.add(d)
            income_list_deduped.append(item)
    income_list = income_list_deduped[:8]

    if not income_list:
        # Fallback: 无数据
        for k in ["yoy_revenue", "yoy_net_profit", "yoy_eps", "yoy_roe",
                  "qoq_revenue", "qoq_net_profit", "qoq_roe", "eps_qoq",
                  "revenue_trend", "net_profit_trend", "eps_trend",
                  "roe_trend", "revenue_growth_qoq", "net_profit_growth_qoq"]:
            metrics[k] = None
        metrics["revenue_series"] = []
        metrics["net_profit_series"] = []
        metrics["eps_series"] = []
        metrics["roe_series"] = []
        metrics["revenue_series_meta"] = []
        for k in ["revenue_qoq_momentum", "net_profit_qoq_momentum",
                  "eps_qoq_momentum", "roe_qoq_momentum",
                  "roe_qoq_series"]:
            metrics[k] = {}
        enrich_auxiliary_metrics(data, metrics, [])
        return metrics

    # ---- 动态PE（最新报告期累计 basic_eps × 系数 → 预估全年 EPS；见 metrics._annualize_eps）----
    latest_q = income_list[0]
    q_eps = latest_q.get("basic_eps", None)
    q_end_type = latest_q.get("end_type", None)
    if q_eps and q_end_type:
        eps_annual = _annualize_eps(q_eps, q_end_type)
        metrics["eps_annual_est"] = round(eps_annual, 4)
        close = metrics.get("close")
        if close and close > 0 and eps_annual > 0:
            metrics["pe_dynamic_est"] = round(close / eps_annual, 2)

    # ---- 将季度数据从累计值转为当季值 ----
    income_single = _convert_cumulative_to_single(income_list)
    income_single = sorted(income_single, key=lambda x: x.get("end_date", ""), reverse=True)

    if not income_single:
        # Fallback
        for k in ["yoy_revenue", "yoy_net_profit", "yoy_eps",
                  "qoq_revenue", "qoq_net_profit", "eps_qoq"]:
            metrics[k] = None
        metrics["revenue_series"] = []
        metrics["net_profit_series"] = []
        metrics["eps_series"] = []
        metrics["revenue_series_meta"] = []
        for k in ["revenue_qoq_momentum", "net_profit_qoq_momentum",
                  "eps_qoq_momentum", "roe_qoq_momentum"]:
            metrics[k] = {}
        enrich_auxiliary_metrics(data, metrics, income_list)
        return metrics

    # ---- 当季数据 ----
    latest_sq = income_single[0]
    latest_end_type = latest_sq.get("end_type", "")
    latest_year = latest_sq.get("year", 0)

    # 当季同比
    yoy_revenue = None
    yoy_net_profit = None
    yoy_eps = None
    for prev_sq in income_single[1:]:
        if prev_sq.get("end_type") == latest_end_type and prev_sq.get("year") == latest_year - 1:
            yoy_revenue = _pct_change(latest_sq.get("revenue", 0), prev_sq.get("revenue", 0))
            yoy_net_profit = _pct_change(latest_sq.get("n_income", 0), prev_sq.get("n_income", 0))
            yoy_eps = _pct_change(latest_sq.get("basic_eps", 0), prev_sq.get("basic_eps", 0))
            break

    # 当季环比
    qoq_revenue = None
    qoq_net_profit = None
    qoq_eps = None
    if len(income_single) >= 2:
        qoq_revenue = _pct_change(income_single[0].get("revenue", 0), income_single[1].get("revenue", 0))
        qoq_net_profit = _pct_change(income_single[0].get("n_income", 0), income_single[1].get("n_income", 0))
        qoq_eps = _pct_change(income_single[0].get("basic_eps", 0), income_single[1].get("basic_eps", 0))

    # 当季序列
    revenue_series = [x.get("revenue") for x in income_single]
    net_profit_series = [x.get("n_income") for x in income_single]
    eps_series = [x.get("basic_eps") for x in income_single]

    # 当季环比增速序列
    qoq_revenue_series = _calc_qoq_series(revenue_series)
    qoq_net_profit_series = _calc_qoq_series(net_profit_series)
    eps_qoq_series = _calc_qoq_series(eps_series)

    metrics["yoy_revenue"] = yoy_revenue
    metrics["yoy_net_profit"] = yoy_net_profit
    metrics["yoy_eps"] = yoy_eps
    metrics["qoq_revenue"] = qoq_revenue
    metrics["qoq_net_profit"] = qoq_net_profit
    metrics["eps_qoq"] = eps_qoq_series[0] if eps_qoq_series else None
    metrics["revenue_series"] = revenue_series[:8]
    metrics["net_profit_series"] = net_profit_series[:8]
    metrics["eps_series"] = eps_series[:8]
    metrics["revenue_qoq_momentum"] = _analyze_qoq_momentum(qoq_revenue_series)
    metrics["net_profit_qoq_momentum"] = _analyze_qoq_momentum(qoq_net_profit_series)
    metrics["eps_qoq_momentum"] = _analyze_qoq_momentum(eps_qoq_series)

    def _qseq5(seq):
        out = []
        for x in (seq or [])[:5]:
            if x is None:
                continue
            try:
                out.append(round(float(x), 2))
            except (TypeError, ValueError):
                pass
        return out

    metrics["qoq_revenue_series"] = _qseq5(qoq_revenue_series)
    metrics["qoq_net_profit_series"] = _qseq5(qoq_net_profit_series)
    metrics["eps_qoq_series_vals"] = _qseq5(eps_qoq_series)
    metrics["revenue_series_meta"] = [
        {"end_date": x.get("end_date"), "end_type": x.get("end_type"), "revenue": x.get("revenue")}
        for x in income_single[:8]
    ]

    # ---- ROE 数据 ----
    roe_series = []
    for item in fina_list:
        r = item.get("roe")
        if r is not None:
            roe_series.append({"end_date": item.get("end_date"), "roe": r})

    if len(roe_series) >= 2:
        latest_roe = roe_series[0].get("roe")
        prev_roe = roe_series[1].get("roe")
        metrics["qoq_roe"] = _pct_change(latest_roe, prev_roe)

    # ROE YoY
    metrics["yoy_roe"] = None
    if len(roe_series) >= 2:
        latest_roe_date = roe_series[0].get("end_date", "")
        if latest_roe_date and len(latest_roe_date) >= 6:
            latest_yyyymm = latest_roe_date[:6]
            for item in roe_series[1:]:
                prev_date = item.get("end_date", "")
                if prev_date and len(prev_date) >= 6 and len(latest_yyyymm) >= 6:
                    try:
                        prev_yyyymm = str(int(latest_yyyymm) - 100)
                        if prev_date[:6] == prev_yyyymm:
                            metrics["yoy_roe"] = _pct_change(roe_series[0].get("roe"), item.get("roe"))
                            break
                    except (ValueError, TypeError):
                        continue

    # ROE QoQ序列
    roe_vals = [x.get("roe") for x in roe_series]
    roe_qoq_series = _calc_qoq_series(roe_vals)
    metrics["roe_qoq_series"] = roe_qoq_series
    metrics["roe_qoq_momentum"] = _analyze_qoq_momentum(roe_qoq_series)

    # ---- 趋势判断 ----
    metrics["revenue_trend"] = _detect_trend(revenue_series[:8]) if len(revenue_series) >= 3 else "insufficient_data"
    metrics["net_profit_trend"] = _detect_trend(net_profit_series[:8]) if len(net_profit_series) >= 3 else "insufficient_data"
    metrics["eps_trend"] = _detect_trend(eps_series[:8]) if len(eps_series) >= 3 else "insufficient_data"
    roe_trend_val = _detect_trend(roe_vals[:8]) if len(roe_vals) >= 3 else "insufficient_data"
    metrics["roe_trend"] = roe_trend_val
    metrics["roe_series"] = roe_vals[:8]

    # 与 qoq_revenue / qoq_net_profit 同值，命名标明为当季环比（非 YoY）
    if len(income_single) >= 2:
        metrics["revenue_growth_qoq"] = qoq_revenue
        metrics["net_profit_growth_qoq"] = qoq_net_profit
    else:
        metrics["revenue_growth_qoq"] = None
        metrics["net_profit_growth_qoq"] = None

    enrich_auxiliary_metrics(data, metrics, income_list)

    return metrics
