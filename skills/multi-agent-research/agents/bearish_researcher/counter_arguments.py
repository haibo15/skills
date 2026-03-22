"""反驳多头论点（多空对账由组合经理统一处理）。"""

from typing import Any, Dict, List, Optional


def build_counter_bull_arguments(
    metrics: Dict[str, Any],
    pe_main: Optional[float],
    pe_type: str,
    sentiment_snap: Dict[str, Any],
    st_for_scale: Optional[float],
    news_hits: int,
) -> List[Dict]:
    counter_args: List[Dict] = []
    if pe_main is not None:
        counter_args.append(
            {
                "bull_claim": f"PE仅{pe_main}倍（{pe_type}），估值可接受",
                "bear_counter": "PE低不代表便宜，需看业绩增速与现金流能否兑现",
            }
        )
    else:
        counter_args.append(
            {
                "bull_claim": "估值指标显示不贵或被低估",
                "bear_counter": "缺少可比口径的 PE 时，便宜与否需结合盈利质量与同业对比",
            }
        )
    counter_args.append(
        {
            "bull_claim": "技术指标超卖是买入信号",
            "bear_counter": "弱势股可以长期超卖，技术指标在单边趋势中易钝化",
        }
    )
    if sentiment_snap.get("ok") and st_for_scale is not None and st_for_scale >= 64:
        counter_args.append(
            {
                "bull_claim": "市场情绪与讨论热度对股价有利",
                "bear_counter": "情绪偏高时乐观预期往往已计入价格，回撤时波动与踩踏风险更大",
            }
        )
    if news_hits >= 2:
        counter_args.append(
            {
                "bull_claim": "媒体报道多为中性或正面",
                "bear_counter": f"标题级检索可见约{news_hits}条含监管/业绩/信用类关键词，需阅读原文核实",
            }
        )

    fvr_m = metrics.get("forecast_vs_report") or {}
    if fvr_m.get("comparable") and fvr_m.get("status") == "below_forecast_low":
        counter_args.append(
            {
                "bull_claim": "业绩预告仍给出一定盈利区间",
                "bear_counter": "正式报表已低于预告下限，存在预期下修与信任折价",
            }
        )
    ocf_m = metrics.get("ocf_to_netprofit")
    if ocf_m is not None:
        try:
            ocf_mv = float(ocf_m)
        except (TypeError, ValueError):
            ocf_mv = None
        if ocf_mv is not None and ocf_mv < 0.8:
            counter_args.append(
                {
                    "bull_claim": "利润表增速尚可",
                    "bear_counter": "经营现金流相对净利润偏弱时，盈利含金量与可持续性需单独审视",
                }
            )

    ip_m = metrics.get("industry_percentile") or {}
    if ip_m.get("ok"):
        try:
            pe_pct_m = (
                float(ip_m.get("pe_ttm_percentile"))
                if ip_m.get("pe_ttm_percentile") is not None
                else None
            )
        except (TypeError, ValueError):
            pe_pct_m = None
        if pe_pct_m is not None and pe_pct_m > 80:
            counter_args.append(
                {
                    "bull_claim": "公司质地好，估值有溢价也合理",
                    "bear_counter": "相对同业 PE 分位已处于高位时，溢价依赖持续超预期，若增速放缓易杀估值",
                }
            )

    return counter_args
