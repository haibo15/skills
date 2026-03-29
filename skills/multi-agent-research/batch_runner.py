"""
batch_runner.py — A股全量批量分析调度器
=========================================
支持时间窗口控制、断点续跑、进度持久化。

用法:
    # 模式A：直接指定代码列表
    python batch_runner.py --codes 600519,000858,300750

    # 模式B：从某 manifest 找 N 只未完成的
    python batch_runner.py --pick 50 --manifest 创业板

    # 模式C：把某 manifest 未完成的全部跑完
    python batch_runner.py --manifest 科创板 --all-incomplete

    # 标准跑（全量，窗口 22:00-09:00）
    python batch_runner.py --all

    # 自定义窗口
    python batch_runner.py --all --window-start 22:00 --window-end 09:00

    # 只跑指定数量（测试用）
    python batch_runner.py --all --limit 10

    # 重试失败股票（不清除已有成功结果）
    python batch_runner.py --retry-failed

    # 清除所有状态，重新开始
    python batch_runner.py --all --reset

    # 查看当前进度
    python batch_runner.py --status

支持的 --manifest 值：沪市主板 / 深市主板 / 科创板 / 创业板 / 北交所

窗口逻辑:
    - 启动时：窗口未到则 sleep 等窗口开始
    - 每跑完一只：检查是否已过窗口结束时间
        - 未过窗口 → 继续下一只
        - 已过窗口 → 停止，不开新任务
"""

import os
import sys
import json
import time
import asyncio
import signal
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

# ─── 北京时区 ───────────────────────────────────────────────────────────────
def _beijing_now() -> datetime:
    """返回北京时间（UTC+8）"""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Shanghai"))
    except ImportError:
        # Python < 3.9 fallback
        return datetime.utcnow() + timedelta(hours=8)

# ─── 路径设置 ───────────────────────────────────────────────────────────────
_BATCH_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_BATCH_DIR)
sys.path.insert(0, _BATCH_DIR)

# ─── 常量 ───────────────────────────────────────────────────────────────────
REPORTS_DIR = os.path.join(_BATCH_DIR, "reports")
SPLIT_MANIFESTS = {
    "沪市主板": os.path.join(REPORTS_DIR, "batch_manifest_" + "沪市主板" + ".json"),
    "深市主板": os.path.join(REPORTS_DIR, "batch_manifest_" + "深市主板" + ".json"),
    "科创板": os.path.join(REPORTS_DIR, "batch_manifest_" + "科创板" + ".json"),
    "创业板": os.path.join(REPORTS_DIR, "batch_manifest_" + "创业板" + ".json"),
    "北交所": os.path.join(REPORTS_DIR, "batch_manifest_" + "北交所" + ".json"),
}
MAX_CONSECUTIVE_ERRORS = 5  # 连续5只失败则暂停询问
DEFAULT_WINDOW_START = "22:00"
DEFAULT_WINDOW_END = "09:00"
STOCK_LIST_CACHE = os.path.join(_BATCH_DIR, "stock_list_cache.json")

# ─── 全局状态 ────────────────────────────────────────────────────────────────
_g_stop_requested = False
_g_manifest = {}


# ─── 时间窗口工具 ────────────────────────────────────────────────────────────
def parse_window(start: str, end: str) -> tuple:
    """解析窗口时间，返回 (start_hour, start_min, end_hour, end_min)"""
    sh, sm = map(int, start.split(":"))
    eh, em = map(int, end.split(":"))
    return sh, sm, eh, em


def is_in_window(now: datetime, start: str, end: str) -> bool:
    """判断当前时间是否在窗口内"""
    sh, sm, eh, em = parse_window(start, end)
    now_mins = now.hour * 60 + now.minute
    start_mins = sh * 60 + sm
    end_mins = eh * 60 + em

    if start_mins <= end_mins:
        # 同日内：22:00-23:00
        return start_mins <= now_mins < end_mins
    else:
        # 跨午夜：22:00-09:00
        return now_mins >= start_mins or now_mins < end_mins


def time_to_stop(now: datetime, window_start: str, window_end: str) -> bool:
    """
    判断是否已过窗口结束时间。
    跨午夜窗口（如22:00-09:00）：
        - 如果已过午夜（hour < start_hour）且到了结束时间（hour >= end_hour）→ 已过窗口
        - 否则视为仍在窗口内
    同日窗口（如09:00-15:00）：直接比较小时分钟
    """
    sh, sm, eh, em = parse_window(window_start, window_end)
    start_mins = sh * 60 + sm
    end_mins = eh * 60 + em
    now_mins = now.hour * 60 + now.minute

    if start_mins <= end_mins:
        # 同日内窗口：直接比较
        return now_mins >= end_mins
    else:
        # 跨午夜窗口（22:00-09:00）：
        # now.hour < sh (e.g., 03:00 < 22): 午夜后到start前，上半夜还是昨晚的窗口，下半夜(start前)是第二天窗口开始前
        # now.hour >= eh (e.g., 09:00): 已过end，窗口结束
        if now.hour >= eh:
            return True  # 已过窗口结束时间
        return False  # 仍在窗口内（00:00~09:00 或 22:00~23:59）


def wait_until_window_start(window_start: str, window_end: str = "09:00"):
    """
    sleep 直到窗口开始时间。
    正确处理跨午夜窗口（如 22:00-09:00）。
    """
    sh, sm, eh, em = parse_window(window_start, window_end)
    now = _beijing_now()
    target = now.replace(hour=sh, minute=sm, second=0, microsecond=0)

    # 跨午夜窗口（如 22:00-09:00）：start > end
    if sh > eh:
        # 如果当前时间在 end 时间之后，说明今天窗口已过（现在是 09:00-22:00）
        today_end = now.replace(hour=eh, minute=em, second=0, microsecond=0)
        if now >= today_end and target <= now:
            target += timedelta(days=1)
    else:
        # 普通窗口（如同一天 09:00-15:00）
        if target <= now:
            target += timedelta(days=1)

    wait_secs = (target - now).total_seconds()
    print(f"[BATCH] 窗口 {window_start} 才开始，当前时间 {now.strftime('%H:%M')}，等待 {wait_secs/3600:.1f}h ...")
    time.sleep(max(0, wait_secs))


def sleep_until_window_end(window_end: str):
    """sleep 到窗口结束时间"""
    now = _beijing_now()
    _, _, eh, em = parse_window(window_end, window_end)
    target = now.replace(hour=eh, minute=em, second=0, microsecond=0)

    if target <= now:
        target += timedelta(days=1)

    wait_secs = (target - now).total_seconds()
    print(f"[BATCH] 窗口到 {window_end} 结束，sleep {wait_secs/3600:.1f}h ...")
    time.sleep(wait_secs)


# ─── Tushare 股票列表 ────────────────────────────────────────────────────────
def get_tushare_list():
    """从 Tushare 获取全量 A 股股票列表（过滤退市）"""
    import tushare as ts

    token = os.environ.get("TUSHARE_TOKEN", "")
    if not token:
        raise RuntimeError("TUSHARE_TOKEN 未设置")
    ts.set_token(token)
    pro = ts.pro_api()

    print("[BATCH] 从 Tushare 获取全量股票列表 ...")
    df = pro.stock_basic(
        exchange='',
        list_status='L',  # L=上市
        fields='ts_code,symbol,name,area,industry,list_date,market'
    )

    # 过滤：只要 A 股（沪市 .SH / 深市 .SZ / 北交所 .BJ）
    df = df[df['ts_code'].str.match(r'^[0369]\d{5}\.(SH|SZ|BJ)$')]

    stocks = []
    for _, row in df.iterrows():
        code = row['symbol']
        name = row['name']
        ts_code = row['ts_code']
        market = row.get('market', 'Unknown')
        exchange = 'SH' if '.SH' in ts_code else ('SZ' if '.SZ' in ts_code else 'BJ')

        # 过滤名字中带"退"或"*ST"的（风险警示股）；保留普通"ST"
        if '退' in name or '*ST' in name:
            continue

        stocks.append({
            'code': code,
            'name': name,
            'ts_code': ts_code,
            'market': market,
            'exchange': exchange,
        })

    print(f"[BATCH]  获取到 {len(stocks)} 只上市 A 股（已过滤退市）")
    return stocks


def load_cached_stock_list():
    """优先从缓存加载股票列表"""
    if os.path.exists(STOCK_LIST_CACHE):
        mtime = os.path.getmtime(STOCK_LIST_CACHE)
        age_hours = (time.time() - mtime) / 3600
        if age_hours < 24:
            with open(STOCK_LIST_CACHE, encoding='utf-8') as f:
                return json.load(f)
    return None


def save_stock_list_cache(stocks):
    os.makedirs(os.path.dirname(STOCK_LIST_CACHE), exist_ok=True)
    with open(STOCK_LIST_CACHE, 'w', encoding='utf-8') as f:
        json.dump(stocks, f, ensure_ascii=False, indent=2)


def get_stock_list():
    """获取股票列表（缓存优先，24h内不重复拉取）"""
    cached = load_cached_stock_list()
    if cached:
        print(f"[BATCH]  使用缓存股票列表 {len(cached)} 只（<24h）")
        return cached
    stocks = get_tushare_list()
    save_stock_list_cache(stocks)
    return stocks


# ─── Manifest 管理 ──────────────────────────────────────────────────────────
def load_manifest() -> dict:
    """从拆分 manifest 文件加载并合并"""
    manifests = _load_manifests()
    combined = new_empty_manifest()
    for market, m in manifests.items():
        for code, info in m.get('stocks', {}).items():
            combined['stocks'][code] = info
    combined['total'] = len(combined['stocks'])
    combined['completed'] = sum(1 for v in combined['stocks'].values() if v.get('status') == 'completed')
    combined['failed'] = sum(1 for v in combined['stocks'].values() if v.get('status') == 'failed')
    combined['pending'] = combined['total'] - combined['completed'] - combined['failed']
    last_code = None
    for code, info in combined['stocks'].items():
        if info.get('status') == 'completed':
            last_code = code
    if last_code:
        info = combined['stocks'][last_code]
        combined['last_completed_code'] = f"{info.get('stock_name','')}({last_code})"
    updated = None
    for m in manifests.values():
        u = m.get('last_updated', '')
        if u:
            updated = max(updated or '', u)
    combined['last_updated'] = updated or ''
    return combined


def new_empty_manifest() -> dict:
    return {
        'version': 1,
        'total': 0,
        'completed': 0,
        'failed': 0,
        'pending': 0,
        'last_updated': '',
        'last_completed_code': '',
        'stocks': {},  # {code: {status, name, market, attempts, last_attempt, error, report_path}}
    }


def _get_market(code):
    r = code.lstrip("SH").lstrip("SZ").lstrip("BJ")
    if code.startswith("SH"): return "科创板" if r.startswith("688") else "沪市主板"
    if code.startswith("SZ"): return "创业板" if r.startswith("300") else "深市主板"
    if code.startswith("BJ"): return "北交所"
    return "沪市主板"

def _load_manifests():
    return {k: (json.load(open(v, 'r', encoding='utf-8')) if os.path.exists(v) else {"total":0,"completed":0,"stocks":{}}) for k, v in SPLIT_MANIFESTS.items()}

def _save_manifest(market, m):
    m['last_updated'] = _beijing_now().strftime('%Y-%m-%d %H:%M:%S')
    path = SPLIT_MANIFESTS[market]
    import os
    print(f"[DEBUG2] path={os.path.abspath(path)} size_before={os.path.getsize(path)}", flush=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    print(f"[DEBUG2] write done, size_after={os.path.getsize(path)}", flush=True)

def _mark_done(code, name, result, combined_manifest=None):
    market = _get_market(code)
    manifests = _load_manifests()
    m = manifests[market]
    if code not in m['stocks']: m['stocks'][code] = {}
    profile_complete = result.get('profile_complete', False)
    m['stocks'][code].update({'status': 'completed', 'stock_name': name, 'market': market,
        'last_attempt': _beijing_now().strftime('%Y-%m-%d %H:%M:%S'),
        'attempts': m['stocks'][code].get('attempts',0)+1, 'error': '', 'report_path': result.get('report_path',''),
        'profile_complete': profile_complete})
    m['completed'] = sum(1 for v in m['stocks'].values() if v.get('status')=='completed')
    m['total'] = len(m['stocks'])

    # 直接用绝对路径写文件，不依赖SPLIT_MANIFESTS dict（避免编码问题）
    manifest_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reports')
    # 用bytes literal避免任何编码问题
    _FN = {
        '创业板': b'batch_manifest_\xe5\x88\x9b\xe4\xb8\x9a\xe6\x9d\xbf.json',
        # 沪 \xe6\xb2\xaa 勿与 深 \xe6\xb7\xb1 混用（曾误写导致 batch_manifest_汇市主板.json）
        '沪市主板': b'batch_manifest_\xe6\xb2\xaa\xe5\xb8\x82\xe4\xb8\xbb\xe6\x9d\xbf.json',
        '深市主板': b'batch_manifest_\xe6\xb7\xb1\xe5\xb8\x82\xe4\xb8\xbb\xe6\x9d\xbf.json',
        '科创板': b'batch_manifest_\xe7\xa7\x91\xe5\x88\x9b\xe6\x9d\xbf.json',
        '北交所': b'batch_manifest_\xe5\x8c\x97\xe4\xba\xa4\xe6\x89\x80.json',
    }[market]
    manifest_path = os.path.join(manifest_dir, _FN.decode('utf-8'))
    m['last_updated'] = _beijing_now().strftime('%Y-%m-%d %H:%M:%S')
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    print(f"[FIX] _mark_done wrote {code} to {manifest_path}, completed={m['completed']}", flush=True)

    if combined_manifest is not None:
        if code not in combined_manifest['stocks']:
            combined_manifest['stocks'][code] = {}
        combined_manifest['stocks'][code].update(m['stocks'][code])
        combined_manifest['completed'] = sum(1 for v in combined_manifest['stocks'].values() if v.get('status')=='completed')
        combined_manifest['pending'] = sum(1 for v in combined_manifest['stocks'].values() if v.get('status')=='pending')

    _rebuild_index()

def _mark_failed(code, name, err, combined_manifest=None):
    market = _get_market(code)
    manifests = _load_manifests()
    m = manifests[market]
    if code not in m['stocks']: m['stocks'][code] = {}
    m['stocks'][code].update({'status': 'failed', 'stock_name': name, 'market': market,
        'last_attempt': _beijing_now().strftime('%Y-%m-%d %H:%M:%S'),
        'attempts': m['stocks'][code].get('attempts',0)+1, 'error': err[:200]})

    # 直接用绝对路径写文件
    manifest_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reports')
    _FN = {
        '创业板': b'batch_manifest_\xe5\x88\x9b\xe4\xb8\x9a\xe6\x9d\xbf.json',
        # 沪 \xe6\xb2\xaa 勿与 深 \xe6\xb7\xb1 混用（曾误写导致 batch_manifest_汇市主板.json）
        '沪市主板': b'batch_manifest_\xe6\xb2\xaa\xe5\xb8\x82\xe4\xb8\xbb\xe6\x9d\xbf.json',
        '深市主板': b'batch_manifest_\xe6\xb7\xb1\xe5\xb8\x82\xe4\xb8\xbb\xe6\x9d\xbf.json',
        '科创板': b'batch_manifest_\xe7\xa7\x91\xe5\x88\x9b\xe6\x9d\xbf.json',
        '北交所': b'batch_manifest_\xe5\x8c\x97\xe4\xba\xa4\xe6\x89\x80.json',
    }[market]
    manifest_path = os.path.join(manifest_dir, _FN.decode('utf-8'))
    m['last_updated'] = _beijing_now().strftime('%Y-%m-%d %H:%M:%S')
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=2)

    if combined_manifest is not None:
        if code not in combined_manifest['stocks']:
            combined_manifest['stocks'][code] = {}
        combined_manifest['stocks'][code].update(m['stocks'][code])

def _rebuild_index():
    import re as _re
    skip = {'index.md','batch_manifest_沪市主板.json','batch_manifest_深市主板.json',
            'batch_manifest_科创板.json','batch_manifest_创业板.json','batch_manifest_北交所.json',
            'stock_list_沪市主板.json','stock_list_深市主板.json','stock_list_科创板.json',
            'stock_list_创业板.json','stock_list_北交所.json'}
    def fc(t):
        for i,ch in enumerate(t):
            if '\u4e00' <= ch <= '\u9fff':
                j=i
                while j<len(t) and '\u4e00' <= t[j] <= '\u9fff': j+=1
                return t[i:j]
        return t.strip()
    def gs(p):
        try:
            with open(p,'r',encoding='utf-8') as f: c=f.read()
            s={'score':'N/A','decision':'N/A','bull':'N/A','bear':'N/A','risk':'N/A'}
            m=_re.search(r'\*\*([\d.]+)/100\*\*',c); s['score']=f'**{m.group(1)}**' if m else s['score']
            m=_re.search(r'\*\*\u51b3\u7b56\uff1a\*\*\s*([^\n]+)',c); s['decision']=fc(m.group(1)) if m else s['decision']
            m=_re.search(r'\|\s*\u591a\u5934\s*\|\s*([\d.]+)',c); s['bull']=m.group(1) if m else s['bull']
            m=_re.search(r'\|\s*\u7a7a\u5934\s*\|\s*([\d.]+)',c); s['bear']=m.group(1) if m else s['bear']
            m=_re.search(r'\|\s*\u98ce\u63a7\s*\|\s*\d+\s*\|\s*[^|\s]+\s*([^\s|])',c); s['risk']=m.group(1).strip() if m else s['risk']
            return s
        except: return s
    stocks = {}
    for folder in os.listdir(REPORTS_DIR):
        if folder in skip: continue
        fp=os.path.join(REPORTS_DIR,folder)
        if not os.path.isdir(fp): continue
        rd=os.path.join(fp,'reports')
        if not os.path.exists(rd): continue
        nm=folder.split('_',1)[1] if '_' in folder else folder[:8]
        cd=folder.split('_')[0]
        mds=[(f,_re.match(r'([A-Z]{2}\d{6})_(\d{8})_(\d{4})\.md',f)) for f in os.listdir(rd) if f.endswith('.md')]
        vl=[(f,m.group(2),m.group(3)) for f,m in mds if m]
        if not vl: continue
        vl.sort(key=lambda x:x[1]+x[2],reverse=True)
        f,dt,tm=vl[0]; s=gs(os.path.join(rd,f))
        # Format date and time for display: 20260327 2143 -> 2026-03-27 21:43
        dt_fmt = f"{dt[:4]}-{dt[4:6]}-{dt[6:8]}"
        tm_fmt = f"{tm[:2]}:{tm[2:]}"
        stocks[folder]={'name':nm,'code':cd,'date':dt,'time':tm,'date_fmt':dt_fmt,'time_fmt':tm_fmt,'file':f,'scores':s}
    lines=['# \u7814\u62a5\u5386\u53f2\u7d22\u5f15\n','\n(\u6309\u80a1\u7968\u5206\u7ec4\uff0c\u6bcf\u7ec4\u5185\u6309\u65f6\u95f4\u5012\u5e8f\u6392\u5217\uff1b\u8868\u4e2d\u65f6\u95f4\u4e3a\u5317\u4eac\u65f6\u95f4\u3002\u80a1\u7968\u4ee3\u7801\u4e0e `reports/<\u4ee3\u7801>_<\u540d\u79f0>/` \u4e00\u81f4\uff1aA \u80a1\u4e3a `SH######` / `SZ######`\u3002)\n','---\n']
    for folder in sorted(stocks.keys(),key=lambda f:stocks[f]['date']+stocks[f]['time'],reverse=True):
        d=stocks[folder]; s=d['scores']; lp=f'{folder}/reports/{d["file"]}'
        lines.append(f'## {d["name"]}\uff08{d["code"]}\uff09\n\n')
        lines.append('| \u65f6\u95f4\uff08\u5317\u4eac\u65f6\u95f4\uff09 | \u80a1\u7968\u540d\u79f0 | \u80a1\u7968\u4ee3\u7801 | \u7efc\u5408\u8bc4\u5206 | \u51b3\u7b56 | \u591a\u5934\u8bc4\u5206 | \u7a7a\u5934\u8bc4\u5206 | \u98ce\u9669\u7b49\u7ea7 |\n')
        lines.append('| ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ |\n')
        lines.append(f'| {d["date_fmt"]} {d["time_fmt"]} | [{d["name"]}]({lp}) | {d["code"]} | {s["score"]} | {s["decision"]} | {s["bull"]} | {s["bear"]} | {s["risk"]} |\n\n')
    with open(os.path.join(REPORTS_DIR,'index.md'),'w',encoding='utf-8') as f: f.writelines(lines)

def save_manifest(manifest: dict):
    pass  # No longer used, split manifests are updated individually

def print_manifest_summary(manifest: dict):
    manifests = _load_manifests()
    total=sum(len(m.get('stocks',{})) for m in manifests.values())
    done=sum(sum(1 for v in m.get('stocks',{}).values() if v.get('status')=='completed') for m in manifests.values())
    fail=sum(sum(1 for v in m.get('stocks',{}).values() if v.get('status')=='failed') for m in manifests.values())
    pend=total-done-fail
    last='-'; updated='-'; complete_count=0
    for m in manifests.values():
        updated=max(updated,m.get('last_updated','-'))
        for v in m.get('stocks',{}).values():
            if v.get('status')=='completed':
                last=f"{v.get('stock_name','')}({v.get('market','')})"
    incomplete_count = done - complete_count


def print_manifest_summary(manifest: dict):
    """打印进度摘要"""
    total = manifest.get('total', 0)
    done = manifest.get('completed', 0)
    fail = manifest.get('failed', 0)
    pend = manifest.get('pending', 0)
    last = manifest.get('last_completed_code', '-')
    updated = manifest.get('last_updated', '-')

    # 统计档案完整数量
    m_stocks = manifest.get('stocks', {})
    complete_count = sum(1 for v in m_stocks.values() if v.get('profile_complete'))
    incomplete_count = done - complete_count

    print(f"\n{'='*50}")
    print(f"  批量分析进度  ({updated})")
    print(f"{'='*50}")
    print(f"  总数:   {total}")
    print(f"  已完成: {done} ({done/total*100:.1f}%)" if total else "  已完成: 0")
    if done > 0:
        print(f"  档案完整: {complete_count} | 档案骨架: {incomplete_count}")
    print(f"  失败:   {fail}")
    print(f"  待跑:   {pend}")
    print(f"  最新完成: {last}")
    print(f"{'='*50}\n")


# ─── 核心分析函数 ───────────────────────────────────────────────────────────
def run_single_stock(code: str, name: str, force_refresh: bool = False) -> dict:
    """
    运行单只股票分析（调用 coordinator analyze_stock）。
    返回 {"success": bool, "error": str, "report_path": str}
    """
    try:
        import sys
        # 将 multi-agent-research/ 根目录加入 sys.path（这样 coordinator.coordinator 等绝对导入才能工作）
        if _BATCH_DIR not in sys.path:
            sys.path.insert(0, _BATCH_DIR)

        # coordinator.coordinator 作为模块导入（不是从 coordinator 包导入，因为 __init__.py 为空）
        from coordinator.coordinator import analyze_stock

        # 判断是否需要生成/刷新档案
        # Phase0 骨架：每只股票只生成一次骨架（force_refresh 控制）
        # 高质量数据注入：由主会话手动注入，这里只管跑 Phase1/2
        result = asyncio.run(analyze_stock(
            stock_input=f"{name}({code})",
            refresh_business_profile=force_refresh,
            skip_bp_search=True,  # 批量模式：跳过联网搜索，省额度
        ))

        # analyze_stock 可能返回 error 结构
        if result.get('aborted'):
            return {
                'success': False,
                'error': f"aborted: {result.get('user_message', 'unknown')}",
                'report_path': '',
                'profile_complete': False,
            }

        report_path = result.get('report_path', '')
        profile_complete = result.get('profile_complete', False)
        return {
            'success': True,
            'error': '',
            'report_path': report_path,
            'profile_complete': profile_complete,
        }

        report_path = result.get('report_path', '')
        return {
            'success': True,
            'error': '',
            'report_path': report_path,
            'profile_complete': result.get('profile_complete', False),
        }

    except Exception as e:
        return {'success': False, 'error': str(e), 'report_path': ''}


# ─── 主循环 ─────────────────────────────────────────────────────────────────
def run_batch(
    stocks: list,
    manifest: dict,
    window_start: str,
    window_end: str,
    limit: Optional[int] = None,
    force_refresh_bp: bool = False,
):
    """
    主批处理循环。

    策略：
    - 优先跑未完成的（pending）
    - 失败股票最多重试3次
    - 连续5只失败则暂停
    - 窗口结束后不开新任务
    """
    # 把 manifest.stocks 转成 dict 方便查
    m_stocks = manifest.get('stocks', {})

    # 构建待跑列表：pending 优先，其次 failed（最多重试3次）
    pending = []
    retry = []

    for s in stocks:
        code = s['code']
        info = m_stocks.get(code, {})
        status = info.get('status', 'pending')
        attempts = info.get('attempts', 0)

        if status == 'completed':
            continue
        elif status == 'failed' and attempts < 3:
            retry.append(s)
        elif status == 'pending':
            pending.append(s)
        else:
            continue

    # pending 在前，retry 在后（pending 更重要）
    todo = pending + retry
    if limit:
        todo = todo[:limit]

    if not todo:
        print("[BATCH] 没有需要分析的股票（全部已完成或重试次数超限）")
        return

    total = len(todo)
    print(f"[BATCH] 本轮待跑: {total} 只（pending={len(pending)}，retry={len(retry)}）")

    consecutive_errors = 0
    stopped_early = False

    for i, stock in enumerate(todo):
        if _g_stop_requested:
            print(f"\n[BATCH] 收到中断信号，正在停止...")
            stopped_early = True
            break

        # 检查窗口
        now = _beijing_now()
        if time_to_stop(now, window_start, window_end):
            print(f"\n[BATCH] 窗口结束时间已到（{window_end}），停止开启新任务")
            stopped_early = True
            break

        code = stock['code']
        name = stock['name']
        market = stock.get('market', '')

        print(f"\n[BATCH] [{i+1}/{total}] {name}({code}) {market} ...", end='', flush=True)

        # 更新 manifest 状态为 running
        if code not in m_stocks:
            m_stocks[code] = {'status': 'running', 'name': name, 'market': market,
                               'attempts': 0, 'last_attempt': '', 'error': '',
                               'report_path': '', 'profile_complete': False}
        else:
            m_stocks[code]['status'] = 'running'
        manifest['stocks'] = m_stocks
        save_manifest(manifest)

        # 跑这只股票
        # 骨架刷新策略：pending 状态需要骨架（force_refresh=True），retry 状态保持现有骨架
        is_pending = code not in m_stocks or m_stocks[code].get('status') == 'pending'
        result = run_single_stock(code, name, force_refresh=is_pending and force_refresh_bp)

        # 更新 manifest
        m = m_stocks[code]
        m['attempts'] = m.get('attempts', 0) + 1
        m['last_attempt'] = _beijing_now().strftime('%Y-%m-%d %H:%M:%S')

        if result['success']:
            m['status'] = 'completed'
            m['error'] = ''
            m['report_path'] = result['report_path']
            m['profile_complete'] = result.get('profile_complete', False)
            flag = "" if result.get('profile_complete') else " [骨架]"
            market = _mark_done(code, name, result, manifest)
            print(f" [OK]{flag} {result['report_path']} [{market}]")
            consecutive_errors = 0
        else:
            m['status'] = 'failed'
            m['error'] = result['error'][:200]
            m['profile_complete'] = False
            market = _mark_failed(code, name, result['error'], manifest)
            print(f" [FAIL] {result['error'][:80]} [{market}]")
            consecutive_errors += 1

        m_stocks[code] = m

        # 连续错误检查
        if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
            print(f"\n[BATCH] 连续{consecutive_errors}只失败，暂停。修复后重试。")
            break

    # 最终统计
    manifest['stocks'] = m_stocks
    manifest['last_updated'] = _beijing_now().strftime('%Y-%m-%d %H:%M:%S')
    save_manifest(manifest)
    print_manifest_summary(manifest)

    # 写入完成报告（供主会话检测并推送飞书）
    if _g_stop_requested:
        reason = "interrupted"
    elif stopped_early:
        reason = "window_end"
    else:
        reason = "all_done"
    _write_completion_report(reason, manifest)


# ─── 完成报告 ───────────────────────────────────────────────────────────────
COMPLETION_REPORT_PATH = os.path.join(
    os.environ.get("BATCH_COMPLETION_DIR", os.path.join(_BASE_DIR, "..", "output")),
    "batch_completion_report.json"
)


def _write_completion_report(
    reason: str,           # "window_end" | "all_done" | "interrupted" | "error"
    manifest: dict = None,
) -> None:
    """批次结束时写入完成报告，供主会话检测并推送飞书通知"""
    if manifest is None:
        manifest = {}

    m_stocks = manifest.get("stocks", {})
    complete_count = sum(1 for v in m_stocks.values() if v.get("profile_complete"))
    done = manifest.get("completed", 0)
    fail = manifest.get("failed", 0)

    report = {
        "completion_time": _beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
        "reason": reason,
        "total": manifest.get("total", 0),
        "completed": done,
        "failed": fail,
        "profile_complete": complete_count,
        "profile_incomplete": done - complete_count,
        "pending": manifest.get("pending", 0),
        "last_completed_code": manifest.get("last_completed_code", ""),
    }

    out_dir = os.path.dirname(COMPLETION_REPORT_PATH)
    os.makedirs(out_dir, exist_ok=True)
    with open(COMPLETION_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # 打印通知内容（方便查看）
    reason_cn = {
        "window_end": "窗口时间到自然结束",
        "all_done": "全部股票分析完成",
        "interrupted": "被中断",
        "error": "运行异常",
    }.get(reason, reason)

    print(f"\n{'='*50}")
    print(f"  批处理 {reason_cn}！")
    print(f"  完成: {done} 只 | 失败: {fail} 只")
    if done > 0:
        print(f"  档案完整: {complete_count} | 档案骨架: {done - complete_count}")
    print(f"  最新完成: {report['last_completed_code']}")
    print(f"{'='*50}")
    print(f"  通知报告已写入: {COMPLETION_REPORT_PATH}")
    print(f"{'='*50}\n")


# ─── 命令行入口 ─────────────────────────────────────────────────────────────
def parse_args():
    parser = argparse.ArgumentParser(description='A股全量批量分析调度器')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--all', action='store_true', help='跑全量')
    group.add_argument('--status', action='store_true', help='查看当前进度')
    group.add_argument('--retry-failed', action='store_true', help='重试失败的股票')

    parser.add_argument('--limit', type=int, default=None, help='最多跑 N 只（测试用）')
    parser.add_argument('--reset', action='store_true', help='清除所有状态，重新开始')
    parser.add_argument('--window-start', default=DEFAULT_WINDOW_START,
                         help=f'窗口开始时间（默认 {DEFAULT_WINDOW_START}）')
    parser.add_argument('--window-end', default=DEFAULT_WINDOW_END,
                         help=f'窗口结束时间（默认 {DEFAULT_WINDOW_END}）')
    parser.add_argument('--no-sleep', action='store_true', help='不等待窗口，立即开始')
    parser.add_argument('--force-refresh-bp', action='store_true',
                        help='强制刷新 Phase0 骨架档案（覆盖磁盘已有档案）')
    parser.add_argument('--market', default=None,
                        help='只跑指定市场（沪市主板/深市主板/科创板/创业板/北交所）')
    parser.add_argument('--from-manifest-only', action='store_true',
                        help='只使用manifest已有股票，不从Tushare追加新股（配合--market使用）')

    # ── 三种批量输入模式 ────────────────────────────────────────────────
    # 模式A：直接指定代码列表
    parser.add_argument('--codes',
                        help='直接指定待分析股票代码列表，逗号分隔，如: 600519,000858,300750')

    # 模式B：从某 manifest 挑选 N 只未完成的
    parser.add_argument('--pick', type=int, default=None,
                        help='从指定 manifest 中挑选 N 只未完成的股票（配合 --manifest 使用）')

    # 模式C：把某 manifest 中未完成的全部跑完
    parser.add_argument('--all-incomplete', action='store_true',
                        help='把指定 manifest 中所有未完成的股票全部跑完（配合 --manifest 使用）')

    # 指定 manifest 板块（配合 --pick / --all-incomplete / --codes 使用）
    parser.add_argument('--manifest',
                        choices=["沪市主板", "深市主板", "科创板", "创业板", "北交所"],
                        help='指定 manifest 板块（沪市主板/深市主板/科创板/创业板/北交所）')

    return parser.parse_args()


# ── 三种新模式的公共处理函数 ──────────────────────────────────────────────
def _run_manifest_from_stocks(stocks: list, manifest: dict, args):
    """
    模式A/B/C 的公共逻辑：
    初始化 manifest 条目 → 窗口判断 → 执行 batch
    """
    global _g_stop_requested

    if not stocks:
        print("[BATCH] 没有需要分析的股票")
        return

    # 中断信号处理
    def on_interrupt(signum, frame):
        global _g_stop_requested
        _g_stop_requested = True
        print("\n[BATCH] 收到 Ctrl+C，下一只完成后停止...")

    signal.signal(signal.SIGINT, on_interrupt)
    signal.signal(signal.SIGTERM, on_interrupt)

    # 初始化 manifest 中这些股票条目（如果不存在）
    existing_codes = set(manifest.get('stocks', {}).keys())
    for s in stocks:
        if s['code'] not in existing_codes:
            manifest['stocks'][s['code']] = {
                'status': 'pending',
                'name': s.get('name', s['code']),
                'market': s.get('market', ''),
                'attempts': 0,
                'last_attempt': '',
                'error': '',
                'report_path': '',
                'profile_complete': False,
            }

    manifest['total'] = len(stocks)
    manifest['pending'] = sum(
        1 for info in manifest['stocks'].values() if info.get('status') == 'pending'
    )
    manifest['completed'] = sum(
        1 for info in manifest['stocks'].values() if info.get('status') == 'completed'
    )
    manifest['failed'] = sum(
        1 for info in manifest['stocks'].values() if info.get('status') == 'failed'
    )
    save_manifest(manifest)

    print_manifest_summary(manifest)

    # 窗口判断
    if not args.no_sleep:
        now = _beijing_now()
        if not is_in_window(now, args.window_start, args.window_end):
            wait_until_window_start(args.window_start, args.window_end)
        else:
            print(f"[BATCH] 当前在窗口内（{args.window_start}-{args.window_end}），立即开始")
    else:
        print(f"[BATCH] --no-sleep，跳过窗口等待")

    # 执行
    try:
        run_batch(
            stocks=stocks,
            manifest=manifest,
            window_start=args.window_start,
            window_end=args.window_end,
            limit=args.limit,
            force_refresh_bp=args.force_refresh_bp,
        )
    except Exception as e:
        print(f"\n[BATCH] 运行异常: {e}")
        import traceback; traceback.print_exc()
        _write_completion_report("error", manifest)


def main():
    global _g_manifest, _g_stop_requested

    args = parse_args()

    # 中断信号处理
    def on_interrupt(signum, frame):
        global _g_stop_requested
        _g_stop_requested = True
        print("\n[BATCH] 收到 Ctrl+C，下一只完成后停止...")

    signal.signal(signal.SIGINT, on_interrupt)
    signal.signal(signal.SIGTERM, on_interrupt)

    # 加载 manifest
    manifest = load_manifest()

    if args.status:
        print_manifest_summary(manifest)
        return

    if args.reset:
        manifest = new_empty_manifest()
        save_manifest(manifest)
        print("[BATCH] 进度已清除，重新开始")

    # ── 模式A：直接指定代码列表 ─────────────────────────────────────────
    if args.codes:
        code_list = [c.strip() for c in args.codes.split(',') if c.strip()]
        # 从 Tushare 获取这些代码的详细信息
        all_stocks = get_stock_list()
        code_to_stock = {s['code']: s for s in all_stocks}
        stocks = []
        for c in code_list:
            if c in code_to_stock:
                stocks.append(code_to_stock[c])
            else:
                # 尝试加前缀匹配
                found = False
                for prefix in ('SZ', 'SH'):
                    prefixed = c if c.startswith(prefix) else f"{prefix}{c}"
                    if prefixed in code_to_stock:
                        stocks.append(code_to_stock[prefixed])
                        found = True
                        break
                if not found:
                    print(f"[BATCH] 警告: 找不到股票 {c}，跳过")
        print(f"[BATCH] 模式A: 直接指定 {len(stocks)} 只股票")
        _run_manifest_from_stocks(stocks, manifest, args)

    # ── 模式B：从 manifest 挑选 N 只未完成的 ────────────────────────────
    elif args.pick is not None:
        if not args.manifest:
            print("[BATCH] 错误: --pick 需要配合 --manifest 使用")
            return
        manifest_path = SPLIT_MANIFESTS.get(args.manifest)
        if not manifest_path or not os.path.exists(manifest_path):
            print(f"[BATCH] 错误: 找不到 {args.manifest} 的 manifest 文件")
            return
        with open(manifest_path, 'r', encoding='utf-8') as f:
            m_data = json.load(f)
        pending = [
            {'code': code, 'name': info.get('name', code),
             'market': info.get('market', args.manifest)}
            for code, info in m_data.get('stocks', {}).items()
            if info.get('status') == 'pending'
        ]
        stocks = pending[:args.pick]
        print(f"[BATCH] 模式B: 从 {args.manifest} 挑选 {len(stocks)} 只未完成的")
        _run_manifest_from_stocks(stocks, manifest, args)

    # ── 模式C：manifest 全部未完成的 ────────────────────────────────────
    elif args.all_incomplete:
        if not args.manifest:
            print("[BATCH] 错误: --all-incomplete 需要配合 --manifest 使用")
            return
        manifest_path = SPLIT_MANIFESTS.get(args.manifest)
        if not manifest_path or not os.path.exists(manifest_path):
            print(f"[BATCH] 错误: 找不到 {args.manifest} 的 manifest 文件")
            return
        with open(manifest_path, 'r', encoding='utf-8') as f:
            m_data = json.load(f)
        stocks = [
            {'code': code, 'name': info.get('name', code),
             'market': info.get('market', args.manifest)}
            for code, info in m_data.get('stocks', {}).items()
            if info.get('status') == 'pending'
        ]
        print(f"[BATCH] 模式C: {args.manifest} 全部未完成的 {len(stocks)} 只")
        _run_manifest_from_stocks(stocks, manifest, args)

    # ── 原有模式 ─────────────────────────────────────────────────────────
    else:
        # 获取股票列表
        stocks = get_stock_list()

        # 只跑指定市场
        if args.market:
            market_filter = args.market
            stocks = [s for s in stocks if s.get('market') == market_filter]
            print(f"[BATCH] 只跑市场: {market_filter}，共 {len(stocks)} 只")

        # 从manifest直接加载股票列表（不追加新股）
        if args.from_manifest_only and args.market:
            split_manifest_path = SPLIT_MANIFESTS.get(args.market)
            if split_manifest_path and os.path.exists(split_manifest_path):
                with open(split_manifest_path, 'r', encoding='utf-8') as f:
                    split_data = json.load(f)
                stocks = [
                    {'code': code, 'name': info.get('name', ''), 'market': args.market}
                    for code, info in split_data.get('stocks', {}).items()
                    if info.get('status') == 'pending'
                ]
                print(f"[BATCH] 从manifest加载待跑股票: {len(stocks)} 只（不追加新股）")
            else:
                print(f"[BATCH] 警告: 找不到 {args.market} 的manifest文件")

        # 初始化/更新 manifest 中的 pending 数量
        existing_codes = set(manifest.get('stocks', {}).keys())

        for s in stocks:
            if s['code'] not in existing_codes:
                manifest['stocks'][s['code']] = {
                    'status': 'pending',
                    'name': s['name'],
                    'market': s.get('market', ''),
                    'attempts': 0,
                    'last_attempt': '',
                    'error': '',
                    'report_path': '',
                    'profile_complete': False,
                }

        manifest['total'] = len(stocks)
        manifest['pending'] = sum(
            1 for info in manifest['stocks'].values() if info.get('status') == 'pending'
        )
        manifest['completed'] = sum(
            1 for info in manifest['stocks'].values() if info.get('status') == 'completed'
        )
        manifest['failed'] = sum(
            1 for info in manifest['stocks'].values() if info.get('status') == 'failed'
        )
        save_manifest(manifest)

        print_manifest_summary(manifest)

        # 窗口判断
        if not args.no_sleep:
            now = _beijing_now()
            if not is_in_window(now, args.window_start, args.window_end):
                wait_until_window_start(args.window_start, args.window_end)
            else:
                print(f"[BATCH] 当前在窗口内（{args.window_start}-{args.window_end}），立即开始")
        else:
            print(f"[BATCH] --no-sleep，跳过窗口等待")

        # 执行（原有 --all / --retry-failed 模式走这里）
        if args.all or args.retry_failed:
            try:
                run_batch(
                    stocks=stocks,
                    manifest=manifest,
                    window_start=args.window_start,
                    window_end=args.window_end,
                    limit=args.limit,
                    force_refresh_bp=args.force_refresh_bp,
                )
            except Exception as e:
                print(f"\n[BATCH] 运行异常: {e}")
                import traceback
                traceback.print_exc()
                _write_completion_report("error", manifest)
        else:
            # 默认显示状态
            print_manifest_summary(manifest)
            print("用法示例：")
            print("  python batch_runner.py --all                    # 跑全量")
            print("  python batch_runner.py --all --limit 10        # 跑前10只")
            print("  python batch_runner.py --status                # 看进度")
            print("  python batch_runner.py --retry-failed          # 重试失败股票")
            print("  python batch_runner.py --codes 600519,000858  # 模式A：直接指定")
            print("  python batch_runner.py --pick 50 --manifest 创业板  # 模式B")
            print("  python batch_runner.py --manifest 科创板 --all-incomplete  # 模式C")


if __name__ == '__main__':
    main()
