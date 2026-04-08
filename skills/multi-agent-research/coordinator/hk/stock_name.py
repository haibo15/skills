"""港股证券简称：解析、联网推断。"""

import logging
import os
import re
from typing import Optional, Tuple

from coordinator.hk.mcporter_client import run_mcporter_search

_logger = logging.getLogger(__name__)

HK_STOCK_NAME_ENV = "HK_STOCK_NAME"


def resolve_hk_stock_name(
    stock_code: str,
    parsed_name: str,
    *,
    name_override: Optional[str] = None,
) -> Tuple[str, bool]:
    """
    解析最终用于搜索/研报的港股简称。

    返回 (名称, 是否用户显式指定)。显式指定时不再被自动解析覆盖。

    优先级：--name 参数 > 「中文名(代码)」> 仅代码时环境变量 HK_STOCK_NAME > 解析结果。
    """
    o = (name_override or "").strip()
    if o:
        return o, True
    if parsed_name.strip() and parsed_name.strip() != str(stock_code).strip():
        return parsed_name.strip(), True
    env_n = os.environ.get(HK_STOCK_NAME_ENV, "").strip()
    if env_n:
        _logger.info(
            f"[HK] 使用环境变量 {HK_STOCK_NAME_ENV} 作为证券简称: {env_n}"
        )
        return env_n, True
    return (parsed_name.strip() or stock_code), False


def digits_hk_code(stock_code: str) -> str:
    """港股代码数字部分，与行情侧一致补前导 0。"""
    c = stock_code.replace(".HK", "").replace("HK", "").strip()
    if c.isdigit() and not c.startswith("0") and len(c) == 5:
        c = "0" + c
    return c


def hk_name_still_only_code(stock_code: str, stock_name: str) -> bool:
    """名称是否仍等于代码/纯数字，需要尝试联网猜简称。"""
    d = digits_hk_code(stock_code)
    n = str(stock_name).strip().replace(".HK", "").replace("HK", "")
    if not n:
        return True
    if n.isdigit():
        return n == d or n == d.lstrip("0") or d.endswith(n)
    return False


def _reasonable_hk_display_name(s: str) -> bool:
    s = s.strip()
    if len(s) < 2 or len(s) > 36:
        return False
    if re.fullmatch(r"[\d.\s]+", s):
        return False
    if "。" in s or "；" in s:
        return False
    return True


def _extract_hk_short_name_from_snippets(text: str, code_digits: str) -> Optional[str]:
    """从搜索摘要里抠证券简称，保守匹配。"""
    if not text:
        return None
    for pat in (
        r"证券简称[：:\s]*([^\s，。；\n]{2,36})",
        r"股票简称[：:\s]*([^\s，。；\n]{2,36})",
        r"简称[：:\s]*([^\s，。；\n]{2,36})",
    ):
        m = re.search(pat, text)
        if m:
            s = m.group(1).strip()
            if _reasonable_hk_display_name(s):
                return s
    esc = re.escape(code_digits)
    m = re.search(
        rf"([\u4e00-\u9fff][\u4e00-\u9fff\w\-·（）]{{1,34}})\({esc}\)",
        text,
    )
    if m:
        s = m.group(1).strip()
        if _reasonable_hk_display_name(s):
            return s
    return None


def search_hk_security_short_name(stock_code: str) -> Optional[str]:
    """
    仅代码时：用联网搜索猜证券简称。
    结果可能不准，供后续流程与人工核对；不对可改研报或使用 ``--name``。
    """
    code_digits = digits_hk_code(stock_code)
    for q in (
        f"{code_digits}.HK 港股 证券简称",
        f"{code_digits} 港股 股票名称",
    ):
        text = run_mcporter_search(q, timeout=18)
        name = _extract_hk_short_name_from_snippets(text, code_digits)
        if name:
            return name
    return None
