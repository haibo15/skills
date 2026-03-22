"""
股票存档路径与目录创建（reports/<代码>_<名称>/ 下 financials、metrics、reports、news）。
"""

import os

from report_generator.helpers import canonical_reports_folder_code, plain_code_for_stock_info_lookup

_REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(_REPO_DIR, "reports")

# 股票信息映射（用于 stock_name 为空时的 fallback）
_STOCK_INFO = {
    "600519": "贵州茅台",
    "000858": "五粮液",
    "002602": "世纪华通",
    "600096": "云天化",
    "300596": "利安隆",
    "301108": "洁雅股份",
    "0700.HK": "腾讯控股",
    "9988.HK": "阿里巴巴",
    "3690.HK": "美团",
    "9868.HK": "小鹏汽车",
    "9868": "小鹏汽车",
    "TSLA": "特斯拉",
}


def get_stock_folder(stock_code: str, stock_name: str = "") -> str:
    """获取股票存档根目录，不存在则创建（代码段与雪球一致：SZ002602、SH600519）。"""
    key = canonical_reports_folder_code(stock_code)
    plain = plain_code_for_stock_info_lookup(stock_code)
    name = (stock_name or "").strip()
    # 名称被误填成纯代码（与 6 位 A 股代码相同）时按「无名」处理，避免 SH600096_600096
    if name and name == plain:
        name = ""
    if name:
        folder = f"{key}_{name}"
    else:
        resolved_name = _STOCK_INFO.get(plain) or _STOCK_INFO.get(stock_code)
        if resolved_name is None:
            resolved_name = stock_code
        # 无名且无映射时，stock_code 回退成 6 位数字会生成 SZ300596_300596，禁止第二段与 plain 相同
        if str(resolved_name).strip() == str(plain).strip():
            folder = key
        else:
            folder = f"{key}_{resolved_name}"
    path = os.path.join(REPORTS_DIR, folder)
    os.makedirs(path, exist_ok=True)
    os.makedirs(os.path.join(path, "financials"), exist_ok=True)
    os.makedirs(os.path.join(path, "metrics"), exist_ok=True)
    os.makedirs(os.path.join(path, "reports"), exist_ok=True)
    os.makedirs(os.path.join(path, "news"), exist_ok=True)
    return path
