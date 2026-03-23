"""
多头研究员 (Bullish Researcher)
===============================
基于分析师数据，挖掘买入理由、催化剂、三种情景目标价。

更新 (2026-03-20):
- 使用完整估值体系 PE_TTM/动态PE，而非静态PE
- 多头论点动态化

更新 (2026-03-22):
- 情绪/新闻启发式；三档涨幅随 upside_scale_factor 缩放（与空头对称思路）
- 催化剂：新闻/行业/技术面 + 模板兜底；摘要与建议按分档生成
- 模块拆分：fundamentals / news_signals / sentiment_signals / scenarios / underappreciated / catalysts_builder
"""

import io
import sys
from typing import Dict, Optional

from agents.bullish_researcher.catalysts_builder import build_catalysts
from agents.bullish_researcher.fundamentals import get_fundamental_metrics
from agents.bullish_researcher.news_signals import news_bullish_signals
from agents.bullish_researcher.scenarios import (
    build_bull_case,
    build_summary_recommendation,
)
from agents.bullish_researcher.sentiment_signals import sentiment_bullish_impact
from agents.bullish_researcher.underappreciated import build_underappreciated_positive


def analyze_bullish(
    stock_code: str,
    stock_name: str,
    fundamental_data: Dict = None,
    technical_data: Dict = None,
    sentiment_data: Dict = None,
    news_data: Dict = None,
    business_profile_md: str = "",
) -> Dict:
    """
    多头分析

    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        fundamental_data: 基本面数据
        technical_data: 技术面数据
        sentiment_data: 情绪面数据
        news_data: 新闻面数据
        business_profile_md: Phase0 公司业务档案全文或摘要
    """
    result: Dict = {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "role": "bullish",
        "business_profile_available": bool(business_profile_md and str(business_profile_md).strip()),
    }

    metrics = get_fundamental_metrics(fundamental_data, technical_data)

    current_price: Optional[float] = None
    if technical_data and technical_data.get("success"):
        try:
            current_price = float(technical_data.get("data", {}).get("current_price"))
        except (TypeError, ValueError):
            current_price = None

    pe_main = metrics.get("pe_main")
    pe_type = metrics.get("pe_main_type", "")
    roe = metrics.get("roe")

    sent_delta, sentiment_snap = sentiment_bullish_impact(sentiment_data)
    pos_news_delta, neg_news_delta, news_payload = news_bullish_signals(news_data)
    result["sentiment_context"] = sentiment_snap
    result["news_context"] = news_payload

    st_for_scale: Optional[float] = None
    if sentiment_snap.get("ok"):
        try:
            st_for_scale = float(sentiment_snap["sentiment_temperature"])
        except (TypeError, ValueError, KeyError):
            st_for_scale = None

    nh = int(news_payload.get("negative_hits") or 0)
    ph = int(news_payload.get("positive_hits") or 0)

    if current_price:
        result["bull_case"] = build_bull_case(
            current_price,
            pe_main,
            st_for_scale,
            ph,
            nh,
        )

    industry = None
    if fundamental_data and fundamental_data.get("success"):
        industry = fundamental_data.get("data", {}).get("basic_info", {}).get("industry") or None

    result["catalysts"] = build_catalysts(
        news_payload, industry, technical_data, business_profile_md
    )

    if pe_main is not None:
        if pe_main < 25:
            pe_bull_text = f"PE仅{pe_main}倍（{pe_type}），估值处于历史低位，安全边际充足"
        elif pe_main < 35:
            pe_bull_text = f"PE{pe_main}倍（{pe_type}），估值合理，业绩增长可消化"
        elif pe_main < 50:
            pe_bull_text = f"PE{pe_main}倍（{pe_type}）偏高，但龙头享有溢价"
        else:
            pe_bull_text = f"PE{pe_main}倍（{pe_type}）极高，多头逻辑需业绩支撑"
    else:
        pe_bull_text = "估值数据不可用"

    rsi_opt: Optional[float] = None
    if technical_data and technical_data.get("success"):
        try:
            rsi_opt = float(
                technical_data.get("data", {}).get("rsi", {}).get("rsi14", 50)
            )
        except (TypeError, ValueError):
            rsi_opt = None

    result["underappreciated_positive"] = build_underappreciated_positive(
        pe_bull_text, pe_main, rsi_opt
    )

    if pe_main is not None:
        result["counter_arguments_prepared"] = [
            {
                "bear_risk": f"PE{pe_main}倍（{pe_type}）偏高",
                "bull_counter": f"动态PE仅{pe_main}倍，若业绩增长兑现，估值并不贵",
            },
            {
                "bear_risk": "技术面下降趋势",
                "bull_counter": "RSI已至超卖区域，反弹一触即发"
                if (rsi_opt is not None and rsi_opt < 35)
                else "趋势与均线格局需结合基本面与成交量确认",
            },
        ]
    else:
        result["counter_arguments_prepared"] = [
            {
                "bear_risk": "可比估值口径不足或 PE 缺失",
                "bull_counter": "需结合 TTM/动态 PE 与盈利增速后再判断便宜与否",
            },
            {
                "bear_risk": "技术面下降趋势",
                "bull_counter": "若 RSI 等指标进入超卖区，需结合基本面区分下跌中继与错杀",
            },
        ]

    if ph >= 2:
        result["counter_arguments_prepared"].append(
            {
                "bear_risk": "媒体报道偏谨慎或聚焦风险",
                "bull_counter": f"标题级检索可见约{ph}处偏利好关键词，需阅读原文与财报核实",
            }
        )
    if st_for_scale is not None and st_for_scale <= 38:
        result["counter_arguments_prepared"].append(
            {
                "bear_risk": "情绪低迷，流动性不足",
                "bull_counter": "情绪过冷时悲观预期往往已部分计价，逆向需严格基本面筛选",
            }
        )

    bullish_score = 50

    if pe_main is not None:
        if pe_main < 15:
            bullish_score += 20
        elif pe_main < 25:
            bullish_score += 12
        elif pe_main < 35:
            bullish_score += 5
        elif pe_main < 50:
            bullish_score += 0
        else:
            bullish_score -= 10

    if roe is not None:
        if roe > 20:
            bullish_score += 10
        elif roe > 15:
            bullish_score += 5
        elif roe > 10:
            bullish_score += 0
        else:
            bullish_score -= 5

    if technical_data and technical_data.get("success"):
        if rsi_opt is not None:
            if rsi_opt < 30:
                bullish_score += 15
            elif rsi_opt < 40:
                bullish_score += 8
        if technical_data.get("data", {}).get("ma排列") == "多头排列":
            bullish_score += 10

    bullish_score += sent_delta
    bullish_score += pos_news_delta
    bullish_score -= neg_news_delta

    result["bullish_score"] = min(100, max(0, bullish_score))
    summ, rec = build_summary_recommendation(
        result["bullish_score"], pe_main, sentiment_snap, news_payload
    )
    result["overall_summary"] = summ
    result["recommendation"] = rec

    return result


def main(stock_code: str, stock_name: str = ""):
    """测试主函数"""
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print("=" * 60)
    print(f"[BULLISH] 多头研究员启动: {stock_name}({stock_code})")
    print("=" * 60)

    result = analyze_bullish(stock_code, stock_name)

    print(f"\n[多头评分] {result['bullish_score']}/100")
    print(f"[总结] {result['overall_summary']}")
    print(f"[建议] {result['recommendation']}")

    if result.get("bull_case"):
        bc = result["bull_case"]
        sf = bc.get("scale_factor")
        print(f"\n[情景分析] scale_factor={sf}")
        print(f"  乐观情景: {bc['upside_scenario']['target_price']} (+{bc['upside_scenario']['upside_pct']}%)")
        print(f"  中性情景: {bc['base_case']['target_price']} (+{bc['base_case']['upside_pct']}%)")
        print(f"  保守情景: {bc['conservative_case']['target_price']} (+{bc['conservative_case']['upside_pct']}%)")

    print(f"\n{'=' * 60}")

    return result


if __name__ == "__main__":
    stock_code = sys.argv[1] if len(sys.argv) > 1 else "002602"
    stock_name = sys.argv[2] if len(sys.argv) > 2 else "世纪华通"
    main(stock_code, stock_name)
