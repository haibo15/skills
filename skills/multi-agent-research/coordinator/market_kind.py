"""市场类型判断：供 Phase0/Phase1 在 A 股与港股之间分支。"""

import re
from typing import Optional


def is_hk_stock(stock_code: Optional[str]) -> bool:
    """
    港股：5 位数字码（如 09868、00700）或显式 ``*.HK``。
    不与 A 股 6 位、北交所 92 开头混淆。
    """
    if stock_code is None:
        return False
    s = str(stock_code).strip().upper()
    if s.endswith(".HK"):
        return True
    d = re.sub(r"\D", "", s)
    if len(d) == 5 and d.isdigit():
        return True
    return False
