"""港股代码规范化（雪球 symbol：HK + 五位数字）。"""

import re


def normalize_hk_digits(stock_code: str) -> str:
    """提取并规范为 5 位港股代码数字串，如 09868。"""
    s = str(stock_code).strip().upper().replace(".HK", "").replace("HK", "")
    d = re.sub(r"\D", "", s)
    if not d:
        return ""
    if len(d) <= 5:
        return d.zfill(5)
    return d[-5:]


def xueqiu_hk_symbol(stock_code: str) -> str:
    """雪球个股 symbol，如 HK09868。"""
    d = normalize_hk_digits(stock_code)
    if not d or len(d) != 5:
        return ""
    return "HK" + d
