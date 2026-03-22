"""
基本面分析师 (Fundamental Analyst)
===================================
获取指定股票的财务数据，进行基本面分析。

更新 (2026-03-20):
- 重构拆分：metrics.py / data_fetcher.py / calculator.py
- agent.py 仅保留 main() 入口，职责最小化

使用方法：
    sessions_spawn(
        runtime="subagent",
        task="使用基本面分析师角色分析 腾讯控股(0700.HK)，股票代码 0700.HK",
        env={"TUSHARE_TOKEN": "你的token"}
    )

数据来源：Tushare Pro API
"""

import sys
from typing import Dict

# 导入子模块
from .data_fetcher import get_fundamental_data
from .calculator import calculate_key_metrics, calculate_financial_score


def main(stock_code: str) -> Dict:
    """主函数：获取数据并打印关键指标"""
    print(f"基本面分析师启动，分析股票: {stock_code}")
    print("=" * 60)

    data = get_fundamental_data(stock_code)

    if not data.get("success", False):
        print(f"❌ 数据获取失败: {data.get('error', '未知错误')}")
        return data

    metrics = calculate_key_metrics(data)
    scores = calculate_financial_score(metrics)

    basic_info = data.get("data", {}).get("basic_info", {})

    print(f"股票名称: {basic_info.get('name', 'N/A')}")
    print(f"所属行业: {basic_info.get('industry', 'N/A')}")
    print("-" * 60)

    print(f"【综合财务评分】{scores['total']}/100")
    print(
        f"  成长性: {scores['growth_score']}/100 | 盈利能力: {scores['profitability_score']}/100 | "
        f"估值: {scores['valuation_score']}/100 | 质量: {scores.get('quality_score', '—')}/100"
    )
    print("-" * 60)

    print("📈 成长性分析:")
    yoy_r = metrics.get("yoy_revenue")
    yoy_np = metrics.get("yoy_net_profit")
    qoq_r = metrics.get("qoq_revenue")
    qoq_np = metrics.get("qoq_net_profit")
    print(f"  营收 YoY: {yoy_r}% | QoQ: {qoq_r}% | 趋势: {metrics.get('revenue_trend', 'N/A')}")
    print(f"  净利润 YoY: {yoy_np}% | QoQ: {qoq_np}% | 趋势: {metrics.get('net_profit_trend', 'N/A')}")
    print(f"  EPS YoY: {metrics.get('yoy_eps')}% | 趋势: {metrics.get('eps_trend', 'N/A')}")
    print("-" * 60)

    print("💰 估值指标:")
    print(f"  PE(动态预估): {metrics.get('pe_dynamic_est')} | PE_TTM: {metrics.get('pe_ttm')} | 静态PE: {metrics.get('pe')}")
    print(f"  PB: {metrics.get('pb')} | PS_TTM: {metrics.get('ps_ttm')} | 股息率: {metrics.get('dv_ttm')}")
    print(f"  年化EPS(预估): {metrics.get('eps_annual_est')}元/股")
    ip = metrics.get("industry_percentile") or {}
    if ip.get("ok"):
        print("📎 同行业估值粗分位 (stock_basic.industry × 当日全市场 daily_basic):")
        print(f"  交易日 {ip.get('trade_date')} | 同业 n={ip.get('peer_count')}")
        print(
            f"  PE_TTM 分位: {ip.get('pe_ttm_percentile')} | PB 分位: {ip.get('pb_percentile')} "
            "(越高≈相对同行越贵)"
        )
    elif ip.get("skipped"):
        print(f"📎 同行业估值分位: 跳过 ({ip.get('reason')})")
    elif ip.get("reason") or ip.get("error"):
        print(f"📎 同行业估值分位: — ({ip.get('reason') or ip.get('error')})")
    print("-" * 60)

    print("📊 盈利能力:")
    print(f"  ROE: {metrics.get('roe')}% | ROE趋势: {metrics.get('roe_trend', 'N/A')}")
    print(f"  毛利率: {metrics.get('gross_margin')}%")
    if metrics.get("roe_series"):
        print(f"  ROE序列(近4期): {metrics['roe_series']}")
    print("-" * 60)

    print("🔖 扣非 (fina_indicator):")
    print(f"  profit_dedt: {metrics.get('profit_dedt')} | roe_dt: {metrics.get('roe_dt')}")
    print(f"  扣非/净利润(dtprofit_to_profit): {metrics.get('dtprofit_to_profit')}")
    print("-" * 60)

    print("💧 现金流 / 资产负债 (粗):")
    print(f"  经营现金流净额 n_cashflow_act: {metrics.get('net_cashflow_act')}")
    print(f"  经营现金流/净利润: {metrics.get('ocf_to_netprofit')}")
    print(f"  自由现金流 free_cashflow: {metrics.get('free_cashflow')}")
    print(f"  资产负债率: {metrics.get('debt_to_assets_pct')}% | 有息负债(约): {metrics.get('interest_bearing_debt_approx_yuan')}")
    print(f"  货币资金/短期借款: {metrics.get('cash_to_st_debt')}")
    print("-" * 60)

    fvr = metrics.get("forecast_vs_report") or {}
    if fvr.get("comparable"):
        print("📌 预告 vs 正式报表 (同报告期):")
        print(
            f"  状态: {fvr.get('status')} | 实际净利(万): {fvr.get('actual_net_profit_wan')} | "
            f"预告区间(万): [{fvr.get('forecast_np_min_wan')}, {fvr.get('forecast_np_max_wan')}]"
        )
    elif fvr.get("reason"):
        print(f"📌 预告对齐: 未比较 ({fvr.get('reason')})")
    print("-" * 60)

    ex_fmt = data.get("data", {}).get("express") or {}
    if ex_fmt.get("has_express"):
        print("⚡ 业绩快报 (最新公告):")
        print(
            f"  {ex_fmt.get('period', '')} 营收: {ex_fmt.get('revenue')} | "
            f"净利: {ex_fmt.get('n_income')} | 公告日: {ex_fmt.get('ann_date', '—')}"
        )
    evr = metrics.get("express_vs_report") or {}
    if evr.get("compared"):
        print(
            f"  快报 vs 正式报表: 修订额(元) {evr.get('revision_diff_yuan')} | "
            f"修订幅度 {evr.get('revision_diff_pct')}%"
        )
    print("-" * 60)

    fc = data.get("data", {}).get("forecast") or {}
    if fc.get("has_forecast"):
        print("📋 业绩预告:")
        print(f"  {fc.get('signal_emoji', '')} {fc.get('period', '')} | 类型: {fc.get('type', '')} | 净利区间: {fc.get('np_range', '—')}")
        print(f"  公告日: {fc.get('ann_date', '—')}")
    print("=" * 60)

    # 将分数注入 metrics，并随 data 一并返回供调用方使用
    metrics["financial_score"] = scores["total"]
    metrics["financial_score_breakdown"] = {
        "growth": scores["growth_score"],
        "profitability": scores["profitability_score"],
        "valuation": scores["valuation_score"],
        "quality": scores.get("quality_score"),
    }
    data["metrics"] = metrics
    data["scores"] = scores

    return data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python agent.py <stock_code>")
        print("示例: python agent.py 600519")
        sys.exit(1)

    stock_code = sys.argv[1]
    main(stock_code)
