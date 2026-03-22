"""
辅助指标：现金流/资产负债、预告&快报对齐、行业分位透传。
"""

from typing import Any, Dict, List, Optional


def sorted_rows(rows: List[dict], key: str = "end_date") -> List[dict]:
    return sorted(rows, key=lambda x: str(x.get(key, "")), reverse=True)


def row_for_end_date(rows: List[dict], end_date: str) -> Optional[dict]:
    if not end_date:
        return None
    for r in rows:
        if str(r.get("end_date", "")) == str(end_date):
            return r
    return None


def build_forecast_align(
    forecast_raw: List[Dict],
    forecast_fmt: Dict,
    income_list: List[Dict],
) -> Dict[str, Any]:
    if not forecast_fmt.get("has_forecast"):
        return {"comparable": False, "reason": "no_forecast"}
    end_date = forecast_fmt.get("end_date") or ""
    if not end_date:
        return {"comparable": False, "reason": "no_forecast_end_date"}
    latest_fc = forecast_raw[0] if forecast_raw else {}
    np_min = latest_fc.get("net_profit_min")
    np_max = latest_fc.get("net_profit_max")
    inc = row_for_end_date(sorted_rows(income_list), end_date) if income_list else None
    if not inc:
        return {
            "comparable": False,
            "forecast_end_date": end_date,
            "reason": "no_income_for_period",
        }
    parent = inc.get("n_income_attr_p")
    if parent is None:
        parent = inc.get("n_income")
    actual_wan = None
    if parent is not None:
        actual_wan = float(parent) / 10000.0
    if np_min is None and np_max is None:
        return {
            "comparable": False,
            "forecast_end_date": end_date,
            "actual_net_profit_wan": round(actual_wan, 2) if actual_wan is not None else None,
            "reason": "forecast_numeric_range_empty",
        }
    if actual_wan is None:
        return {"comparable": False, "reason": "no_actual_income"}
    status = "within_range"
    if np_min is not None and actual_wan < float(np_min):
        status = "below_forecast_low"
    elif np_max is not None and actual_wan > float(np_max):
        status = "above_forecast_high"
    return {
        "comparable": True,
        "forecast_end_date": end_date,
        "forecast_np_min_wan": np_min,
        "forecast_np_max_wan": np_max,
        "actual_net_profit_wan": round(actual_wan, 2),
        "status": status,
    }


def build_express_align(express_raw: List[Dict], income_list: List[Dict]) -> Dict[str, Any]:
    if not express_raw:
        return {"has_express": False}
    ex = express_raw[0]
    end_date = ex.get("end_date")
    inc = row_for_end_date(sorted_rows(income_list), str(end_date)) if income_list else None
    if not inc:
        return {
            "has_express": True,
            "express_end_date": end_date,
            "compared": False,
            "reason": "no_income_for_period",
        }
    exp_np = ex.get("n_income")
    formal_np = inc.get("n_income_attr_p") or inc.get("n_income")
    diff = None
    diff_pct = None
    if exp_np is not None and formal_np is not None:
        diff = float(formal_np) - float(exp_np)
        if float(exp_np) != 0:
            diff_pct = round(diff / abs(float(exp_np)) * 100, 2)
    return {
        "has_express": True,
        "compared": True,
        "end_date": end_date,
        "express_n_income_yuan": exp_np,
        "formal_n_income_yuan": formal_np,
        "revision_diff_yuan": diff,
        "revision_diff_pct": diff_pct,
    }


def enrich_auxiliary_metrics(data: dict, metrics: dict, income_list: List[dict]) -> None:
    """现金流/资产负债粗指标；预告、快报与利润表对齐（写入 metrics）。"""
    d = data.get("data", {})
    cf_rows = sorted_rows(d.get("cashflow") or [])
    bs_rows = sorted_rows(d.get("balancesheet") or [])
    inc_row = income_list[0] if income_list else None
    latest_end = str(inc_row.get("end_date", "")) if inc_row else ""

    cf_row = row_for_end_date(cf_rows, latest_end) if latest_end else None
    if cf_row is None and cf_rows:
        cf_row = cf_rows[0]
    bs_row = row_for_end_date(bs_rows, latest_end) if latest_end else None
    if bs_row is None and bs_rows:
        bs_row = bs_rows[0]

    metrics["net_cashflow_act"] = None
    metrics["free_cashflow"] = None
    metrics["ocf_to_netprofit"] = None
    if cf_row:
        metrics["net_cashflow_act"] = cf_row.get("n_cashflow_act")
        metrics["free_cashflow"] = cf_row.get("free_cashflow")
        if (
            inc_row
            and str(cf_row.get("end_date", "")) == str(inc_row.get("end_date", ""))
        ):
            ni = inc_row.get("n_income_attr_p") or inc_row.get("n_income")
            ocf = cf_row.get("n_cashflow_act")
            if ocf is not None and ni is not None and float(ni) != 0:
                metrics["ocf_to_netprofit"] = round(float(ocf) / float(ni), 4)

    metrics["total_assets"] = None
    metrics["total_liab"] = None
    metrics["debt_to_assets_pct"] = None
    metrics["interest_bearing_debt_approx_yuan"] = None
    metrics["cash_to_st_debt"] = None
    if bs_row:
        ta = bs_row.get("total_assets")
        tl = bs_row.get("total_liab")
        metrics["total_assets"] = ta
        metrics["total_liab"] = tl
        if ta is not None and float(ta) > 0 and tl is not None:
            metrics["debt_to_assets_pct"] = round(float(tl) / float(ta) * 100, 2)
        st_borr = bs_row.get("st_borr") or 0
        lt_borr = bs_row.get("lt_borr") or 0
        ncl_1y = bs_row.get("non_cur_liab_due_1y") or 0
        metrics["interest_bearing_debt_approx_yuan"] = (
            float(st_borr or 0) + float(lt_borr or 0) + float(ncl_1y or 0)
        )
        mc = bs_row.get("money_cap")
        if mc is not None and st_borr and float(st_borr) != 0:
            metrics["cash_to_st_debt"] = round(float(mc) / float(st_borr), 4)

    metrics["industry_percentile"] = d.get("industry_percentile")

    forecast_fmt = d.get("forecast") or {}
    forecast_raw = d.get("forecast_raw") or []
    metrics["forecast_vs_report"] = build_forecast_align(
        forecast_raw, forecast_fmt, income_list
    )

    express_raw = d.get("express_raw") or []
    metrics["express_vs_report"] = build_express_align(express_raw, income_list)
