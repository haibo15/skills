"""
现价兜底（Phase2 风控/组合用）：

- **技术面** ``current_price``：与 ``technical_analyst`` 一致，来自 Tushare 日 K 最后一根 bar 的 **close**，
  即 **最近一个交易日的官方收盘价**（不是盘中实时 tick）。
- 技术面未跑通时：再 **单独拉 Tushare 日线最后一根 close**（需 ``TUSHARE_TOKEN``，与上同语义）。
- 仍无：新浪 hq.sinajs.cn（A 股盘口快照，偏实时）→（可选）终端输入。
"""

from __future__ import annotations

import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple


def fetch_last_close_tushare(stock_code: str) -> Optional[float]:
    """
    与技术面同源：``pro.daily`` / ``hk_daily`` 按日期排序后最后一根 ``close``。
    用于技术面整段失败时仍能拿到「最近交易日收盘」。
    """
    token = os.environ.get("TUSHARE_TOKEN", "").strip()
    if not token:
        return None
    try:
        import tushare as ts

        from agents.fundamental_analyst.metrics import format_ts_code

        ts.set_token(token)
        pro = ts.pro_api()
        ts_code = format_ts_code(stock_code)
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=120)).strftime("%Y%m%d")
        if ts_code.endswith(".HK"):
            df = pro.hk_daily(ts_code=ts_code, start_date=start, end_date=end)
        else:
            df = pro.daily(ts_code=ts_code, start_date=start, end_date=end)
        if df is None or len(df) == 0:
            return None
        df = df.sort_values("trade_date")
        c = float(df["close"].iloc[-1])
        return c if c > 0 else None
    except Exception:
        return None


def _digits6(stock_code: str) -> str:
    d = re.sub(r"\D", "", str(stock_code or ""))
    return d[:6] if len(d) >= 6 else d


def a_share_sina_symbol(stock_code: str) -> Optional[str]:
    """600519 → sh600519；002602 → sz002602"""
    d = _digits6(stock_code)
    if len(d) != 6 or not d.isdigit():
        return None
    if d.startswith(("6", "9")):
        return f"sh{d}"
    return f"sz{d}"


def fetch_current_price_sina(stock_code: str, timeout: float = 8.0) -> Optional[float]:
    """
    新浪行情：逗号分隔第 4 项为现价（名称、今开、昨收、现价、…）。
    """
    sym = a_share_sina_symbol(stock_code)
    if not sym:
        return None
    url = f"http://hq.sinajs.cn/list={sym}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://finance.sina.com.cn/",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        text = raw.decode("gbk", errors="replace")
        m = re.search(r'="([^"]*)"', text)
        if not m:
            return None
        parts = m.group(1).split(",")
        if len(parts) < 4:
            return None
        p = float(parts[3].strip())
        return p if p > 0 else None
    except Exception:
        return None


def _env_truthy(name: str) -> bool:
    v = os.environ.get(name, "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _price_from_interactive(stock_code: str) -> Tuple[Optional[float], str]:
    if not _env_truthy("ASK_CURRENT_PRICE_INTERACTIVE"):
        return None, ""
    if not sys.stdin.isatty():
        return None, ""
    try:
        s = input(f"无法自动解析现价：请输入 {stock_code} 价格（元，回车跳过）: ").strip()
    except EOFError:
        return None, ""
    if not s:
        return None, ""
    try:
        p = float(s)
        if p > 0:
            return p, "终端手动输入"
    except ValueError:
        pass
    return None, ""


def resolve_current_price(
    tech: Optional[Dict[str, Any]],
    stock_code: str,
) -> Tuple[Optional[float], str]:
    """
    解析 Phase2 现价。

    1. 技术面 ``data.current_price``：Tushare 日线最后一根 **close**（最近交易日收盘）
    2. 技术面失败时：再调 ``fetch_last_close_tushare``（同上语义）
    3. 新浪 hq.sinajs.cn（A 股；快照偏实时）
    4. ``ASK_CURRENT_PRICE_INTERACTIVE=true`` 且 TTY → 终端询问

    返回 (price_or_None, source_label)
    """
    if tech and tech.get("success"):
        try:
            p = float(tech.get("data", {}).get("current_price", 0) or 0)
            if p > 0:
                return p, "Tushare日线最新收盘(技术面)"
        except (TypeError, ValueError):
            pass

    p = fetch_last_close_tushare(stock_code)
    if p is not None:
        return p, "Tushare日线最新收盘(兜底)"

    p = fetch_current_price_sina(stock_code)
    if p is not None:
        return p, "新浪行情(hq.sinajs.cn)"

    p, src = _price_from_interactive(stock_code)
    if p is not None:
        return p, src

    return None, ""
