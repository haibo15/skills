"""
空头研究员 (Bearish Researcher)
==============================
基于分析师数据，识别风险、量化下行空间。

更新 (2026-03-20):
- 使用完整估值体系 PE_TTM/动态PE，而非静态PE
- 关键风险描述动态化

更新 (2026-03-21):
- 自动引用基本面 `forecast_vs_report`、`ocf_to_netprofit` → `earnings_quality`、空头评分与 key_risks
- `industry_percentile.pe_ttm_percentile` > 80 时追加「相对同业偏贵」风险并加分

更新 (2026-03-22):
- 接入情绪/新闻启发式信号；下行情景与 downside_risk_metrics 随 PE/情绪/新闻强度缩放
- 技术面风险条与 `ma排列`、MACD 文案一致
- 多空对账移至组合经理 `cross_ref_bull_bear()`，空头保持独立

模块拆分 (2026-03-22):
- fundamentals.py / news_signals.py / sentiment_signals.py / technical_signals.py
- scenarios.py / counter_arguments.py / industry_bridge.py
"""

import io
import sys
from typing import Dict, Optional

from agents.bearish_researcher.counter_arguments import build_counter_bull_arguments
from agents.bearish_researcher.fundamentals import (
    get_fundamental_metrics,
    quality_signals_for_bearish,
)
from agents.bearish_researcher.industry_bridge import get_industry_risk_item
from agents.bearish_researcher.news_signals import news_bearish_impact
from agents.bearish_researcher.scenarios import (
    build_bear_case_and_metrics,
    build_summary_recommendation,
)
from agents.bearish_researcher.sentiment_signals import sentiment_bearish_impact
from agents.bearish_researcher.technical_signals import technical_risk_item


def analyze_bearish(
    stock_code: str,
    stock_name: str,
    fundamental_data: Dict = None,
    technical_data: Dict = None,
    sentiment_data: Dict = None,
    news_data: Dict = None,
    business_profile_md: str = "",
) -> Dict:
    """
    空头分析

    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        fundamental_data: 基本面数据
        technical_data: 技术面数据
        sentiment_data: 情绪面数据（sentiment_temperature / sentiment_label）
        news_data: 新闻面数据（公告与新闻标题参与利空关键词扫描）
        business_profile_md: Phase0 公司业务档案（用于业务层利空与集中度风险）
    """
    result = {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "role": "bearish",
        "business_profile_available": bool(business_profile_md and str(business_profile_md).strip()),
    }

    metrics = get_fundamental_metrics(fundamental_data, technical_data)
    quality_risks, quality_score_delta, earnings_quality = quality_signals_for_bearish(metrics)
    result["earnings_quality"] = earnings_quality

    current_price = None
    if technical_data and technical_data.get("success"):
        current_price = technical_data.get("data", {}).get("current_price", None)
        try:
            current_price = float(current_price)
        except (TypeError, ValueError):
            current_price = None

    pe_main = metrics.get("pe_main")
    pe_type = metrics.get("pe_main_type", "")
    pb = metrics.get("pb")

    sentiment_risks, sentiment_delta, sentiment_snap = sentiment_bearish_impact(sentiment_data)
    news_risks, news_delta, news_payload = news_bearish_impact(news_data)
    result["sentiment_context"] = sentiment_snap
    result["news_context"] = news_payload

    st_for_scale: Optional[float] = None
    if sentiment_snap.get("ok"):
        try:
            st_for_scale = float(sentiment_snap["sentiment_temperature"])
        except (TypeError, ValueError, KeyError):
            st_for_scale = None

    news_hits = int(news_payload.get("negative_hits") or 0)

    if current_price:
        bc, drm = build_bear_case_and_metrics(
            current_price, pe_main, st_for_scale, news_hits
        )
        result["bear_case"] = bc
        result["downside_risk_metrics"] = drm

    if pe_main is not None:
        if pe_main >= 70:
            pe_risk_text = f"PE{pe_main}倍({pe_type})，估值极高，严重透支未来"
        elif pe_main >= 50:
            pe_risk_text = f"PE{pe_main}倍({pe_type})，估值偏高，透支未来预期"
        elif pe_main >= 35:
            pe_risk_text = f"PE{pe_main}倍({pe_type})，估值合理偏高"
        else:
            pe_risk_text = f"PE{pe_main}倍({pe_type})，估值相对合理，空头逻辑偏弱"
    else:
        pe_risk_text = "估值数据不可用"

    if pb is not None:
        if pb >= 8:
            pb_risk_text = f"PB{pb}倍偏高，存在净资产泡沫风险"
        elif pb >= 5:
            pb_risk_text = f"PB{pb}倍偏高，需警惕估值回调"
        else:
            pb_risk_text = f"PB{pb}倍在合理区间"
    else:
        pb_risk_text = ""

    industry = None
    if fundamental_data and fundamental_data.get("success"):
        industry = fundamental_data.get("data", {}).get("basic_info", {}).get("industry", "")
    industry_risk_item = get_industry_risk_item(industry)

    tech_risk_item = technical_risk_item(technical_data)

    result["key_risks"] = [
        {
            "risk": pe_risk_text,
            "severity": "极高"
            if (pe_main and pe_main >= 50)
            else ("高" if (pe_main and pe_main >= 35) else "中"),
            "probability": 60
            if (pe_main and pe_main >= 50)
            else (50 if (pe_main and pe_main >= 35) else 30),
            "potential_impact": "-30%" if (pe_main and pe_main >= 50) else "-20%",
            "early_warning_signals": ["业绩增速放缓", "市场情绪转空"],
        },
        tech_risk_item,
        industry_risk_item,
    ]
    if business_profile_md and str(business_profile_md).strip():
        result["key_risks"].insert(
            0,
            {
                "risk": "业务结构与政策/行业依赖（详见公司业务档案「业务风险」「利空催化」）",
                "severity": "中",
                "probability": 50,
                "potential_impact": "-10%~-35%（依主业集中度）",
                "early_warning_signals": ["政策与监管变化", "核心产品或 IP 波动", "主业收入集中度"],
            },
        )
    if sentiment_risks:
        result["key_risks"].extend(sentiment_risks)
    if news_risks:
        result["key_risks"].extend(news_risks)
    if quality_risks:
        result["key_risks"].extend(quality_risks)

    result["counter_bull_arguments"] = build_counter_bull_arguments(
        metrics, pe_main, pe_type, sentiment_snap, st_for_scale, news_hits
    )

    bearish_score = 50

    if pe_main is not None:
        if pe_main >= 70:
            bearish_score += 25
        elif pe_main >= 50:
            bearish_score += 18
        elif pe_main >= 35:
            bearish_score += 10
        elif pe_main >= 25:
            bearish_score += 0
        else:
            bearish_score -= 10

    if pb is not None:
        if pb >= 8:
            bearish_score += 10
        elif pb >= 5:
            bearish_score += 5

    if technical_data and technical_data.get("success"):
        if technical_data.get("data", {}).get("ma排列") == "空头排列":
            bearish_score += 15
        macd = technical_data.get("data", {}).get("macd", {}).get("signal", "")
        if "死叉" in macd:
            bearish_score += 10

    bearish_score += quality_score_delta
    bearish_score += sentiment_delta
    bearish_score += news_delta

    result["bearish_score"] = min(100, max(0, bearish_score))
    summ, rec = build_summary_recommendation(
        result["bearish_score"], pe_main, sentiment_snap, news_hits
    )
    result["overall_summary"] = summ
    result["recommendation"] = rec

    return result


def main(stock_code: str, stock_name: str = ""):
    """测试主函数"""
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print("=" * 60)
    print(f"[BEARISH] 空头研究员启动: {stock_name}({stock_code})")
    print("=" * 60)

    result = analyze_bearish(stock_code, stock_name)

    print(f"\n[空头评分] {result['bearish_score']}/100")
    print(f"[总结] {result['overall_summary']}")
    print(f"[建议] {result['recommendation']}")

    if result.get("bear_case"):
        bc = result["bear_case"]
        print(f"\n[下行情景分析]")
        print(f"  悲观情景: {bc['downside_scenario']['target_price']} ({bc['downside_scenario']['downside_pct']}%)")
        print(f"  中性情景: {bc['base_case']['target_price']} ({bc['base_case']['downside_pct']}%)")
        print(f"  软着陆: {bc['soft_landing']['target_price']} ({bc['soft_landing']['downside_pct']}%)")

    print(f"\n{'=' * 60}")

    return result


if __name__ == "__main__":
    stock_code = sys.argv[1] if len(sys.argv) > 1 else "002602"
    stock_name = sys.argv[2] if len(sys.argv) > 2 else "世纪华通"
    main(stock_code, stock_name)
