"""
同行业估值粗分位（基于 Tushare 口径）

与 ``industry_risks.py`` 的关系：
- ``industry_risks``：用 ``stock_basic.industry`` 的**行业名称**匹配**静态**风险文案；
- 本模块：用**同一套** ``industry`` 字符串，在**同一交易日**全市场 ``daily_basic`` 中筛同行业股票，
  计算标的 PE_TTM、PB 在同行中的**经验分位**（越高表示相对同行越贵）。

局限：金融股 PE 横截面可比性弱；亏损 PE 常为负，已过滤；样本过少时不输出分位。
"""

import math
from typing import Any, Dict, List, Optional

# 与同业 PE/PB 粗比时跳过（可比性弱）
_FIN_INDUSTRY_SKIP = frozenset({"银行", "保险", "证券", "多元金融"})

# 同行业最少股票数才计算分位
_MIN_PEERS = 5


def _norm_trade_date(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    s = str(raw).replace("-", "").strip()
    if len(s) >= 8:
        return s[:8]
    return None


def _pct_rank_higher_is_expensive(peer_vals: List[float], x: Optional[float]) -> Optional[float]:
    """
    分位含义：约等于「同行中 PE/PB **低于** 标的的比例 ×100」。
    数值越高 = 相对同行越贵（越多同行的估值比标的低）。
    """
    if x is None or x <= 0:
        return None
    valid = []
    for v in peer_vals:
        if v is None:
            continue
        try:
            fv = float(v)
        except (TypeError, ValueError):
            continue
        if math.isnan(fv) or fv <= 0:
            continue
        valid.append(fv)
    if len(valid) < _MIN_PEERS:
        return None
    below = sum(1 for v in valid if v < x)
    equal = sum(1 for v in valid if v == x)
    # 平局取中秩，避免全等时 0 或 100 极端
    rank = (below + equal * 0.5) / len(valid) * 100.0
    return round(rank, 1)


def compute_industry_valuation_percentiles(
    pro,
    ts_code: str,
    industry: str,
    trade_date: Optional[Any],
    valuation: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    在同一交易日全市场估值截面中，按 ``stock_basic.industry`` 筛同业，计算 PE_TTM/PB 粗分位。

    Args:
        pro: Tushare pro_api
        ts_code: 标的 ts_code
        industry: 与 ``basic_info.industry`` 一致
        trade_date: 与全市场 daily_basic 对齐的交易日（YYYYMMDD）
        valuation: 标的当日估值行（含 pe_ttm、pb）；不传则从 pro.daily_basic(ts_code) 最近一日取

    Returns:
        ok / reason / pe_ttm_percentile / pb_percentile / peer_count 等
    """
    out: Dict[str, Any] = {"ok": False}

    if not industry or not str(industry).strip():
        out["reason"] = "no_industry"
        return out

    ind = str(industry).strip()
    if ind in _FIN_INDUSTRY_SKIP:
        out["skipped"] = True
        out["reason"] = "financial_sector_low_comparability"
        return out

    if ts_code.endswith(".HK") or ts_code.endswith(".US"):
        out["reason"] = "non_ashare_skip"
        return out

    td = _norm_trade_date(trade_date)
    if not td:
        out["reason"] = "no_trade_date"
        return out

    try:
        market_df = pro.daily_basic(trade_date=td, fields="ts_code,pe_ttm,pb")
    except Exception as e:
        out["reason"] = f"daily_basic_market_error:{e}"
        return out

    if market_df is None or len(market_df) < _MIN_PEERS:
        out["reason"] = "market_snapshot_too_small"
        return out

    try:
        basic_df = pro.stock_basic(
            exchange="",
            list_status="L",
            fields="ts_code,industry",
        )
    except Exception as e:
        out["reason"] = f"stock_basic_error:{e}"
        return out

    if basic_df is None or len(basic_df) == 0:
        out["reason"] = "stock_basic_empty"
        return out

    merged = market_df.merge(basic_df, on="ts_code", how="inner")
    peer = merged[merged["industry"] == ind]
    if len(peer) < _MIN_PEERS:
        out["reason"] = "peer_count_insufficient"
        out["peer_count"] = int(len(peer))
        return out

    pe_series = peer["pe_ttm"].tolist() if "pe_ttm" in peer.columns else []
    pb_series = peer["pb"].tolist() if "pb" in peer.columns else []

    my_pe = None
    my_pb = None
    if valuation:
        my_pe = valuation.get("pe_ttm")
        my_pb = valuation.get("pb")
    else:
        try:
            one = pro.daily_basic(ts_code=ts_code, trade_date=td, fields="ts_code,pe_ttm,pb")
            if one is not None and len(one) > 0:
                my_pe = one.iloc[0].get("pe_ttm")
                my_pb = one.iloc[0].get("pb")
        except Exception:
            pass

    out["ok"] = True
    out["trade_date"] = td
    out["industry"] = ind
    out["peer_count"] = int(len(peer))
    def _f(x):
        if x is None:
            return None
        try:
            v = float(x)
            return v if not math.isnan(v) else None
        except (TypeError, ValueError):
            return None

    out["pe_ttm_percentile"] = _pct_rank_higher_is_expensive(pe_series, _f(my_pe))
    out["pb_percentile"] = _pct_rank_higher_is_expensive(pb_series, _f(my_pb))
    out["subject_pe_ttm"] = my_pe
    out["subject_pb"] = my_pb
    out["note"] = "分位越高表示相对同行业（Tushare industry 字段）当日截面越偏贵"

    return out
