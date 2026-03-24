"""
data_fetchers.py — 雪球数据抓取
================================
职责：雪球讨论帖抓取（需 XQ_A_TOKEN）
"""

import os
import sys
import json
import subprocess
from typing import Dict, Any

XQ_A_TOKEN = os.environ.get("XQ_A_TOKEN", "")


def _xq_symbol(code: str) -> str:
    """将股票代码转换为雪球格式（如 002602 → SZ002602）"""
    code = code.strip()
    if code.startswith('6') or code.startswith('9'):
        return 'SH' + code
    return 'SZ' + code


def fetch_xueqiu_search(stock_name: str, stock_code: str) -> Dict[str, Any]:
    """
    通过 node 脚本访问雪球个股页面获取讨论帖。

    返回 dict（含帖子列表 + 讨论量指标）：
    {
        "posts": [...],
        "total_count": int,
        "total_likes": int,
        "total_replies": int,
        "total_retweets": int,
        "posts_7d": int,
        "posts_3d": int,
        "posts_1d": int,
    }
    失败返回 {"_error": "原因"}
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
