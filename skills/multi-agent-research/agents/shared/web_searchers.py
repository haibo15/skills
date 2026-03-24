"""
web_searchers.py — 联网搜索（MiniMax MCP 主 + Tavily 备用）
=========================================================
供 sentiment_analyst 和 news_analyst 共用的搜索模块。
所有搜索函数均通过 subprocess 调用 mcporter，不依赖 Python HTTP 库。

搜索优先级：
  1. MiniMax MCP（主）→ mcporter call minimax.web_search
  2. Tavily API（备用）→ 直接 HTTP 调用
"""

import os
import re
import json
import subprocess
import urllib.request
import urllib.error
from datetime import datetime
from typing import List, Tuple

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
MINIMAX_MCP_FAILURES = 0  # 模块级全局计数器，避免跨 agent 状态污染


# ─────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────
def _exc_is_tavily_429(e: BaseException) -> bool:
    """判断是否是 Tavily 429 限流错误"""
    if isinstance(e, urllib.error.HTTPError) and e.code == 429:
        return True
    s = str(e).lower()
    return "429" in s or "rate limit" in s


def _normalize_dedupe_key(item: dict) -> str:
    """去重 key：优先 URL，其次标题+内容前200字"""
    u = (item.get('url') or item.get('link') or '').strip()
    if u:
        return 'url:' + u
    t = (item.get('title') or '') + '|' + (item.get('content', '') or '')[:200]
    t = re.sub(r'\s+', ' ', t).strip().lower()
    return 't:' + t


def _dedupe(items: List[dict], cap: int = 30) -> List[dict]:
    """去重 + 限流"""
    seen = set()
    out = []
    for item in items:
        k = _normalize_dedupe_key(item)
        if k in seen:
            continue
        seen.add(k)
        out.append(item)
        if len(out) >= cap:
            break
    return out


# ─────────────────────────────────────────
# MiniMax MCP 搜索（主数据源）
# ─────────────────────────────────────────
def search_minimax_mcp(
    stock_name: str,
    stock_code: str,
    extra_queries: List[str] = None,
    max_results_per_query: int = 12,
    merged_cap: int = 30,
) -> Tuple[List[dict], bool]:
    """
    使用 MiniMax MCP web_search 搜索个股舆情/新闻。
    通过 mcporter call minimax.web_search 调用。

    返回 (results, minimax_unavailable)：
    - results: [{title, text/content, link}, ...]
    - minimax_unavailable: True 表示 subprocess 调用失败

    注意：在 subagent 隔离环境中 subprocess 可能失败，此时返回空列表。
    """
    global MINIMAX_MCP_FAILURES
    if MINIMAX_MCP_FAILURES >= 3:
        return [], True

    clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.HK', '')
    queries = []
    if stock_name:
        queries.append(f"{stock_name} 股票 新闻 {datetime.now().year}")
        queries.append(f"{stock_name} A股 公告 业绩")
    queries.append(f"{clean_code} 股票 新闻")
    if extra_queries:
        queries.extend(extra_queries[:2])

    merged: List[dict] = []
    minimax_unavailable = False

    for query in queries[:3]:
        try:
            proc = subprocess.run(
                ['mcporter', 'call', 'minimax.web_search', '--query', query],
                capture_output=True, text=True, timeout=20,
                encoding='utf-8', errors='replace'
            )
            if proc.returncode != 0:
                MINIMAX_MCP_FAILURES += 1
                minimax_unavailable = True
                continue

            raw = proc.stdout.strip()
            if not raw:
                continue

            data = json.loads(raw)
            organic = data.get('organic', [])
            for item in organic:
                merged.append({
                    'title': item.get('title', ''),
                    'content': item.get('snippet', ''),
                    'url': item.get('link', ''),
                })
        except subprocess.TimeoutExpired:
            MINIMAX_MCP_FAILURES += 1
            minimax_unavailable = True
        except (json.JSONDecodeError, OSError):
            MINIMAX_MCP_FAILURES += 1
            minimax_unavailable = True

    out = _dedupe(merged, merged_cap)
    return out, minimax_unavailable


def reset_minimax_mcp_failures():
    """清除 MiniMax MCP 失败计数（搜索成功时调用）"""
    global MINIMAX_MCP_FAILURES
    MINIMAX_MCP_FAILURES = 0


def get_minimax_mcp_failures() -> int:
    return MINIMAX_MCP_FAILURES


# ─────────────────────────────────────────
# Tavily 搜索（备用数据源）
# ─────────────────────────────────────────
def search_tavily(
    stock_name: str,
    stock_code: str,
    extra_queries: List[str] = None,
    max_results_per_query: int = 12,
    merged_cap: int = 30,
) -> Tuple[List[dict], bool]:
    """
    使用 Tavily 搜索个股舆情/新闻。

    返回 (results, tavily_429_hit)：
    - results: [{title, url, content}, ...]
    - tavily_429_hit: 任一次请求发生 429 时为 True
    """
    if not TAVILY_API_KEY:
        return [], False

    clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.HK', '')
    queries = []
    if stock_name:
        y = datetime.now().year
        queries.append(f"{stock_name} 股票 新闻 {y}")
        queries.append(f"{stock_name} A股 公告 业绩")
        queries.append(f"{stock_name} 研报 消息")
    queries.append(f"{clean_code} 股票 新闻")
    queries.append(f"{stock_name or clean_code} 重大事项")
    if extra_queries:
        queries.extend(extra_queries)

    merged: List[dict] = []
    tavily_429 = False

    try:
        for query in queries:
            url = "https://api.tavily.com/search"
            payload = json.dumps({
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": max_results_per_query,
                "search_depth": "fast",
            }).encode('utf-8')
            req = urllib.request.Request(
                url, data=payload,
                headers={'Content-Type': 'application/json'}
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as response:
                    data = json.loads(response.read().decode('utf-8'))
                    merged.extend(data.get('results', []))
            except Exception as e:
                if _exc_is_tavily_429(e):
                    tavily_429 = True
    except Exception as e:
        if _exc_is_tavily_429(e):
            tavily_429 = True
        if not merged:
            return ([{"error": str(e)}], tavily_429)

    out = _dedupe(merged, merged_cap)
    return out, tavily_429
