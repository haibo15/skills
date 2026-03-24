"""
data_fetcher.py — 新闻数据获取
===============================
职责：
  - Xueqiu 公告 / 资讯抓取
  - 新闻快照持久化

联网搜索委托给 agents.shared.web_searchers（MiniMax MCP 主 + Tavily 备用）。
"""

import os
import sys
import io
import re
import json
import subprocess
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple

# UTF-8 stdout
if os.environ.get('FORCE_UTF8_STDOUT'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

XQ_A_TOKEN = os.environ.get("XQ_A_TOKEN", "")
_SNAPSHOT_MAX_ITEMS = 120

# ─── 路径 & shared 模块导入 ────────────────────────────────────────────────
_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_AGENT_DIR, '..', '..'))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from report_generator.time_utils import now_shanghai
from agents.shared.web_searchers import (
    search_minimax_mcp,
    search_tavily,
    MINIMAX_MCP_FAILURES,
)

# 重新导出，方便外部调用
__all__ = [
    'search_news_minimax_mcp',
    'search_news_tavily',
    'fetch_xueqiu_announcements',
    'fetch_xueqiu_news',
    '_persist_news_snapshot',
]


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def _snippet(text: str, n: int = 200) -> str:
    """截断文本到 n 字符，加省略号"""
    if not text:
        return ''
    t = re.sub(r'\s+', ' ', str(text)).strip()
    return t[:n] + ('…' if len(t) > n else '')


def _ann_date_to_iso(ann_date: str) -> Optional[str]:
    """yyyymmdd → yyyy-mm-dd"""
    if not ann_date or len(str(ann_date)) < 8:
        return None
    s = str(ann_date).replace('-', '')
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}"


def _xq_symbol_for_news(code: str) -> str:
    """股票代码 → 雪球 symbol（如 002602 → SZ002602）"""
    code = code.strip().replace('.SH', '').replace('.SZ', '').replace('.HK', '')
    if code.startswith('6') or code.startswith('9'):
        return 'SH' + code
    return 'SZ' + code


def _ms_to_yyyymmdd_shanghai(ms: float) -> str:
    """雪球时间戳 → 公告日期 yyyymmdd（北京时间）"""
    if not ms:
        return ''
    try:
        from zoneinfo import ZoneInfo
        dt = datetime.fromtimestamp(float(ms) / 1000.0, tz=ZoneInfo('Asia/Shanghai'))
        return dt.strftime('%Y%m%d')
    except (ValueError, OSError, TypeError, ImportError):
        return ''


def _xueqiu_item_time_ms(it: dict) -> float:
    """从雪球条目中提取时间戳（毫秒）"""
    ms = it.get('created_at_ms') or 0
    if ms:
        return float(ms)
    t = it.get('time') or ''
    if not t:
        return 0.0
    try:
        ts = t.replace('Z', '+00:00') if 'Z' in t else t
        return datetime.fromisoformat(ts).timestamp() * 1000
    except (ValueError, TypeError):
        return 0.0


def _filter_by_days(items: list, days: int, max_items: int = 50) -> list:
    """按时间窗口过滤；无法解析时间的条目保留。结果最多 max_items 条"""
    if not items:
        return items
    cutoff_ms = 0.0
    if days > 0:
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_ms = cutoff.timestamp() * 1000
    out = []
    for it in items:
        ms = _xueqiu_item_time_ms(it)
        if ms and cutoff_ms and ms < cutoff_ms:
            continue
        out.append(it)
        if len(out) >= max_items:
            break
    return out


# ---------------------------------------------------------------------------
# 联网搜索（委托给 shared）
# ---------------------------------------------------------------------------
def search_news_minimax_mcp(
    stock_name: str,
    stock_code: str,
    max_results_per_query: int = 12,
    merged_cap: int = 30,
) -> Tuple[list, bool]:
    """使用 MiniMax MCP 搜索个股新闻（委托给 shared.web_searchers）"""
    return search_minimax_mcp(
        stock_name=stock_name,
        stock_code=stock_code,
        extra_queries=[f"{stock_name} 研报 消息", f"{stock_name} 重大事项"],
        max_results_per_query=max_results_per_query,
        merged_cap=merged_cap,
    )


def search_news_tavily(
    stock_name: str,
    stock_code: str,
    max_results_per_query: int = 12,
    merged_cap: int = 30,
) -> Tuple[list, bool]:
    """使用 Tavily 搜索个股新闻（委托给 shared.web_searchers）"""
    return search_tavily(
        stock_name=stock_name,
        stock_code=stock_code,
        extra_queries=[f"{stock_name} 研报 消息", f"{stock_name} 重大事项"],
        max_results_per_query=max_results_per_query,
        merged_cap=merged_cap,
    )


# ---------------------------------------------------------------------------
# 雪球公告
# ---------------------------------------------------------------------------
def _fetch_xueqiu_announcement_items(stock_code: str) -> dict:
    """调用 scripts/xueqiu_announcements.js"""
    if not XQ_A_TOKEN:
        return {"_error": "XQ_A_TOKEN 未设置", "items": [], "mode": None}

    sym = _xq_symbol_for_news(stock_code)
    script_path = os.path.join(_AGENT_DIR, 'scripts', 'xueqiu_announcements.js')
    try:
        proc = subprocess.run(
            ['node', script_path, sym],
            capture_output=True,
            text=True,
            timeout=90,
            env={**os.environ, 'XQ_A_TOKEN': XQ_A_TOKEN},
            encoding='utf-8',
            errors='replace',
        )
        out = (proc.stdout or '').strip()
        if out.startswith('{'):
            try:
                data = json.loads(out)
                if data.get('_error'):
                    return {"_error": data['_error'], "items": [], "mode": None}
                items = data.get('items') or []
                return {
                    "items": items,
                    "mode": data.get('mode'),
                    "total_hint": data.get('total_hint'),
                    "item_count": data.get('item_count', len(items)),
                }
            except json.JSONDecodeError:
                pass
        err = (proc.stderr or '').strip()[:240]
        return {"_error": f"node rc={proc.returncode} {err}", "items": [], "mode": None}
    except subprocess.TimeoutExpired:
        return {"_error": "雪球公告脚本超时(>90s)", "items": [], "mode": None}
    except Exception as e:
        return {"_error": str(e)[:240], "items": [], "mode": None}


def fetch_xueqiu_announcements(stock_code: str, days: int = 90, max_items: int = 30) -> dict:
    """抓取雪球公告（带时间过滤）"""
    print("[INFO] 雪球公告...")
    raw = _fetch_xueqiu_announcement_items(stock_code)
    items = raw.get('items') or []
    filtered = _filter_by_days(items, days, max_items)

    records = []
    for it in filtered:
        if not isinstance(it, dict):
            continue
        ms = float(it.get('created_at_ms') or 0)
        records.append({
            'title': (it.get('title') or '')[:500],
            'url': (it.get('url') or '').strip(),
            'ann_date': _ms_to_yyyymmdd_shanghai(ms),
            'source': 'xueqiu',
        })

    result = {
        "items": records,
        "mode": raw.get('mode'),
        "total_hint": raw.get('total_hint'),
        "item_count": len(records),
        "fetch_error": raw.get('_error'),
    }
    if raw.get('_error'):
        print(f"[WARN]   雪球公告: {raw['_error']}")
    else:
        print(f"[INFO]   雪球公告: {len(records)} 条（mode={raw.get('mode')}）")
    return result


# ---------------------------------------------------------------------------
# 雪球资讯
# ---------------------------------------------------------------------------
def _fetch_xueqiu_news_items(stock_code: str) -> dict:
    """调用 scripts/xueqiu_news.js"""
    if not XQ_A_TOKEN:
        return {"_error": "XQ_A_TOKEN 未设置", "items": [], "mode": None}

    sym = _xq_symbol_for_news(stock_code)
    script_path = os.path.join(_AGENT_DIR, 'scripts', 'xueqiu_news.js')
    try:
        proc = subprocess.run(
            ['node', script_path, sym],
            capture_output=True,
            text=True,
            timeout=90,
            env={**os.environ, 'XQ_A_TOKEN': XQ_A_TOKEN},
            encoding='utf-8',
            errors='replace',
        )
        out = (proc.stdout or '').strip()
        if out.startswith('{'):
            try:
                data = json.loads(out)
                if data.get('_error'):
                    return {"_error": data['_error'], "items": [], "mode": None}
                items = data.get('items') or []
                return {
                    "items": items,
                    "mode": data.get('mode'),
                    "total_hint": data.get('total_hint'),
                    "item_count": data.get('item_count', len(items)),
                }
            except json.JSONDecodeError:
                pass
        err = (proc.stderr or '').strip()[:240]
        return {"_error": f"node rc={proc.returncode} {err}", "items": [], "mode": None}
    except subprocess.TimeoutExpired:
        return {"_error": "雪球资讯脚本超时(>90s)", "items": [], "mode": None}
    except Exception as e:
        return {"_error": str(e)[:240], "items": [], "mode": None}


def fetch_xueqiu_news(stock_code: str, days: int = 30, max_items: int = 30) -> dict:
    """抓取雪球资讯（带时间过滤）"""
    print("[INFO] 雪球资讯...")
    raw = _fetch_xueqiu_news_items(stock_code)
    items = raw.get('items') or []
    filtered = _filter_by_days(items, days, max_items)

    records = []
    for it in filtered:
        if not isinstance(it, dict):
            continue
        text = (it.get('text') or '')[:500]
        title = (it.get('title') or '')[:200] or text[:100]
        records.append({
            'title': title,
            'text': text,
            'url': (it.get('url') or '').strip(),
            'created_at_ms': it.get('created_at_ms'),
            'time': it.get('time'),
            'source': 'xueqiu',
        })

    result = {
        "items": records,
        "mode": raw.get('mode'),
        "total_hint": raw.get('total_hint'),
        "item_count": len(records),
        "fetch_error": raw.get('_error'),
    }
    if raw.get('_error'):
        print(f"[WARN]   雪球资讯: {raw['_error']}")
    else:
        print(f"[INFO]   雪球资讯: {len(records)} 条（mode={raw.get('mode')}）")
    return result


# ---------------------------------------------------------------------------
# 新闻快照
# ---------------------------------------------------------------------------
def _build_news_snapshot_payload(result: dict) -> dict:
    """轻量快照：每条含 date / channel / title / snippet / url"""
    items: List[Dict[str, Any]] = []
    d = result.get('data') or {}

    for ann in d.get('announcements') or []:
        items.append({
            'date': _ann_date_to_iso(ann.get('ann_date', '')),
            'channel': 'announcement',
            'title': (ann.get('title') or '')[:500],
            'snippet': '',
            'url': (ann.get('url') or '').strip(),
        })

    for it in d.get('news') or []:
        if not isinstance(it, dict) or 'error' in it:
            continue
        pd = (it.get('published_date') or it.get('published_time')
              or it.get('date') or '')
        date_str = pd[:10] if isinstance(pd, str) and len(pd) >= 10 else ''
        items.append({
            'date': date_str or None,
            'channel': d.get('news_source', 'unknown'),
            'title': (it.get('title') or '')[:500],
            'snippet': _snippet(it.get('content') or ''),
            'url': (it.get('url') or '').strip(),
        })

    for xq in (d.get('xueqiu_news') or {}).get('items') or []:
        if not isinstance(xq, dict):
            continue
        ms = xq.get('created_at_ms') or 0
        date_str = None
        if ms:
            try:
                from zoneinfo import ZoneInfo
                date_str = datetime.fromtimestamp(
                    float(ms) / 1000.0,
                    tz=ZoneInfo('Asia/Shanghai')
                ).strftime('%Y-%m-%d')
            except (ValueError, OSError, TypeError, ImportError):
                date_str = None
        if not date_str and xq.get('time'):
            try:
                ts = str(xq['time']).replace('Z', '+00:00')
                date_str = datetime.fromisoformat(ts).strftime('%Y-%m-%d')
            except (ValueError, TypeError):
                date_str = None
        items.append({
            'date': date_str,
            'channel': 'xueqiu',
            'title': (xq.get('title') or '')[:500],
            'snippet': _snippet(xq.get('text') or ''),
            'url': (xq.get('url') or '').strip(),
        })

    items.sort(key=lambda row: row.get('date') or '', reverse=True)
    if len(items) > _SNAPSHOT_MAX_ITEMS:
        items = items[:_SNAPSHOT_MAX_ITEMS]

    return {
        'fetch_time': result.get('fetch_time'),
        'windows': result.get('windows'),
        'items': items,
    }


def _persist_news_snapshot(result: dict) -> None:
    """写入快照到 reports/<代码>_<名称>/news/"""
    if os.environ.get('NEWS_SNAPSHOT_DISABLE', '').strip().lower() in ('1', 'true', 'yes'):
        return
    try:
        from report_generator.archive import save_news_snapshot
        payload = _build_news_snapshot_payload(result)
        path = save_news_snapshot(
            result.get('stock_code', ''),
            result.get('stock_name', ''),
            payload
        )
        result['news_snapshot_path'] = path
    except Exception as e:
        result['news_snapshot_error'] = str(e)[:240]
