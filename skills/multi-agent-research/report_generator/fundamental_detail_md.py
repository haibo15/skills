"""
基本面长文：与历史研报（如 SZ002602_世纪华通）一致的【成长性/盈利/估值】段落。
数据来自 calculate_key_metrics 结果，避免仅依赖 stock_basic 中常为空的 PE/ROE。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .helpers import eval_pe, eval_roe, safe


def format_fundamental_analysis_md(
    metrics: Optional[Dict[str, Any]],
    bi: Dict[str, Any],
    scores: Optional[Dict[str, Any]],
) -> str:
    """
    生成「成长性分析」「盈利能力」「估值」「年化EPS」及评分摘要 Markdown。
    metrics 为空时返回空串（由上层决定是否降级为短版）。
    """
    if not metrics:
        return ""

    ind_name = safe(bi.get("industry"), "N/A")
    lines: List[str] = []

    # ── 成长性：分块，块之间空行 ──
    yoy_r = metrics.get("yoy_revenue")
    yoy_np = metrics.get("yoy_net_profit")
    yoy_eps = metrics.get("yoy_eps")
    qoq_r = metrics.get("qoq_revenue")
    qoq_np = metrics.get("qoq_net_profit")
    eps_qoq = metrics.get("eps_qoq")
    rev_qs = metrics.get("qoq_revenue_series") or []
    np_qs = metrics.get("qoq_net_profit_series") or []
    eps_qs = metrics.get("eps_qoq_series_vals") or []
    rm_r = metrics.get("revenue_qoq_momentum") or {}
    rm_np = metrics.get("net_profit_qoq_momentum") or {}
    rm_eps = metrics.get("eps_qoq_momentum") or {}

    growth_blocks: List[List[str]] = []

    rev_lines: List[str] = []
    if yoy_r is not None or qoq_r is not None:
        rev_lines.append(
            f"- 营收 YoY: {_fmt_pct(yoy_r)} | QoQ: {_fmt_pct(qoq_r)} | 趋势: {metrics.get('revenue_trend', 'N/A')}"
        )
        if rev_qs:
            rev_lines.append(
                f"- QoQ 序列: `{rev_qs}`  ·  动量: {rm_r.get('description', '—')}"
            )
    if rev_lines:
        growth_blocks.append(rev_lines)

    np_lines: List[str] = []
    if yoy_np is not None or qoq_np is not None:
        np_lines.append(
            f"- 净利润 YoY: {_fmt_pct(yoy_np)} | QoQ: {_fmt_pct(qoq_np)} | 趋势: {metrics.get('net_profit_trend', 'N/A')}"
        )
        if np_qs:
            np_lines.append(
                f"- QoQ 序列: `{np_qs}`  ·  动量: {rm_np.get('description', '—')}"
            )
    if np_lines:
        growth_blocks.append(np_lines)

    eps_lines: List[str] = []
    if yoy_eps is not None or eps_qoq is not None:
        eps_lines.append(
            f"- EPS YoY: {_fmt_pct(yoy_eps)} | QoQ: {_fmt_pct(eps_qoq)} | 趋势: {metrics.get('eps_trend', 'N/A')}"
        )
        if eps_qs:
            eps_lines.append(
                f"- EPS QoQ 序列: `{eps_qs}`  ·  动量: {rm_eps.get('description', '—')}"
            )
    if eps_lines:
        growth_blocks.append(eps_lines)

    if growth_blocks:
        lines.append("**【成长性分析】**")
        lines.append("")
        for i, block in enumerate(growth_blocks):
            if i > 0:
                lines.append("")
            lines.extend(block)

    # ── 盈利能力 ──
    roe_v = metrics.get("roe")
    yoy_roe = metrics.get("yoy_roe")
    qoq_roe = metrics.get("qoq_roe")
    roe_qs = metrics.get("roe_qoq_series") or []
    roe_m = metrics.get("roe_qoq_momentum") or {}
    gm = metrics.get("gross_margin")

    if roe_v is not None or gm is not None:
        if lines:
            lines.append("")
        try:
            roe_cn = eval_roe(roe_v)
        except Exception:
            roe_cn = "N/A"
        lines.append("**【盈利能力】**")
        lines.append("")
        lines.append(
            f"- ROE: **{safe(roe_v, 'N/A')}%**（{roe_cn}） · YoY: {_fmt_pct(yoy_roe)} · QoQ: {_fmt_pct(qoq_roe)}"
        )
        if roe_qs:
            rq: List[float] = []
            for x in roe_qs[:5]:
                if x is None:
                    continue
                try:
                    rq.append(round(float(x), 2))
                except (TypeError, ValueError):
                    pass
            lines.append("")
            lines.append(
                f"- ROE 趋势: {metrics.get('roe_trend', 'N/A')}  ·  QoQ 序列: `{rq}`  ·  动量: {roe_m.get('description', '—')}"
            )
        lines.append("")
        lines.append(f"- 毛利率: **{safe(gm, 'N/A')}%**  ·  **行业：** {ind_name}")

    # ── 估值 ──
    pe_dyn = metrics.get("pe_dynamic_est")
    pe_ttm = metrics.get("pe_ttm")
    pe_stat = metrics.get("pe")
    pb_v = metrics.get("pb")
    ps_ttm = metrics.get("ps_ttm")
    dv = metrics.get("dv_ttm")
    pe_show = pe_dyn or pe_ttm or pe_stat
    if pe_dyn:
        pe_tag = "动态(预估)"
    elif pe_ttm:
        pe_tag = "TTM"
    else:
        pe_tag = "静态"
    if lines:
        lines.append("")
    lines.append("**【估值】**")
    lines.append("")
    lines.append(
        f"- PE: **{safe(pe_show, 'N/A')}**（{pe_tag}）— {eval_pe(pe_show)}"
    )
    lines.append(f"- PB: **{safe(pb_v, 'N/A')}**  ·  PS_TTM: **{safe(ps_ttm, 'N/A')}**  ·  股息率: **{safe(dv, 'N/A')}%**")

    # ── 年化 EPS ──
    eps_ann = metrics.get("eps_annual_est")
    lines.append("")
    lines.append("**【年化 EPS】**")
    lines.append("")
    lines.append(f"- **{safe(eps_ann, 'N/A')}** 元/股  ·  **行业：** {ind_name}")

    # ── 同行业估值分位 ──
    ip = metrics.get("industry_percentile") or {}
    if ip.get("ok"):
        lines.append("")
        lines.append("**【同业估值分位】**")
        lines.append("")
        lines.append(f"- 交易日：{ip.get('trade_date', 'N/A')} | 同业股票数：{ip.get('peer_count', 'N/A')} 家")
        pe_pct = ip.get("pe_ttm_percentile")
        pb_pct = ip.get("pb_percentile")
        if pe_pct is not None:
            pe_bar = _build_bar(pe_pct)
            lines.append(f"- PE_TTM 分位：{pe_bar} **{pe_pct}%**（越高 = 相对同行越贵）")
        else:
            lines.append(f"- PE_TTM 分位：N/A（无有效数据）")
        if pb_pct is not None:
            pb_bar = _build_bar(pb_pct)
            lines.append(f"- PB 分位：{pb_bar} **{pb_pct}%**（越高 = 相对同行越贵）")
        else:
            lines.append(f"- PB 分位：N/A（无有效数据）")
        if ip.get("note"):
            lines.append(f"- 说明：{ip.get('note')}")
    elif ip.get("skipped"):
        lines.append("")
        lines.append("**【同业估值分位】**")
        lines.append("")
        lines.append(f"- 跳过：{_skip_reason_cn(ip.get('reason', ''))}（金融行业可比性弱）")
    elif ip.get("reason"):
        lines.append("")
        lines.append("**【同业估值分位】**")
        lines.append("")
        lines.append(f"- 未能计算：{_industry_percentile_reason_cn(ip.get('reason', ''))}")

    # ── 评分 ──
    if scores:
        g = scores.get("growth_score")
        p = scores.get("profitability_score")
        v = scores.get("valuation_score")
        q = scores.get("quality_score")
        total = scores.get("total")
        parts = []
        if g is not None:
            parts.append(f"成长性:{g}")
        if p is not None:
            parts.append(f"盈利:{p}")
        if v is not None:
            parts.append(f"估值:{v}")
        if q is not None:
            parts.append(f"质量:{q}")
        br = " | ".join(parts) if parts else ""
        lines.append("")
        if total is not None and br:
            lines.append(f"**基本面综合评分：** **{total}/100**（{br}）")
        elif total is not None:
            lines.append(f"**基本面综合评分：** **{total}/100**")

    return "\n".join(lines)


def _fmt_pct(v: Any) -> str:
    if v is None:
        return "N/A"
    try:
        return f"{float(v):.2f}%"
    except (TypeError, ValueError):
        return "N/A"


def _build_bar(pct: float, width: int = 10) -> str:
    """Build a text bar for percentile display, e.g. '█████░░░░░'."""
    if pct is None:
        return "░" * width
    try:
        pct = float(pct)
    except (TypeError, ValueError):
        return "░" * width
    filled = min(width, max(0, int(round(pct / 100.0 * width))))
    return "█" * filled + "░" * (width - filled)


def _skip_reason_cn(reason: str) -> str:
    """Translate industry percentile skip reason to Chinese."""
    mapping = {
        "financial_sector_low_comparability": "金融行业",
        "non_ashare_skip": "非A股（港/美股）",
    }
    return mapping.get(reason, reason)


def _industry_percentile_reason_cn(reason: str) -> str:
    """Translate industry percentile failure reason to Chinese."""
    mapping = {
        "no_industry": "无行业分类数据",
        "no_trade_date": "无有效交易日",
        "market_snapshot_too_small": "市场截面数据不足",
        "peer_count_insufficient": f"同业公司不足5家（实际{reason.split('=')[-1] if '=' in reason else '若干'}家）",
        "daily_basic_market_error": "全市场估值数据获取失败",
        "stock_basic_error": "股票基础数据获取失败",
        "stock_basic_empty": "股票基础数据为空",
    }
    for k, v in mapping.items():
        if k in reason:
            return v
    return reason
