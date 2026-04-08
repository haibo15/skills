"""港股数据：基本面用 MiniMax 联网；舆情/公告/资讯与 A 股一致走雪球脚本，并辅以联网搜索。"""

import logging
import os
import re
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from agents.sentiment_analyst.sentiment_scorer import aggregate_sentiment

from coordinator.hk.mcporter_client import run_mcporter_search
from coordinator.hk.xueqiu_bridge import (
    fetch_xueqiu_announcements_hk,
    fetch_xueqiu_discussion_hk,
    fetch_xueqiu_news_hk,
)

_logger = logging.getLogger(__name__)


def _parse_cn_amount_亿万元(m: Optional[re.Match]) -> Optional[float]:
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2)
    if unit == "亿":
        return val * 1e8
    if unit == "万":
        return val * 1e4
    return val


def _parse_pb_from_text(text: str) -> Optional[float]:
    for pat in (
        r"PB[为:]?\s*(\d+\.?\d*)",
        r"市净率\s*[：为]?\s*(\d+\.?\d*)",
        r"市净率\s*(\d+\.?\d*)\s*倍",
    ):
        mm = re.search(pat, text)
        if mm:
            return float(mm.group(1))
    return None


def search_hk_fundamental(stock_name: str, stock_code: str) -> Dict[str, Any]:
    """联网搜索港股基本面 mock（财务数据以搜索摘要为准）。"""
    _logger.info(f"[HK Fund] MiniMax 联网基本面: {stock_name}")
    query = f"{stock_name} {stock_code} 2025年 三季报 OR 中报 OR 一季报 OR 最新季报 营收 净利润 毛利率 每股收益"
    text = run_mcporter_search(query)

    if not any(k in text for k in ["营收", "净利润", "亿", "万元"]):
        query2 = f"{stock_name} {stock_code} 2024年 年度报告 营收 净利润 毛利率"
        text2 = run_mcporter_search(query2)
        if text2:
            text = (text + "\n" + text2) if text else text2

    revenue_match = re.search(r"营收[额]?[约]?(\d+\.?\d*)\s*([亿万])", text)
    profit_match = re.search(r"净利润[约]?(\d+\.?\d*)\s*([亿万])", text)
    margin_match = re.search(r"毛利率[约]?(\d+\.?\d*)%", text)
    roe_match = re.search(r"ROE[约]?(\d+\.?\d*)%", text)
    pe_match = re.search(r"PE[比]?[为]?(\d+\.?\d*)", text)

    revenue = _parse_cn_amount_亿万元(revenue_match)
    net_profit = _parse_cn_amount_亿万元(profit_match)
    gross_margin = float(margin_match.group(1)) if margin_match else None
    roe = float(roe_match.group(1)) if roe_match else None
    pe_ttm = float(pe_match.group(1)) if pe_match else None
    pb = _parse_pb_from_text(text)

    return {
        "success": True,
        "data": {
            "basic_info": {
                "name": stock_name,
                "code": stock_code,
                "market": "港股",
                "source": "联网搜索（数据可能不完整，仅供参考）",
            },
            "income_summary": {
                "revenue": revenue,
                "net_profit": net_profit,
                "gross_margin": gross_margin,
            },
            "key_metrics": {
                "roe": roe,
                "pe_ttm": pe_ttm,
                "pb": pb,
            },
            "_search_snippet": text[:500],
        },
    }


def _xq_items_to_news_records(items: List[Dict[str, Any]], source: str) -> List[Dict[str, Any]]:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        title = (it.get("title") or it.get("text") or "")[:200]
        content = (it.get("text") or "")[:1200]
        out.append(
            {
                "title": title or "(无标题)",
                "content": content,
                "date": (it.get("time") or "")[:10]
                if isinstance(it.get("time"), str)
                else datetime.now().strftime("%Y-%m-%d"),
                "source": source,
                "url": it.get("url", ""),
            }
        )
    return out


def search_hk_news(stock_name: str, stock_code: str) -> Dict[str, Any]:
    """
    与 A 股新闻链路一致：雪球 **资讯** + **公告**（Node 脚本），再叠加 MiniMax 联网摘要。
    """
    _logger.info(f"[HK News] 雪球资讯/公告 + 联网: {stock_name}")
    news_rows: List[Dict[str, Any]] = []

    raw_n = fetch_xueqiu_news_hk(stock_code)
    if not raw_n.get("_error"):
        news_rows.extend(
            _xq_items_to_news_records(raw_n.get("items") or [], "xueqiu_news")
        )
    else:
        _logger.warning(f"[HK News] 雪球资讯: {raw_n.get('_error')}")

    raw_a = fetch_xueqiu_announcements_hk(stock_code)
    if not raw_a.get("_error"):
        news_rows.extend(
            _xq_items_to_news_records(raw_a.get("items") or [], "xueqiu_announcement")
        )
    else:
        _logger.warning(f"[HK News] 雪球公告: {raw_a.get('_error')}")

    web_text = run_mcporter_search(
        f"{stock_name} {stock_code} 最新消息 公告 研报 2024 2025"
    )
    if web_text.strip():
        news_rows.append(
            {
                "title": "联网搜索摘要",
                "content": web_text[:2500],
                "date": datetime.now().strftime("%Y-%m-%d"),
                "source": "minimax_web_search",
                "url": "",
            }
        )

    if not news_rows:
        news_rows.append(
            {
                "title": "无新闻数据",
                "content": "请检查 XQ_A_TOKEN、mcporter 是否可用。",
                "date": datetime.now().strftime("%Y-%m-%d"),
                "source": "none",
                "url": "",
            }
        )

    return {
        "success": True,
        "news": news_rows[:40],
        "_raw_snippet": web_text[:1500] if web_text else "",
        "xueqiu_news_error": raw_n.get("_error"),
        "xueqiu_ann_error": raw_a.get("_error"),
    }


def search_hk_sentiment(stock_name: str, stock_code: str) -> Dict[str, Any]:
    """
    与 A 股 ``get_sentiment_data`` 结构对齐（含 ``data.social_sentiment`` / ``data.xueqiu_sentiment``），
    便于研报模板展示「联网 + 雪球」而非误显示为 Tavily。

    数据源：MiniMax（mcporter）联网摘要 + 雪球 Node 讨论脚本（HK 符号）。
    """
    _logger.info(f"[HK Sentiment] 雪球讨论 + 联网: {stock_name}")
    result: Dict[str, Any] = {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "success": True,
        "data": {},
    }

    web_text = run_mcporter_search(f"{stock_name} 市场情绪 投资者 讨论 分析")
    snippet_extra = (web_text or "")[:800]

    if web_text.strip():
        mm_items = [{"text": web_text[:12000]}]
        mm_summary = aggregate_sentiment(mm_items)
        result["data"]["social_sentiment"] = {
            "source": "minimax_web_search",
            "item_count": 1,
            **mm_summary,
        }
    else:
        result["data"]["social_sentiment"] = {
            "source": "minimax_web_search",
            "item_count": 0,
            "sentiment_temperature": 50,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "signal": "mcporter 无返回或 minimax.web_search 解析为空",
        }
        _logger.warning("[HK Sentiment] mcporter 联网摘要为空（检查 MCPORTER_CMD、minimax 返回格式）")

    xq = fetch_xueqiu_discussion_hk(stock_code)

    if xq.get("_error"):
        fe = str(xq.get("_error", ""))
        _logger.warning("[HK Sentiment] 雪球讨论脚本: %s", fe)
        result["data"]["xueqiu_sentiment"] = {
            "source": "xueqiu",
            "posts_analyzed": 0,
            "total_engagement": 0,
            "sentiment_temperature": None,
            "fetch_error": fe,
            "signal": "未获取到数据",
        }
    else:
        posts = xq.get("posts") or []
        total = int(xq.get("total") or xq.get("total_count") or len(posts))
        if posts:
            xq_summary = aggregate_sentiment(posts)
            vol = xq.get("volume") or {}
            posts_1d = int(vol.get("posts_1d") or 0)
            total_likes = sum(p.get("like_count", 0) for p in posts)
            total_replies = sum(p.get("reply_count", 0) for p in posts)
            total_retweets = sum(p.get("retweet_count", 0) for p in posts)
            total_engagement = total_likes + total_replies + total_retweets

            if posts_1d >= 80:
                volume_correction = -5
            elif posts_1d >= 50:
                volume_correction = -3
            elif posts_1d >= 20:
                volume_correction = 0
            else:
                volume_correction = +2

            xq_temp_adjusted = round(
                xq_summary["sentiment_temperature"] + volume_correction, 1
            )

            result["data"]["xueqiu_sentiment"] = {
                "source": "xueqiu",
                "posts_analyzed": len(posts),
                "total_engagement": total_engagement,
                "sentiment_temperature": xq_temp_adjusted,
                "sentiment_temperature_raw": xq_summary["sentiment_temperature"],
                "volume_correction": volume_correction,
                "posts_7d": int(vol.get("posts_7d") or 0),
                "posts_1d": posts_1d,
                "total_discussions": total,
                "positive_count": xq_summary["positive_count"],
                "negative_count": xq_summary["negative_count"],
                "neutral_count": xq_summary["neutral_count"],
                "total_likes": total_likes,
                "total_replies": total_replies,
                "total_retweets": total_retweets,
            }
        else:
            result["data"]["xueqiu_sentiment"] = {
                "source": "xueqiu",
                "posts_analyzed": 0,
                "sentiment_temperature": None,
                "fetch_error": "脚本返回无帖子（可能页面结构变化或需登录）",
                "signal": "未获取到数据",
            }
            _logger.warning("[HK Sentiment] 雪球讨论：JSON 成功但 posts 为空")

    soc_temp = (
        (result["data"]["social_sentiment"] or {}).get("sentiment_temperature") or 50
    )
    xq_temp = (result["data"]["xueqiu_sentiment"] or {}).get("sentiment_temperature")
    if xq_temp is not None:
        final_temp = round(float(soc_temp) * 0.7 + float(xq_temp) * 0.3, 1)
    else:
        final_temp = float(soc_temp)

    result["sentiment_temperature"] = final_temp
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

    result["search_snippet"] = snippet_extra
    result["xueqiu_discussion"] = xq

    return result


def search_hk_current_price(stock_name: str, stock_code: str) -> Optional[float]:
    """联网搜索现价（雪球 HTTP 失败时的兜底）。"""
    _logger.info(f"[HK Price] MiniMax 联网搜现价: {stock_name}")
    query = f"{stock_name} {stock_code} 今日股价 收盘价 港元"
    text = run_mcporter_search(query)
    if not text:
        return None
    price_patterns = [
        r"现价[约]?[来是]?(\d+\.?\d*)\s*[港]?元",
        r"(\d+\.?\d*)\s*港[元币]",
        r"股价[约]?(\d+\.?\d*)\s*港",
        r"(\d+\.?\d*)\s*HK\$",
        r"(\d+\.?\d*)\s*hkd",
        r"当前股价[约]?(\d+\.?\d*)",
        r"价格[约]?(\d+\.?\d*)\s*[港]",
    ]
    for pat in price_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            p = float(m.group(1))
            if 1 < p < 10000:
                _logger.info(f"[HK Price] 联网解析现价: {p} 港元")
                return p
    return None
