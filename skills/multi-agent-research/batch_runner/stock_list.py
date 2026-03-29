"""Tushare 全量 A 股列表与本地缓存。"""

import json
import os
import time

from .paths import STOCK_LIST_CACHE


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
        exchange="",
        list_status="L",
        fields="ts_code,symbol,name,area,industry,list_date,market",
    )

    df = df[df["ts_code"].str.match(r"^[0369]\d{5}\.(SH|SZ|BJ)$")]

    stocks = []
    for _, row in df.iterrows():
        code = row["symbol"]
        name = row["name"]
        ts_code = row["ts_code"]
        market = row.get("market", "Unknown")
        exchange = "SH" if ".SH" in ts_code else ("SZ" if ".SZ" in ts_code else "BJ")

        if "退" in name or "*ST" in name:
            continue

        stocks.append(
            {
                "code": code,
                "name": name,
                "ts_code": ts_code,
                "market": market,
                "exchange": exchange,
            }
        )

    print(f"[BATCH]  获取到 {len(stocks)} 只上市 A 股（已过滤退市）")
    return stocks


def load_cached_stock_list():
    """优先从缓存加载股票列表"""
    if os.path.exists(STOCK_LIST_CACHE):
        mtime = os.path.getmtime(STOCK_LIST_CACHE)
        age_hours = (time.time() - mtime) / 3600
        if age_hours < 24:
            with open(STOCK_LIST_CACHE, encoding="utf-8") as f:
                return json.load(f)
    return None


def save_stock_list_cache(stocks):
    os.makedirs(os.path.dirname(STOCK_LIST_CACHE), exist_ok=True)
    with open(STOCK_LIST_CACHE, "w", encoding="utf-8") as f:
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
