"""
新闻分析师 (News Analyst) — 主入口
===================================
职责：orchestrate 数据获取 → 格式化 → 返回结构化数据

【架构说明】
Python 只做两件事：
1. 抓取原始数据（Tavily / 雪球公告 / 雪球资讯）
2. 把数据格式化成易读文本，供 coordinator LLM 直接分析

分析和打分全部在 coordinator 的 LLM 里做，不在 Python 里调 API。

使用方法：
    sessions_spawn(
        runtime="subagent",
        task="使用新闻分析师角色分析 腾讯控股(0700.HK)，股票代码 0700.HK",
        env={"TAVILY_API_KEY": "...", "XQ_A_TOKEN": "..."}
    )

数据来源：Tavily API + 雪球公告 + 雪球资讯
"""

import os
import sys
from typing import Optional, List

# UTF-8 stdout（仅在需要时启用）
if os.environ.get('FORCE_UTF8_STDOUT'):
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_AGENT_DIR, '..', '..'))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from report_generator.time_utils import now_shanghai

from .data_fetcher import (
    search_news_minimax_mcp,
    search_news_tavily,
    fetch_xueqiu_announcements,
    fetch_xueqiu_news,
    _persist_news_snapshot,
)
from .formatters import format_news_for_llm


# ---------------------------------------------------------------------------
# 入口函数
# ---------------------------------------------------------------------------

def get_news_data(
    stock_code: str,
    stock_name: str = "",
    announcement_days: int = 90,
    tavily_days: int = 30,
    xueqiu_days: int = 30,
    persist_snapshot: bool = True,
    business_profile_md: str = "",
) -> dict:
    """
    获取新闻数据并格式化为 LLM 可直接分析的文本。

    Args:
        stock_code: 股票代码
        stock_name: 股票名称（可选）
        announcement_days: 雪球公告时间窗口（默认90天）
        tavily_days: Tavily 时间窗口（默认30天，记录用）
        xueqiu_days: 雪球资讯时间窗口（默认30天）
        persist_snapshot: 是否写入快照
        business_profile_md: Phase0 公司业务档案（用于催化关联性与 LLM 评分 prompt）

    Returns:
        {
            "stock_code": ...,
            "stock_name": ...,
            "fetch_time": ...,
            "windows": {...},
            "data": {
                "announcements": [...],
                "news": [...],
                "xueqiu_news": {...},
                "announcement_count": N,
                "news_count": N,
                "xueqiu_news_count": N,
            },
            "formatted_for_llm": {
                "summary_text": "...",
                "announcements_text": "...",
                "news_text": "...",
                "xueqiu_news_text": "...",
                "scoring_prompt": "...",
                "counts": {...},
            },
            "news_snapshot_path": "..."（如有）,
        }
    """
    print(f"[NEWS] 新闻分析师启动，分析股票: {stock_code} ({stock_name})")

    result = {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "fetch_time": now_shanghai().strftime("%Y-%m-%d %H:%M:%S"),
        "windows": {
            "announcement_days": announcement_days,
            "tavily_days": tavily_days,
            "xueqiu_days": xueqiu_days,
        },
        "data": {},
    }

    # 1. 雪球公告
    xq_ann = fetch_xueqiu_announcements(stock_code, days=announcement_days, max_items=30)
    announcements = xq_ann.get('items', [])
    result["data"]["announcements"] = announcements
    result["data"]["announcement_count"] = len(announcements)

    # 2. MiniMax MCP 搜索（主），Tavily 备用
    print("[INFO] MiniMax MCP 搜索...")
    news, minimax_failed = search_news_minimax_mcp(stock_name or stock_code, stock_code)

    if not news and not minimax_failed:
        # MiniMax MCP 返回空（失败），降级到 Tavily
        print("[INFO] MiniMax MCP 无数据，降级到 Tavily...")
        news, tavily_429_hit = search_news_tavily(stock_name or stock_code, stock_code)
        if tavily_429_hit:
            result["_tavily_429"] = True
        result["data"]["news_source"] = "tavily_fallback"
    elif news:
        result["data"]["news_source"] = "minimax_mcp"
        # MiniMax MCP 成功，清除失败计数
        import data_fetcher
        data_fetcher.MINIMAX_MCP_FAILURES = 0
    else:
        # MiniMax MCP 失败且无 Tavily Key
        result["data"]["news_source"] = "none"

    result["data"]["news"] = news
    news_valid = [n for n in news if isinstance(n, dict) and 'error' not in n]
    result["data"]["news_count"] = len(news_valid)

    # 3. 雪球资讯
    xq_news = fetch_xueqiu_news(stock_code, days=xueqiu_days, max_items=30)
    xq_items = xq_news.get('items', [])
    result["data"]["xueqiu_news"] = xq_news
    result["data"]["xueqiu_news_count"] = len(xq_items)

    # 4. 格式化 → 供 LLM 直接分析（★ 核心变化：不再在 Python 里调 API 打分）
    formatted = format_news_for_llm(
        announcements=announcements,
        news=news,
        xueqiu_news=xq_items,
        stock_name=stock_name or stock_code,
        business_profile_md=business_profile_md or "",
    )
    result["formatted_for_llm"] = formatted
    result["business_profile_available"] = bool(business_profile_md and business_profile_md.strip())
    # 重组检测结果提升到顶层，方便 report_builder 读取
    result["restructuring"] = formatted.get("restructuring", {})

    # 5. 快照
    if persist_snapshot:
        _persist_news_snapshot(result)

    result["success"] = True
    return result


# ---------------------------------------------------------------------------
# 便捷入口
# ---------------------------------------------------------------------------

def main(stock_code: str, stock_name: str = ""):
    """
    直接运行：python agent.py <stock_code> [stock_name]
    """
    print(f"{'=' * 60}")
    print(f"[NEWS] 新闻分析师，分析股票: {stock_code} ({stock_name})")
    print(f"{'=' * 60}")

    data = get_news_data(
        stock_code,
        stock_name,
        announcement_days=90,
        tavily_days=30,
        xueqiu_days=30,
    )

    if not data.get("success", False):
        print(f"[ERROR] 获取失败: {data.get('error', '未知错误')}")
        return

    # 打印概览
    counts = data.get('formatted_for_llm', {}).get('counts', {})
    print(f"\n📊 数据概览")
    print(f"  公司公告：{counts.get('announcements', 0)} 条（权重最高）")
    print(f"  网络新闻：{counts.get('news', 0)} 条")
    print(f"  雪球资讯：{counts.get('xueqiu_news', 0)} 条")

    # 打印公告（如果有）
    anns = data.get('data', {}).get('announcements', [])
    if anns:
        print(f"\n📢 最新公告（前5条）")
        for ann in anns[:5]:
            print(f"  [{ann.get('ann_date', 'N/A')}] {ann.get('title', 'N/A')}")

    # 打印 Tavily 新闻（如果有）
    news_valid = [n for n in data.get('data', {}).get('news', []) if isinstance(n, dict) and 'error' not in n]
    if news_valid:
        print(f"\n🌐 最新新闻（前5条）")
        for item in news_valid[:5]:
            print(f"  {item.get('title', 'N/A')}")

    # 快照路径
    snap = data.get('news_snapshot_path')
    if snap:
        print(f"\n📁 快照已保存: {snap}")
    err = data.get('news_snapshot_error')
    if err:
        print(f"\n⚠️ 快照未写入: {err}")

    print(f"\n{'=' * 60}")
    return data


# ---------------------------------------------------------------------------
# __main__
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python agent.py <stock_code> [stock_name]")
        print("示例: python agent.py 600519 贵州茅台")
        sys.exit(1)

    stock_code = sys.argv[1]
    stock_name = sys.argv[2] if len(sys.argv) > 2 else ""

    main(stock_code, stock_name)
