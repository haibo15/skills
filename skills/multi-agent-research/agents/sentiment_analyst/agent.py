"""
情绪分析师 (Sentiment Analyst)
==============================
获取市场情绪数据：以雪球/社交媒体舆情为核心。

重构 (2026-03-20):
- 核心数据源改为 Tavily 搜索（新闻+社交媒体文本情感分析）
- 涨跌停统计已移除（对个股情绪意义不大）
- 资金流数据移除（与个股情绪相关性弱）
- 预留 Xueqiu 舆情接口（需 Playwright，后续扩展）

数据来源优先级：
  1. Tavily 搜索 → 个股新闻/社交媒体情感（主力）
  2. limit_list_d → 市场整体情绪（辅助参考）
  3. Xueqiu 搜索 → 雪球舆情（预留，待扩展）
"""

import os
import sys
import io
import subprocess
if os.environ.get('FORCE_UTF8_STDOUT'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import tushare as ts
import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from typing import List, Tuple

from agents.shared.business_profile_loader import truncate_profile_md

TUSHARE_TOKEN = os.environ.get("TUSHARE_TOKEN", "")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
XQ_A_TOKEN = os.environ.get("XQ_A_TOKEN", "")


def format_ts_code(code: str) -> str:
    """将简化股票代码转换为Tushare格式"""
    code = code.strip().upper()
    if any(code.endswith(x) for x in ['.SH', '.SZ', '.HK', '.US']):
        return code
    if code.startswith('6') or code.startswith('9'):
        return code + '.SH'
    return code + '.SZ'


# ─────────────────────────────────────────
# 情感分析关键词库
# ─────────────────────────────────────────
POSITIVE_WORDS = [
    '增长', '盈利', '突破', '利好', '超预期', '创新高', '扩张', '合作',
    '订单', '获批', '增持', '买入', '看好', '低估', '价值', '业绩',
    '提升', '改善', '加速', '景气', '拐点', '布局', '龙头', '份额'
]
NEGATIVE_WORDS = [
    '亏损', '下降', '下跌', '利空', '不及预期', '诉讼', '处罚',
    '减持', '预警', '下滑', '风险', '破产', 'ST', '*ST', '退市',
    '业绩变脸', '商誉减值', '债务风险', '资金紧张', '竞争加剧',
    '需求下滑', '价格战', '产能过剩', '库存积压', '出口受阻'
]
NEUTRAL_WORDS = [
    '维持', '平稳', '符合预期', '公告', '会议', '投资者', '市场'
]


def _analyze_text_sentiment(text: str) -> dict:
    """
    对一段文本进行情感分析，返回 (score, label)
    score: 0-100，50为中性
    """
    pos_count = sum(1 for w in POSITIVE_WORDS if w in text)
    neg_count = sum(1 for w in NEGATIVE_WORDS if w in text)
    neu_count = sum(1 for w in NEUTRAL_WORDS if w in text)

    total = pos_count + neg_count
    if total == 0:
        # 全是中性词 → 50
        return {'score': 50, 'pos': 0, 'neg': 0, 'label': 'neutral'}

    # 简单打分：正面词给80分，负面词给20分，加权平均
    raw_score = (pos_count * 80 + neg_count * 20) / total
    # 根据绝对强度微调
    intensity = min(1.0, total / 3)  # 关键词越多置信度越高
    score = 50 + (raw_score - 50) * intensity

    if pos_count > neg_count * 2:
        label = 'positive'
    elif neg_count > pos_count * 2:
        label = 'negative'
    else:
        label = 'neutral'

    return {
        'score': round(score, 1),
        'pos': pos_count,
        'neg': neg_count,
        'label': label
    }


def _aggregate_sentiment(items: list) -> dict:
    """
    对一批文本（标题+内容）汇总情感分析
    返回情绪温度 (0-100) 和详细统计
    """
    scores = []
    pos_total = 0
    neg_total = 0
    neu_total = 0

    for item in items:
        text = item.get('title', '') + ' ' + item.get('text', item.get('content', ''))
        result = _analyze_text_sentiment(text)
        scores.append(result['score'])
        if result['label'] == 'positive':
            pos_total += 1
        elif result['label'] == 'negative':
            neg_total += 1
        else:
            neu_total += 1

    total = len(scores)
    if total == 0:
        return {
            'sentiment_temperature': 50,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'avg_score': 50,
            'signal': '无法评估'
        }

    avg_score = round(sum(scores) / total, 1)

    # 信号判断
    if avg_score >= 70:
        signal = '偏多'
    elif avg_score >= 60:
        signal = '略偏多'
    elif avg_score >= 45:
        signal = '中性'
    elif avg_score >= 30:
        signal = '略偏空'
    else:
        signal = '偏空'

    # 情绪温度：0-100，50为中性
    temperature = round(avg_score, 1)

    return {
        'sentiment_temperature': temperature,
        'positive_count': pos_total,
        'negative_count': neg_total,
        'neutral_count': neu_total,
        'avg_score': avg_score,
        'signal': signal
    }


# ─────────────────────────────────────────
# 数据获取函数
# ─────────────────────────────────────────

def _exc_is_tavily_429(e: BaseException) -> bool:
    """与 coordinator.retry_policy.is_http_429 语义一致，供软失败仍返回时打标 _tavily_429。"""
    if isinstance(e, urllib.error.HTTPError) and e.code == 429:
        return True
    s = str(e).lower()
    return "429" in s or "rate limit" in s


def _search_tavily(stock_name: str, stock_code: str, max_results: int = 15) -> Tuple[List, bool]:
    """
    使用 Tavily 搜索个股相关舆情。
    返回 (results, tavily_429_hit)；单条查询失败不中断，但任一次 429 则第二项为 True。
    """
    if not TAVILY_API_KEY:
        return [], False

    # 构造多维度查询
    queries = [
        f"{stock_name} 股票 投资",
        f"{stock_name} 股价 涨跌",
        f"{stock_code} 雪球 讨论",
    ]

    all_results: List = []
    tavily_429 = False
    for query in queries:
        try:
            url = "https://api.tavily.com/search"
            payload = json.dumps({
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": max_results,
                "search_depth": "fast"
            }).encode('utf-8')
            req = urllib.request.Request(
                url, data=payload,
                headers={'Content-Type': 'application/json'}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                results = data.get('results', [])
                all_results.extend(results)
        except Exception as e:
            if _exc_is_tavily_429(e):
                tavily_429 = True

    return all_results, tavily_429


def _xq_symbol(code: str) -> str:
    """将股票代码转换为雪球格式（如 300596 → SZ300596）"""
    code = code.strip()
    if code.startswith('6') or code.startswith('9'):
        return 'SH' + code
    return 'SZ' + code


def _fetch_xueqiu_search(stock_name: str, stock_code: str) -> dict:
    """
    通过 Playwright 访问雪球个股页面 https://xueqiu.com/S/{symbol} 获取讨论帖

    返回 dict（含帖子列表 + 讨论量指标）：
    {
        "posts": [...],           # 帖子正文列表
        "total_count": int,       # 总讨论帖数量
        "total_likes": int,       # 总点赞数
        "total_replies": int,     # 总评论数
        "total_retweets": int,     # 总转发数
    }
    成功返回含 ``posts`` 等字段；失败返回 ``{"_error": "原因"}``（供上层写入 fetch_error）。
    """
    if not XQ_A_TOKEN:
        print("[WARN]   Xueqiu: XQ_A_TOKEN 未设置，跳过")
        return {"_error": "XQ_A_TOKEN 未设置"}

    symbol = _xq_symbol(stock_code)
    script_path = os.path.join(os.path.dirname(__file__), 'scripts', 'xueqiu_search.js')

    try:
        result = subprocess.run(
            ['node', script_path, symbol],
            capture_output=True, text=True, timeout=60,
            env={**os.environ, 'XQ_A_TOKEN': XQ_A_TOKEN},
            encoding='utf-8', errors='replace'
        )
        if result.returncode != 0 or not result.stdout.strip():
            err = (result.stderr or "").strip()[:240]
            print(f"[WARN]   Xueqiu: 脚本执行失败: {err[:100]}")
            return {"_error": f"node rc={result.returncode}" + (f" {err}" if err else "")}

        data = json.loads(result.stdout)
        posts = data.get('posts', [])

        total_likes = sum(p.get('like_count', 0) for p in posts)
        total_replies = sum(p.get('reply_count', 0) for p in posts)
        total_retweets = sum(p.get('retweet_count', 0) for p in posts)

        volume = data.get('volume', {})
        
        return {
            'posts': [
                {'text': p.get('text', ''),
                 'author': p.get('author', ''),
                 'like_count': p.get('like_count', 0),
                 'reply_count': p.get('reply_count', 0),
                 'retweet_count': p.get('retweet_count', 0),
                 'time': p.get('time', '')}
                for p in posts if p.get('text')
            ],
            'total_count': data.get('total', len(posts)),
            'total_likes': total_likes,
            'total_replies': total_replies,
            'total_retweets': total_retweets,
            'posts_7d': volume.get('posts_7d', 0),
            'posts_3d': volume.get('posts_3d', 0),
            'posts_1d': volume.get('posts_1d', 0),
        }
    except subprocess.TimeoutExpired:
        print("[WARN]   Xueqiu: 脚本超时（>60s）")
        return {"_error": "雪球脚本超时(>60s)"}
    except Exception as e:
        print(f"[WARN]   Xueqiu: 获取失败: {e}")
        return {"_error": str(e)[:240]}



# ─────────────────────────────────────────
# 主函数
# ─────────────────────────────────────────

def get_sentiment_data(
    stock_code: str,
    stock_name: str = "",
    days: int = 7,
    business_profile_md: str = "",
) -> dict:
    """
    获取情绪数据

    Args:
        stock_code: 股票代码，如 "600519"
        stock_name: 股票名称，如 "贵州茅台"（可选，不填则从 Tushare 查）
        days: 统计天数（预留参数）
        business_profile_md: Phase0 公司业务档案（用于判断讨论是否贴合主业）
    """
    result = {
        "stock_code": stock_code,
        "stock_name": stock_name or stock_code,
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "success": False,
        "data": {}
    }

    # 如果没传名称，尝试从 Tushare 查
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

    # ── 1. Tavily 搜索（核心数据源）────────────────────
    print(f"[INFO] 情绪分析 → {stock_name}({stock_code})")
    print(f"[INFO] 数据源: Tavily 搜索...")
    tavily_results, tavily_429_hit = _search_tavily(stock_name, stock_code, max_results=15)
    if tavily_429_hit:
        result["_tavily_429"] = True

    if tavily_results:
        # 汇总 Tavily 舆情
        tavily_summary = _aggregate_sentiment(tavily_results)
        result["data"]["social_sentiment"] = {
            "source": "tavily",
            "item_count": len(tavily_results),
            **tavily_summary
        }
        print(f"[INFO]   Tavily: {tavily_summary['positive_count']}正/{tavily_summary['negative_count']}负/{tavily_summary['neutral_count']}中 → 温度{tavily_summary['sentiment_temperature']}")
    else:
        result["data"]["social_sentiment"] = {
            "source": "tavily",
            "item_count": 0,
            "sentiment_temperature": 50,
            "signal": "数据获取失败"
        }
        print(f"[WARN]   Tavily 无数据")

    # ── 2. 雪球搜索（情感 + 讨论量）────────────────
    print(f"[INFO] 数据源: Xueqiu 搜索...")
    xq_data = _fetch_xueqiu_search(stock_name, stock_code)
    if xq_data.get("posts") is not None:
        xq_posts = xq_data['posts']
        xq_summary = _aggregate_sentiment(xq_posts)
        total_count = xq_data['total_count']

        # 讨论量分析（散户密度指标）
        # 讨论帖越多 → 散户越多 → 反向指标（过热则谨慎）
        # 讨论量分析（散户密度指标）
        # posts_7d = 最近7天在样本中出现的帖子数（样本100条，按时间降序）
        # posts_1d = 最近1天在样本中出现的帖子数
        # API总帖子数（total_count）代表该股历史总讨论量
        posts_7d = xq_data.get('posts_7d', 0)
        posts_1d = xq_data.get('posts_1d', 0)
        total_discussions = xq_data.get('total_count', 0)
        total_engagement = (xq_data['total_likes']
                           + xq_data['total_replies']
                           + xq_data['total_retweets'])

        # 帖子数量指标：反映散户关注度（反指逻辑：高位大量讨论=危险，低位大量讨论=机会）
        # posts_1d 阈值说明：样本100条覆盖约1天≈发帖密度高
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

        xq_temp_adjusted = round(
            xq_summary['sentiment_temperature'] + volume_correction, 1
        )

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
            "total_discussions": total_discussions,
            "positive_count": xq_summary['positive_count'],
            "negative_count": xq_summary['negative_count'],
            "neutral_count": xq_summary['neutral_count'],
            "total_likes": xq_data['total_likes'],
            "total_replies": xq_data['total_replies'],
            "total_retweets": xq_data['total_retweets'],
            "signal": "略偏多" if xq_temp_adjusted >= 55 else ("偏空" if xq_temp_adjusted < 45 else "中性")
        }
        print(f"[INFO]   Xueqiu: {xq_summary['positive_count']}正/{xq_summary['negative_count']}负/{xq_summary['neutral_count']}中 | "
              f"{volume_signal} | 互动{total_engagement} | 温度{xq_temp_adjusted}")
    else:
        fetch_err = (xq_data or {}).get("_error", "未获取到雪球数据")
        result["data"]["xueqiu_sentiment"] = {
            "source": "xueqiu",
            "posts_analyzed": 0,
            "total_engagement": 0,
            "sentiment_temperature": None,
            "fetch_error": fetch_err,
            "signal": "未获取到数据（需 xq_a_token）"
        }
        print(f"[WARN]   Xueqiu 无数据: {fetch_err}")

    # ── 3. 综合情绪温度（加权计算）──────────────────
    # 权重：Tavily 社交媒体 70%，Xueqiu 30%（如果有的话）
    tavily_temp = result["data"]["social_sentiment"].get("sentiment_temperature", 50) or 50
    xq_temp = result["data"]["xueqiu_sentiment"].get("sentiment_temperature")

    if xq_temp is not None:
        final_temp = round(tavily_temp * 0.7 + xq_temp * 0.3, 1)
    else:
        final_temp = tavily_temp

    result["sentiment_temperature"] = round(final_temp, 1)

    # 标签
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
    """兼容旧调用：直接返回情绪温度"""
    temp = data.get("sentiment_temperature", 50)
    return {
        "sentiment_temperature": temp,
        "sentiment_label": data.get("sentiment_label", "N/A"),
        "fund_flow_direction": "N/A",  # 已废弃
    }


def main(stock_code: str, stock_name: str = ""):
    """测试主函数"""
    print(f"=" * 60)
    print(f"[SENTIMENT] 情绪分析师启动: {stock_code} {stock_name}")
    print(f"=" * 60)
    data = get_sentiment_data(stock_code, stock_name)
    print(f"\n情绪温度: {data.get('sentiment_temperature')}/100 | {data.get('sentiment_label')}")
    print(f"=" * 60)
    return data


if __name__ == "__main__":
    import urllib.parse
    code = sys.argv[1] if len(sys.argv) > 1 else "600519"
    name = sys.argv[2] if len(sys.argv) > 2 else ""
    main(code, name)
