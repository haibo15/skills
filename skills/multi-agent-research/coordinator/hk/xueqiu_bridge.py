"""调用现有雪球 Node 脚本（与 A 股同源），symbol 使用 ``HK09868`` 形式。"""

import json
import logging
import os
import subprocess
from typing import Any, Dict

from coordinator.hk.symbols import xueqiu_hk_symbol

_logger = logging.getLogger(__name__)

_REPO_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)


def _run_node(script_relpath: str, symbol: str, timeout: int) -> Dict[str, Any]:
    script_path = os.path.join(_REPO_ROOT, script_relpath)
    if not os.path.isfile(script_path):
        return {"_error": f"script missing: {script_path}"}
    env = {**os.environ}
    tok = os.environ.get("XQ_A_TOKEN", "").strip()
    if not tok:
        return {"_error": "XQ_A_TOKEN 未设置"}
    env["XQ_A_TOKEN"] = tok
    try:
        proc = subprocess.run(
            ["node", script_path, symbol],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            encoding="utf-8",
            errors="replace",
        )
        out = (proc.stdout or "").strip()
        if out.startswith("{"):
            return json.loads(out)
        err = (proc.stderr or "").strip()[:300]
        return {"_error": f"node rc={proc.returncode} {err}"}
    except subprocess.TimeoutExpired:
        return {"_error": "雪球脚本超时"}
    except Exception as e:
        return {"_error": str(e)[:240]}


def fetch_xueqiu_discussion_hk(stock_code: str) -> Dict[str, Any]:
    """个股讨论帖（sentiment_analyst/scripts/xueqiu_search.js）。"""
    sym = xueqiu_hk_symbol(stock_code)
    if not sym:
        return {"_error": "invalid hk code"}
    return _run_node(
        os.path.join("agents", "sentiment_analyst", "scripts", "xueqiu_search.js"),
        sym,
        timeout=90,
    )


def fetch_xueqiu_news_hk(stock_code: str) -> Dict[str, Any]:
    """个股资讯（news_analyst/scripts/xueqiu_news.js）。"""
    sym = xueqiu_hk_symbol(stock_code)
    if not sym:
        return {"_error": "invalid hk code"}
    return _run_node(
        os.path.join("agents", "news_analyst", "scripts", "xueqiu_news.js"),
        sym,
        timeout=90,
    )


def fetch_xueqiu_announcements_hk(stock_code: str) -> Dict[str, Any]:
    """个股公告（news_analyst/scripts/xueqiu_announcements.js）。"""
    sym = xueqiu_hk_symbol(stock_code)
    if not sym:
        return {"_error": "invalid hk code"}
    return _run_node(
        os.path.join("agents", "news_analyst", "scripts", "xueqiu_announcements.js"),
        sym,
        timeout=90,
    )
