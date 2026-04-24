"""
公司研究员 - 数据获取
======================
获取：
1. Tushare stock_basic（基本信息：名称、行业、上市时间等）
2. Tushare fina_mainbz（主营业务构成，用于了解收入结构）
"""

import os
import tushare as ts
from typing import Dict, Any


def _normalize_ts_code(code: str) -> str:
    """将股票代码规范化为 tushare 格式（如 002602 → 002602.SZ）"""
    code = code.strip()
    if code.isdigit() and len(code) == 6:
        if code.startswith(("000", "001", "002", "003", "300", "301")):
            return f"{code}.SZ"
        elif code.startswith(("600", "601", "603", "605", "688")):
            return f"{code}.SH"
        elif code.startswith(("8", "4", "9")):
            return f"{code}.BJ"
    if "." in code:
        return code.upper()
    return code


def _get_pro():
    """获取 Tushare Pro API 实例。"""
    token = os.environ.get("TUSHARE_TOKEN", "")
    if token:
        ts.set_token(token)
    return ts.pro_api()


def fetch_basic_info(ts_code: str) -> Dict[str, Any]:
    """获取股票基本信息（名称、行业、上市时间等）。"""
    result: Dict[str, Any] = {}
    pro = _get_pro()
    try:
        df = pro.stock_basic(ts_code=ts_code, fields="ts_code,name,industry,market,list_date")
        if df is not None and len(df) > 0:
            row = df.iloc[0]
            result["ts_code"] = str(row.get("ts_code", ""))
            result["name"] = str(row.get("name", ""))
            result["industry"] = str(row.get("industry", "")) if row.get("industry") else ""
            result["market"] = str(row.get("market", ""))
            result["list_date"] = str(row.get("list_date", ""))
        else:
            result["error"] = "stock_basic returned empty"
    except Exception as e:
        result["error"] = str(e)
    return result


def fetch_main_business(ts_code: str) -> Dict[str, Any]:
    """获取主营业务构成（fina_mainbz）。"""
    result: Dict[str, Any] = {"has_data": False, "items": [], "ann_date": "", "reason": ""}
    pro = _get_pro()
    try:
        df = pro.fina_mainbz(ts_code=ts_code)
        if df is not None and len(df) > 0:
            result["has_data"] = True
            result["items"] = df.to_dict("records")
            if "ann_date" in df.columns:
                result["ann_date"] = str(df.iloc[0].get("ann_date", ""))
        else:
            result["reason"] = "fina_mainbz returned empty"
    except Exception as e:
        err_str = str(e)
        # Tushare 权限不足的典型错误关键字
        permission_keywords = ("权限", "permission", "无调用", "无权限", "未授权", "auth", "token", "积分", "credit")
        if any(kw in err_str.lower() for kw in permission_keywords):
            result["reason"] = (
                f"TUSHARE_PERMISSION_DENIED: fina_mainbz 接口需要付费数据权限。"
                f"错误信息：{err_str}。"
                f"解决：请前往 tushare.pro → 个人主页 → 积分充值，开通主营构成数据权限。"
            )
        else:
            result["reason"] = f"error: {err_str}"
    return result


def get_company_data(stock_code: str) -> Dict[str, Any]:
    """主入口：获取公司基本信息和主营构成。"""
    ts_code = _normalize_ts_code(stock_code)
    result: Dict[str, Any] = {
        "stock_code": stock_code,
        "ts_code": ts_code,
        "success": False,
    }

    basic = fetch_basic_info(ts_code)
    result["basic_info"] = basic
    result["stock_name"] = basic.get("name", stock_code)

    if basic.get("error"):
        result["error"] = basic["error"]
        return result

    main_business = fetch_main_business(ts_code)
    # fina_mainbz 的数据用 main_items 承接（与 business_profile_md 期望的字段一致）
    result["main_index"] = {
        "has_data": main_business.get("has_data", False),
        "items": main_business.get("items", []),
        "ann_date": main_business.get("ann_date", ""),
        "reason": main_business.get("reason", ""),
        "main_items": main_business.get("items", []),
    }
    result["success"] = True
    return result
