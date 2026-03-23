"""
基本面分析师 - 数据获取模块
=============================
负责从 Tushare Pro API 获取原始财务数据。

更新 (2026-03-20):
- 从 agent.py 拆分出来
- 职责：连接 Tushare、获取财务原始数据

更新 (2026-03-21):
- 增加 cashflow / balancesheet / express；预告与快报在 calculator 侧对齐
- industry_percentile：同日全市场 daily_basic × stock_basic.industry 粗分位
"""

import os
import tushare as ts
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from agents.shared.business_profile_loader import truncate_profile_md

# 确保 Tushare token 设置
TUSHARE_TOKEN = os.environ.get("TUSHARE_TOKEN", "")

# 导入工具函数
from .metrics import format_ts_code
from .calculator import format_express, format_forecast


def get_fundamental_data(stock_code: str, business_profile_md: str = "") -> Dict:
    """
    获取股票基本面数据（扩展版：支持8期季度历史）

    Args:
        stock_code: 股票代码，如 "600519" 或 "600519.SH"
        business_profile_md: Phase0 公司业务档案（供下游/LLM 与财务数据对照，不参与数值计算）

    Returns:
        Dict with success flag and raw data from Tushare；成功时 ``data`` 内含
        ``financial_indicators``、``valuation``、``income``、``basic_info``、
        ``forecast``、``forecast_raw``、``express``、``express_raw``、
        ``cashflow``、``balancesheet``、``industry_percentile``。
    """
    if not TUSHARE_TOKEN:
        return {"error": "TUSHARE_TOKEN 未设置", "success": False}

    ts.set_token(TUSHARE_TOKEN)
    pro = ts.pro_api()

    # 转换股票代码格式
    ts_code = format_ts_code(stock_code)

    fetch_ts = datetime.now()
    result = {
        "stock_code": ts_code,
        "fetch_time": fetch_ts.strftime("%Y-%m-%d %H:%M:%S"),
        "data": {}
    }

    try:
        now = fetch_ts
        start_4y = (now - timedelta(days=365 * 4)).strftime("%Y%m%d")
        start_30d = (now - timedelta(days=30)).strftime("%Y%m%d")

        # ---- 1. 财务指标（近8期季度）----
        try:
            fina_df = pro.fina_indicator(
                ts_code=ts_code,
                start_date=start_4y,  # 4年跨度
                limit=16  # 16期足够覆盖8个季度
            )
            if fina_df is not None and len(fina_df) > 0:
                if "end_date" in fina_df.columns:
                    fina_df = fina_df.sort_values("end_date", ascending=False)
                fina_recs = fina_df.to_dict("records")
            else:
                fina_recs = []
            result["data"]["financial_indicators"] = fina_recs
        except Exception as e:
            result["data"]["financial_indicators"] = []
            result["data"]["fina_error"] = str(e)

        # ---- 2. 估值数据（当前）----
        daily_df = pro.daily_basic(
            ts_code=ts_code,
            start_date=start_30d,
            limit=30
        )
        result["data"]["valuation"] = (
            daily_df.tail(1).to_dict("records")[0] if daily_df is not None and len(daily_df) > 0 else {}
        )
        if daily_df is not None and len(daily_df) > 0:
            result["data"]["valuation"]["close"] = daily_df.tail(1).iloc[0]["close"]

        # ---- 3. 利润表（近8期季度）----
        try:
            income_df = pro.income(
                ts_code=ts_code,
                start_date=start_4y,  # 4年跨度
                limit=16  # 16期足够覆盖8个季度+去重
            )
            result["data"]["income"] = (
                income_df.to_dict("records") if income_df is not None and len(income_df) > 0 else []
            )
        except Exception as e:
            result["data"]["income"] = []
            result["data"]["income_error"] = str(e)

        # ---- 3b. 现金流量表（与利润表同窗口）----
        try:
            cf_df = pro.cashflow(ts_code=ts_code, start_date=start_4y, limit=16)
            if cf_df is not None and len(cf_df) > 0 and "end_date" in cf_df.columns:
                cf_df = cf_df.sort_values("end_date", ascending=False)
            result["data"]["cashflow"] = (
                cf_df.to_dict("records") if cf_df is not None and len(cf_df) > 0 else []
            )
        except Exception as e:
            result["data"]["cashflow"] = []
            result["data"]["cashflow_error"] = str(e)

        # ---- 3c. 资产负债表 ----
        try:
            bs_df = pro.balancesheet(ts_code=ts_code, start_date=start_4y, limit=16)
            if bs_df is not None and len(bs_df) > 0 and "end_date" in bs_df.columns:
                bs_df = bs_df.sort_values("end_date", ascending=False)
            result["data"]["balancesheet"] = (
                bs_df.to_dict("records") if bs_df is not None and len(bs_df) > 0 else []
            )
        except Exception as e:
            result["data"]["balancesheet"] = []
            result["data"]["balancesheet_error"] = str(e)

        # ---- 3d. 业绩快报 ----
        try:
            ex_df = pro.express(ts_code=ts_code, start_date=start_4y, limit=16)
            if ex_df is not None and len(ex_df) > 0 and "ann_date" in ex_df.columns:
                ex_df = ex_df.sort_values("ann_date", ascending=False)
            express_list = (
                ex_df.to_dict("records") if ex_df is not None and len(ex_df) > 0 else []
            )
            result["data"]["express_raw"] = express_list
            result["data"]["express"] = format_express(express_list)
        except Exception as e:
            result["data"]["express_raw"] = []
            result["data"]["express"] = {"has_express": False}
            result["data"]["express_error"] = str(e)

        # ---- 4. 股票基本信息----
        stock_basic = pro.stock_basic(
            ts_code=ts_code,
            fields="ts_code,name,industry,list_date,market"
        )
        result["data"]["basic_info"] = (
            stock_basic.to_dict("records")[0] if stock_basic is not None and len(stock_basic) > 0 else {}
        )

        # ---- 4b. 同行业 PE/PB 粗分位（与 industry_risks 共用 stock_basic.industry）----
        try:
            from .industry_percentile import compute_industry_valuation_percentiles

            trade_date_for_cross = None
            if daily_df is not None and len(daily_df) > 0:
                trade_date_for_cross = daily_df.tail(1).iloc[0].get("trade_date")
            bi = result["data"].get("basic_info") or {}
            result["data"]["industry_percentile"] = compute_industry_valuation_percentiles(
                pro,
                ts_code,
                bi.get("industry", ""),
                trade_date_for_cross,
                valuation=result["data"].get("valuation"),
            )
        except Exception as e:
            result["data"]["industry_percentile"] = {"ok": False, "error": str(e)}

        # ---- 5. 业绩预告（近一年窗口）----
        try:
            forecast_list = get_forecast(ts_code, pro=pro, ref_now=now)
            result["data"]["forecast_raw"] = forecast_list
            result["data"]["forecast"] = format_forecast(forecast_list)
        except Exception as e:
            result["data"]["forecast_raw"] = []
            result["data"]["forecast"] = {"has_forecast": False}
            result["data"]["forecast_error"] = str(e)

        result["success"] = True
        if business_profile_md and business_profile_md.strip():
            result["data"]["business_profile_context"] = truncate_profile_md(business_profile_md)

    except Exception as e:
        result["error"] = str(e)
        result["success"] = False

    return result


def get_forecast(
    ts_code: str,
    pro=None,
    ref_now: Optional[datetime] = None,
) -> List[Dict]:
    """
    获取股票业绩预告数据（最近一年窗口内）

    Args:
        ts_code: 股票代码，如 '002602' 或 '002602.SZ'
        pro: 已初始化的 Tushare pro 接口；不传则本函数内单独 set_token + pro_api
        ref_now: 参考时间（用于起止日期）；不传则使用当前时间

    Returns:
        业绩预告列表（按公告日期倒序）
    """
    ref_now = ref_now or datetime.now()
    if pro is None:
        if not TUSHARE_TOKEN:
            return []
        ts.set_token(TUSHARE_TOKEN)
        pro = ts.pro_api()

    code = format_ts_code(ts_code)

    try:
        end_date = (ref_now + timedelta(days=30)).strftime("%Y%m%d")
        start_date = (ref_now - timedelta(days=365)).strftime("%Y%m%d")

        df = pro.forecast(
            ts_code=code,
            start_date=start_date,
            end_date=end_date,
            limit=10,
        )

        if df is None or len(df) == 0:
            return []

        if "ann_date" in df.columns:
            df = df.sort_values("ann_date", ascending=False)
        return df.to_dict("records")

    except Exception:
        return []
