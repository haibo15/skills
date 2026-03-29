"""
股票代码/名称解析与 stock_list_*.json 缓存。
"""

import json
import os
import re
from typing import Dict, Tuple

from coordinator.paths import REPORTS_BASE

_stock_list_cache = None


def _load_stock_list_cache():
    cache = {}
    if not os.path.exists(REPORTS_BASE):
        return cache
    try:
        for fn in os.listdir(REPORTS_BASE):
            if fn.startswith("stock_list_") and fn.endswith(".json"):
                path = os.path.join(REPORTS_BASE, fn)
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data:
                    code = item.get("code", "")
                    name = item.get("name", "")
                    ts_code = item.get("ts_code", "")
                    if code and name:
                        cache[code] = {"name": name, "ts_code": ts_code}
    except Exception:
        pass
    return cache


def _get_stock_info_from_list(code: str) -> dict:
    global _stock_list_cache
    if _stock_list_cache is None:
        _stock_list_cache = _load_stock_list_cache()
    info = _stock_list_cache.get(code, {})
    if info:
        return info
    for prefix in ("SH", "SZ"):
        if code.startswith(prefix):
            info = _stock_list_cache.get(code[len(prefix) :], {})
            if info:
                return info
    return {}


def _get_stock_name_from_list(code: str) -> str:
    info = _get_stock_info_from_list(code)
    return info.get("name", "")


STOCK_INFO = {}  # 保留空字典，兼容现有代码


def parse_stock_input(user_input: str) -> Tuple[str, str]:
    """解析用户输入，提取股票代码和名称"""
    user_input = user_input.strip()

    m = re.search(r"\(([^)]+)\)", user_input)
    if m:
        code = m.group(1).strip()
        name = user_input.replace(f"({m.group(1)})", "").strip()
        return code, name

    parts = user_input.split()
    if len(parts) >= 2:
        return parts[-1].strip(), " ".join(parts[:-1]).strip()

    code = user_input.strip()
    name = _get_stock_name_from_list(code)
    if name:
        return code, name
    return code, code


def _resolve_display_name(stock_code: str, stock_name: str, phase1: Dict) -> str:
    """索引与文件夹用中文名：优先 Tushare basic_info.name。"""
    bi = (
        phase1.get("fundamental", {}).get("data", {}).get("basic_info", {})
        if phase1
        else {}
    )
    if bi.get("name"):
        return str(bi["name"]).strip()
    mapped = _get_stock_name_from_list(stock_code)
    if mapped:
        return mapped
    if stock_name and str(stock_name).strip() != str(stock_code).strip():
        return str(stock_name).strip()
    return str(stock_name or stock_code).strip()
