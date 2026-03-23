"""
研报生成器 (Report Generator) - Phase 3
Auto-generate Markdown research reports

综合分与各维加权：见 ``report_scoring.resolve_scoring``；模板变量组装见 ``report_builder.build_report_vars_dict``。
"""

import os
import sys
from typing import Optional, Tuple

# 保证可 import agents.*（与 coordinator 一致）
_RG_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _RG_ROOT not in sys.path:
    sys.path.insert(0, _RG_ROOT)

from .helpers import _fill_template, _load_template, canonical_reports_folder_code
from .report_builder import build_report_vars_dict
from .time_utils import now_shanghai


def _resolved_display_name(stock_code: str, stock_name: str, fund) -> str:
    """与 report_builder 一致：优先 Tushare basic_info.name。"""
    bi = (fund.get("data", {}).get("basic_info", {}) if fund else {})
    name = bi.get("name") or stock_name or stock_code
    return str(name).strip() if name is not None else stock_code


def _report_dir_for_stock(stock_code: str, stock_name: str, fund) -> str:
    """reports/<代码>_<名称>/reports/，不存在则创建（A 股目录代码为 SH/SZ 前缀）。"""
    disp = _resolved_display_name(stock_code, stock_name, fund)
    key = canonical_reports_folder_code(stock_code)
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(base, "reports", f"{key}_{disp}", "reports")
    os.makedirs(out, exist_ok=True)
    return out


def generate(
    stock_code,
    stock_name,
    fund=None,
    tech=None,
    sent=None,
    news=None,
    bull=None,
    bear=None,
    risk=None,
    port=None,
    phase0=None,
) -> Tuple[str, Optional[str]]:
    now = now_shanghai()
    out = _report_dir_for_stock(stock_code, stock_name, fund)

    template = _load_template()
    use_template = template is not None

    vars_dict = build_report_vars_dict(
        stock_code,
        stock_name,
        now,
        fund=fund,
        tech=tech,
        sent=sent,
        news=news,
        bull=bull,
        bear=bear,
        risk=risk,
        port=port,
        phase0=phase0,
    )

    ts = vars_dict.get("_ts", now.strftime("%Y%m%d_%H%M"))
    fname2 = vars_dict["stock_name"]
    date_s = vars_dict["date_s"]
    time_s = vars_dict["time_s"]
    overall = vars_dict["overall_score"]
    dec_emoji = vars_dict["decision_emoji"]
    dec_cn = vars_dict["decision"]
    conv = vars_dict["conviction"]
    fs_status = vars_dict["fundamental_status"]
    ts_status = vars_dict["technical_status"]
    sent_status = vars_dict["sentiment_status"]
    fund_summary = vars_dict["fundamental_summary"]

    fname = f"{canonical_reports_folder_code(stock_code)}_{ts}.md"
    fpath = os.path.join(out, fname)

    # 去掉仅内部使用的键，避免模板误替换
    vars_for_tpl = {k: v for k, v in vars_dict.items() if not k.startswith("_")}

    if use_template:
        md = _fill_template(template, vars_for_tpl)
    else:
        md = f"""# 投研报告：{fname2}({vars_dict['stock_code']}) | {overall}/100 {dec_emoji}
生成时间：{date_s} {time_s}
---
综合决策：{dec_emoji} {dec_cn} | 置信度：{conv}
基本面：{fs_status} | 技术面：{ts_status} | 情绪面：{sent_status}
---
{fund_summary}
"""

    try:
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(md)
        ok = True
    except Exception:
        ok = False

    return md, fpath if ok else None


if __name__ == "__main__":
    md, path = generate(
        "002602",
        "Century Huatong",
        fund={
            "success": True,
            "data": {
                "basic_info": {
                    "name": "Century Huatong",
                    "industry": "Internet",
                    "pe": 103.5,
                    "roe": 16.12,
                    "pb": 4.34,
                    "debt_ratio": 30.76,
                }
            },
        },
        tech={
            "success": True,
            "data": {
                "current_price": 17.04,
                "ma排列": "Bearish",
                "macd": {
                    "signal": "Death Cross",
                    "dif": -0.54,
                    "dea": -0.44,
                    "histogram": -0.20,
                },
                "rsi": {"rsi6": 26.13, "rsi14": 30.37},
                "kdj": {
                    "k": 24.82,
                    "d": 23.5,
                    "j": 27.45,
                    "signal": "Bearish",
                },
                "boll": {
                    "upper": 20.35,
                    "middle": 17.94,
                    "lower": 15.53,
                    "position": "Below middle",
                },
                "ma": {
                    "ma5": 16.93,
                    "ma10": 17.37,
                    "ma20": 17.92,
                    "ma60": 18.41,
                    "ma120": 18.49,
                },
            },
        },
        sent={"zt_count": 59, "dt_count": 4, "sentiment_temperature": 58},
        bull={
            "bullish_score": 80,
            "overall_summary": "Location has safety margin, upside > downside risk.",
            "bull_case": {
                "upside_scenario": {
                    "target_price": 24.70,
                    "upside_pct": 45,
                    "probability": 20,
                    "trigger": "Catalyst delivery",
                },
                "base_case": {
                    "target_price": 19.94,
                    "upside_pct": 17,
                    "probability": 45,
                    "trigger": "Valuation repair",
                },
                "conservative_case": {
                    "target_price": 17.55,
                    "upside_pct": 3,
                    "probability": 35,
                    "trigger": "Status quo",
                },
            },
        },
        bear={
            "bearish_score": 100,
            "overall_summary": "Risk > Opportunity, downside space larger than upside.",
            "bear_case": {
                "downside_scenario": {
                    "target_price": 10.05,
                    "downside_pct": -41,
                    "probability": 15,
                    "trigger": "Industry recession",
                },
                "base_case": {
                    "target_price": 12.95,
                    "downside_pct": -24,
                    "probability": 40,
                    "trigger": "Mean reversion",
                },
                "soft_landing": {
                    "target_price": 15.51,
                    "downside_pct": -9,
                    "probability": 45,
                    "trigger": "Status quo",
                },
            },
        },
    )
    print(f"Report generated: {path}")
    print(f"Length: {len(md)} chars")
