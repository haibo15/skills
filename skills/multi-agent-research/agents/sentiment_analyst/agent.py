"""
情绪分析师 (Sentiment Analyst)
==============================
【架构说明】
数据获取层：
  - searchers.py    → MiniMax MCP（主）+ Tavily（备用）搜索
  - data_fetchers.py → 雪球讨论帖抓取
  - sentiment_scorer.py → 文本情感打分算法

主入口 get_sentiment_data 只做编排：
  1. MiniMax MCP 搜索舆情（主），失败降级 Tavily
  2. 雪球抓讨论帖 + 情感分析
  3. 加权综合 → 情绪温度
"""

import os
import sys
import io
import tushare as ts
from datetime import datetime
from typing import Dict, Any

# UTF-8 stdout
if os.environ.get('FORCE_UTF8_STDOUT'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ─── 路径 & 导入 ─────────────────────────────────────────────────────────────
_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_AGENT_DIR, '..', '..'))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from agents.shared.business_profile_loader import truncate_profile_md
from .sentiment_scorer import aggregate_sentiment
from .searchers import (
    search_minimax_mcp,
    search_tavily,
    reset_minimax_mcp_failures,
    TAVILY_API_KEY,
)
from .data_fetchers import fetch_xueqiu_search

TUSHARE_TOKEN = os.environ.get("TUSHARE_TOKEN", "")


# ─── 工具函数 ────────────────────────────────────────────────────────────────
def format_ts_code(code: str) -> str:
    """将简化股票代码转换为 Tushare 格式"""
    code = code.strip().upper()
    if any(code.endswith(x) for x in ['.SH', '.SZ', '.HK', '.US']):
        return code
    if code.startswith('6') or code.startswith('9'):
        return code + '.SH'
    return code + '.SZ'


# ─────────────────────────────────────────
# 主函数
# ─────────────────────────────────────────
def get_sentiment_data(
    stock_code: str,
    stock_name: str = "",
    days: int = 7,
    business_profile_md: str = "",
) -> Dict[str, Any]:
    """
    获取情绪数据。
    数据源：MiniMax MCP 搜索（主）+ 雪球讨论（辅助）
    """
    result: Dict[str, Any] = {
        "stock_code": stock_code,
        "stock_name": stock_name or stock_code,
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "success": False,
        "data": {}
    }

    # 如果没传名称，从 Tushare 查
    if not stock_name:
        try:
            ts.set_token(TUSHARE_TOKEN)
            pro = ts.pro_api()
            basic = pro.stock_basic(ts_code=format_ts_code(stock_code), fields='name')
            if basic is not None and len(basic) > 0:
                stock_name = basic.iloc[0]['name']
                result["stock_name"] = stock_name
        except Exception:
            pass

    # ── 1. MiniMax MCP 搜索（主），Tavily 备用 ────────────────────────
    print(f"[INFO] 情绪分析 → {stock_name}({stock_code})")
    print(f"[INFO] 数据源: MiniMax MCP 搜索...")
    mm_results, minimax_failed = search_minimax_mcp(stock_name, stock_code, max_results=15)

    if mm_results:
        summary = aggregate_sentiment(mm_results)
        result["data"]["social_sentiment"] = {
            "source": "minimax_mcp",
            "item_count": len(mm_results),
            **summary
        }
        print(f"[INFO]   MiniMax MCP: {summary['positive_count']}正/{summary['negative_count']}负/"
              f"{summary['neutral_count']}中 → 温度{summary['sentiment_temperature']}")
        reset_minimax_mcp_failures()  # 成功，清除失败计数
    elif TAVILY_API_KEY:
        print(f"[INFO]   MiniMax MCP 失败，降级到 Tavily...")
        tavily_results, tavily_429_hit = search_tavily(stock_name, stock_code, max_results=15)
        if tavily_429_hit:
            result["_tavily_429"] = True
        if tavily_results:
            summary = aggregate_sentiment(tavily_results)
            result["data"]["social_sentiment"] = {
                "source": "tavily",
                "item_count": len(tavily_results),
                **summary
            }
            print(f"[INFO]   Tavily: {summary['positive_count']}正/{summary['negative_count']}负/"
                  f"{summary['neutral_count']}中 → 温度{summary['sentiment_temperature']}")
        else:
            result["data"]["social_sentiment"] = {
                "source": "tavily",
                "item_count": 0,
                "sentiment_temperature": 50,
                "signal": "数据获取失败"
            }
            print(f"[WARN]   Tavily 无数据")
    else:
        result["data"]["social_sentiment"] = {
            "source": "none",
            "item_count": 0,
            "sentiment_temperature": 50,
            "signal": "MiniMax MCP 失败且无 Tavily API Key"
        }
        print(f"[WARN]   MiniMax MCP 失败且无 Tavily 备用")

    # ── 2. 雪球搜索（情感 + 讨论量）────────────────────────────────
    print(f"[INFO] 数据源: Xueqiu 搜索...")
    xq_data = fetch_xueqiu_search(stock_name, stock_code)

    if xq_data.get("posts") is not None:
        xq_posts = xq_data['posts']
        xq_summary = aggregate_sentiment(xq_posts)
        posts_7d = xq_data.get('posts_7d', 0)
        posts_1d = xq_data.get('posts_1d', 0)
        total_engagement = (xq_data['total_likes']
                          + xq_data['total_replies']
                          + xq_data['total_retweets'])

        # 讨论量修正（散户密度反向指标）
        if posts_1d >= 80:
            volume_signal = f"极度火热（{posts_1d}条/天，散户关注爆棚）"
            volume_correction = -5
        elif posts_1d >= 50:
            volume_signal = f"非常热络（{posts_1d}条/天，散户活跃）"
            volume_correction = -3
        elif posts_1d >= 20:
            volume_signal = f"正常（{posts_1d}条/天，关注度一般）"
            volume_correction = 0
        else:
            volume_signal = f"冷清（{posts_1d}条/天，机构主导）"
            volume_correction = +2

        xq_temp_adjusted = round(xq_summary['sentiment_temperature'] + volume_correction, 1)

        result["data"]["xueqiu_sentiment"] = {
            "source": "xueqiu",
            "posts_analyzed": len(xq_posts),
            "total_engagement": total_engagement,
            "sentiment_temperature": xq_temp_adjusted,
            "sentiment_temperature_raw": xq_summary['sentiment_temperature'],
            "volume_signal": volume_signal,
            "volume_correction": volume_correction,
            "posts_7d": posts_7d,
            "posts_1d": posts_1d,
            "total_discussions": xq_data['total_count'],
            "positive_count": xq_summary['positive_count'],
            "negative_count": xq_summary['negative_count'],
            "neutral_count": xq_summary['neutral_count'],
            "total_likes": xq_data['total_likes'],
            "total_replies": xq_data['total_replies'],
            "total_retweets": xq_data['total_retweets'],
            "signal": "略偏多" if xq_temp_adjusted >= 55 else ("偏空" if xq_temp_adjusted < 45 else "中性")
        }
        print(f"[INFO]   Xueqiu: {xq_summary['positive_count']}正/{xq_summary['negative_count']}负/"
              f"{xq_summary['neutral_count']}中 | {volume_signal} | "
              f"互动{total_engagement} | 温度{xq_temp_adjusted}")
    else:
        fetch_err = xq_data.get("_error", "未获取到雪球数据")
        result["data"]["xueqiu_sentiment"] = {
            "source": "xueqiu",
            "posts_analyzed": 0,
            "total_engagement": 0,
            "sentiment_temperature": None,
            "fetch_error": fetch_err,
            "signal": "未获取到数据（需 xq_a_token）"
        }
        print(f"[WARN]   Xueqiu 无数据: {fetch_err}")

    # ── 3. 综合情绪温度（加权）───────────────────────────────────────
    # MiniMax MCP/Tavily 舆情 70%，雪球 30%
    social_temp = result["data"]["social_sentiment"].get("sentiment_temperature", 50) or 50
    xq_temp = result["data"]["xueqiu_sentiment"].get("sentiment_temperature")

    if xq_temp is not None:
        final_temp = round(social_temp * 0.7 + xq_temp * 0.3, 1)
    else:
        final_temp = social_temp

    result["sentiment_temperature"] = round(final_temp, 1)

    if final_temp >= 70:
        result["sentiment_label"] = "极度贪婪"
    elif final_temp >= 60:
        result["sentiment_label"] = "偏热"
    elif final_temp >= 45:
        result["sentiment_label"] = "中性"
    elif final_temp >= 30:
        result["sentiment_label"] = "偏冷"
    else:
        result["sentiment_label"] = "极度恐慌"

    result["success"] = True

    if business_profile_md and business_profile_md.strip():
        result["business_profile_context"] = truncate_profile_md(business_profile_md)
        result["business_profile_available"] = True
    else:
        result["business_profile_context"] = ""
        result["business_profile_available"] = False

    print(f"[INFO] 综合情绪温度: {final_temp} ({result['sentiment_label']})")
    return result


# ─────────────────────────────────────────
# 兼容旧接口
# ─────────────────────────────────────────
def calculate_sentiment_metrics(data: dict) -> dict:
    """兼容旧调用"""
    temp = data.get("sentiment_temperature", 50)
    return {
        "sentiment_temperature": temp,
        "sentiment_label": data.get("sentiment_label", "N/A"),
        "fund_flow_direction": "N/A",
    }


def main(stock_code: str, stock_name: str = ""):
    """测试主函数"""
    print(f"{'='*60}")
    print(f"[SENTIMENT] 情绪分析师启动: {stock_code} {stock_name}")
    print(f"{'='*60}")
    data = get_sentiment_data(stock_code, stock_name)
    print(f"\n情绪温度: {data.get('sentiment_temperature')}/100 | {data.get('sentiment_label')}")
    print(f"{'='*60}")
    return data


if __name__ == "__main__":
    code = sys.argv[1] if len(sys.argv) > 1 else "600519"
    name = sys.argv[2] if len(sys.argv) > 2 else ""
    main(code, name)
