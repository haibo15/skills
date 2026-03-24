"""
searchers.py — 舆情搜索（委托给 shared.web_searchers）
====================================================
保留 sentiment_analyst 专用的查询结构，其他委托给 shared 模块。
"""

from agents.shared.web_searchers import (
    search_minimax_mcp as _mm_search,
    search_tavily as _tv_search,
    reset_minimax_mcp_failures,
    get_minimax_mcp_failures,
    TAVILY_API_KEY,
)
from typing import List, Tuple


def search_minimax_mcp(
    stock_name: str,
    stock_code: str,
    max_results: int = 15,
) -> Tuple[List[dict], bool]:
    """
    使用 MiniMax MCP 搜索个股舆情。
    格式：[{title, text, link}, ...]
    """
    return _mm_search(
        stock_name=stock_name,
        stock_code=stock_code,
        extra_queries=[
            f"{stock_name} 股价 最新",
        ],
        max_results_per_query=max_results,
        merged_cap=max_results * 2,
    )


def search_tavily(
    stock_name: str,
    stock_code: str,
    max_results: int = 15,
) -> Tuple[List[dict], bool]:
    """使用 Tavily 搜索个股舆情"""
    return _tv_search(
        stock_name=stock_name,
        stock_code=stock_code,
        extra_queries=[
            f"{stock_name} 股价 涨跌",
            f"{stock_code} 雪球 讨论",
        ],
        max_results_per_query=max_results,
        merged_cap=max_results * 2,
    )
