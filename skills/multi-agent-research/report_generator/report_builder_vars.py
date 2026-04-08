"""
组装 ``report_generator/templates/template.md`` 所需的 ``vars_dict``（与各 agent 输出对接）。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from agents.fundamental_analyst.financial_score import fundamental_score_result

from .helpers import (
    build_news_table_summary,
    fmt_events,
    fmt_risks,
    eval_pe,
    eval_roe,
    eval_rsi,
    safe,
    truncate_plain_text,
    _decision_emoji_and_cn,
    _risk_level_cn,
    canonical_reports_folder_code,
)
from .report_scoring import resolve_scoring
from .fundamental_detail_md import format_fundamental_analysis_md
from .report_builder_sections import (
    build_bar_str,
    build_catalysts_text,
    build_core_risks_text,
    build_dimension_statuses,
    build_forecast_section,
    build_monitoring_plan,
    build_sentiment_display,
)
from .llm_news_summary import llm_summarize_news_for_report


def _build_restructuring_warning(news_data: Any) -> str:
    """
    如果检测到重组/借壳/资产置换等重大事项，在研报中展示警告。
    news_data 应包含 restructuring 字段（由 news_analyst/formatters.py 的 detect_restructuring 返回）。
    """
    if not news_data:
        return ""
    restruct = news_data.get("restructuring") if isinstance(news_data, dict) else None
    if not restruct:
        return ""
    has_r = restruct.get("has_restructuring") if isinstance(restruct, dict) else False
    if not has_r:
        return ""
    summary = restruct.get("summary", "⚠️ 检测到重大资产重组，基本面数据可能失真！")
    evidence = restruct.get("evidence", [])
    lines = [
        "",
        "## ⚠️ 重大事项提醒",
        "",
        summary,
    ]
    if evidence:
        lines.append("")
        lines.append("**证据：**")
        for e in evidence:
            lines.append(f"- {e}")
    lines.append("")
    lines.append("💡 **建议**：以上市公司最新公告为准，本报告中的历史财务数据仅供参考。")
    return "\n".join(lines)


def _risk_inputs_degraded_display(risk: Any) -> str:
    """风控多空情景是否齐全（供模板展示）。"""
    if not risk:
        return "—（未执行风控：无现价或 Phase2 未产出 risk）"
    ing = risk.get("inputs_degraded")
    if ing is True:
        r = (risk.get("position_calculator") or {}).get("inputs_degraded_reason") or ""
        return f"不完整（{r}）" if r else "不完整"
    if ing is False:
        return "完整（多头、空头情景均有）"
    return "—"


def _normalize_time_window_display(tw: Any) -> str:
    """持有期展示统一为中文（兼容旧版「1-3 months」）。"""
    if not isinstance(tw, str):
        return tw
    s = tw.strip()
    if s.replace(" ", "").lower() in ("1-3months", "1~3months"):
        return "1-3个月"
    return tw


def _align_portfolio_decision_summary(text: str) -> str:
    """与综合决策表用语一致：50–64 分档为「持有」（兼容旧版组合经理「观望」摘要）。"""
    if not text or not isinstance(text, str):
        return text
    t = text.replace("评级为观望", "评级为持有")
    t = t.replace("观望（", "持有（")
    return t


def _liquidity_note_display(risk: Any) -> str:
    """流动性说明：优先 liquidity_note，否则回退为等级。"""
    if not risk:
        return "—（未执行风控）"
    ra = risk.get("risk_assessment") or {}
    note = ra.get("liquidity_note")
    if note:
        return str(note)
    lvl = ra.get("liquidity_risk")
    if lvl is not None and str(lvl).strip():
        return f"—（仅等级：{lvl}，无量比说明）"
    return "—"


def build_report_vars_dict(
    stock_code: str,
    stock_name: str,
    now: datetime,
    fund: Any = None,
    tech: Any = None,
    sent: Any = None,
    news: Any = None,
    bull: Any = None,
    bear: Any = None,
    risk: Any = None,
    port: Any = None,
    phase0: Any = None,
) -> Dict[str, Any]:
    """
    组装研报模板所需的 ``vars_dict``（占位符与 ``templates/template.md`` 一致）。
    同时写入 ``date_s`` / ``time_s`` 供降级 Markdown 使用。
    """
    date_s = now.strftime("%Y-%m-%d")
    time_s = now.strftime("%H:%M")
    ts = now.strftime("%Y%m%d_%H%M")

    overall, fs, ts_s, sent_s, news_s, bull_s, bear_s, _score_src = resolve_scoring(
        fund, tech, sent, news, bull, bear, port
    )
    _, _, _f_scores = fundamental_score_result(fund)
    growth_score_val = _f_scores.get("growth_score") if _f_scores else None
    profit_score_val = _f_scores.get("profitability_score") if _f_scores else None
    valuation_score_val = _f_scores.get("valuation_score") if _f_scores else None
    quality_score_val = _f_scores.get("quality_score") if _f_scores else None

    km: Optional[Dict[str, Any]] = None
    if fund and fund.get("success"):
        try:
            from agents.fundamental_analyst.key_metrics import calculate_key_metrics

            km = calculate_key_metrics(fund)
        except Exception:
            km = None

    price = "N/A"
    ma_arr = "N/A"
    msig = "N/A"
    rsi14 = "N/A"
    if tech and tech.get("success"):
        d = tech.get("data", {})
        price = safe(d.get("current_price"), "N/A")
        ma_arr = safe(d.get("ma排列"), "N/A")
        msig = safe(d.get("macd", {}).get("signal"), "N/A")
        rsi14 = safe(d.get("rsi", {}).get("rsi14"), "N/A")

    if overall >= 80:
        dec, conv, rec = "强烈买入", "高", "10-15%"
    elif overall >= 65:
        dec, conv, rec = "买入", "中", "5-10%"
    elif overall >= 50:
        dec, conv, rec = "持有", "中", "3-5%"
    elif overall >= 35:
        dec, conv, rec = "减仓", "中", "0-3%"
    else:
        dec, conv, rec = "卖出", "高", "0%"

    bi = (fund.get("data", {}).get("basic_info", {}) if fund else {})
    fname2 = safe(bi.get("name", stock_name))
    find = safe(bi.get("industry"), "N/A")
    if km:
        fpe = safe(
            km.get("pe_dynamic_est") or km.get("pe_ttm") or km.get("pe") or bi.get("pe"),
            "N/A",
        )
        fpb = safe(km.get("pb") if km.get("pb") is not None else bi.get("pb"), "N/A")
        froe = safe(
            km.get("roe") if km.get("roe") is not None else bi.get("roe"), "N/A"
        )
        fdebt = safe(
            km.get("debt_to_assets_pct")
            if km.get("debt_to_assets_pct") is not None
            else bi.get("debt_ratio"),
            "N/A",
        )
    else:
        fpe = safe(bi.get("pe"), "N/A")
        fpb = safe(bi.get("pb"), "N/A")
        froe = safe(bi.get("roe"), "N/A")
        fdebt = safe(bi.get("debt_ratio"), "N/A")

    fund_txt = f"PE={fpe}, ROE={froe}%, Debt Ratio={fdebt}%. "
    fund_txt += (
        "Fundamentals are strong."
        if fs >= 70
        else ("Fundamentals are weak, watch risks." if fs < 50 else "Fundamentals are neutral.")
    )

    td = tech.get("data", {}) if tech else {}
    _ma = td.get("ma") or {}
    ma5 = safe(_ma.get("ma5"), "N/A")
    ma10 = safe(_ma.get("ma10"), "N/A")
    ma20 = safe(_ma.get("ma20"), "N/A")
    ma60 = safe(_ma.get("ma60"), "N/A")
    ma120 = safe(_ma.get("ma120"), "N/A")
    _boll = td.get("boll") or {}
    bpos = safe(_boll.get("signal") or _boll.get("position"), "N/A")
    tech_sum = f"{ma_arr}, {msig}, RSI={rsi14}"

    ns = news or {}
    ntotal = safe(ns.get("news_summary", {}).get("total_news_30d", 0))
    npos = safe(ns.get("news_summary", {}).get("positive", 0))
    nneu = safe(ns.get("news_summary", {}).get("neutral", 0))
    nneg = safe(ns.get("news_summary", {}).get("negative", 0))
    nsum_txt = safe(ns.get("news_summary_text"), "Recent news is neutral.")
    kevents = fmt_events(ns.get("key_events", []))
    news_summary_for_table = build_news_table_summary(
        ntotal, npos, nneu, nneg, news_s, nsum_txt
    )
    news_body_for_section = truncate_plain_text(nsum_txt, 2200)
    try:
        _cd_early = canonical_reports_folder_code(stock_code) or stock_code
        _tl, _ss = llm_summarize_news_for_report(
            str(fname2),
            str(_cd_early),
            ns,
            ntotal,
            npos,
            nneu,
            nneg,
            news_s,
            kevents,
        )
        if _tl:
            news_summary_for_table = _tl
        if _ss:
            news_body_for_section = _ss
    except Exception:
        pass

    bc = (bull.get("bull_case", {}) if bull else {})
    bup_p = safe(bc.get("upside_scenario", {}).get("target_price"), "N/A")
    bup_pt = safe(bc.get("upside_scenario", {}).get("upside_pct"), "N/A")
    bup_pr = safe(bc.get("upside_scenario", {}).get("probability"), "N/A")
    bbase_p = safe(bc.get("base_case", {}).get("target_price"), "N/A")
    bbase_pt = safe(bc.get("base_case", {}).get("upside_pct"), "N/A")
    bbase_pr = safe(bc.get("base_case", {}).get("probability"), "N/A")
    bcon_p = safe(bc.get("conservative_case", {}).get("target_price"), "N/A")
    bcon_pt = safe(bc.get("conservative_case", {}).get("upside_pct"), "N/A")
    bcon_pr = safe(bc.get("conservative_case", {}).get("probability"), "N/A")
    bull_sum = safe(bull.get("overall_summary", "Bull case pending analysis.") if bull else "No data.")
    bull_under = bull.get("underappreciated_positive", []) if bull else []
    bull_u_txt = "\n".join([f"- {x}" for x in bull_under]) if bull_under else "None"
    catalysts_text = build_catalysts_text(bull)

    bdc = (bear.get("bear_case", {}) if bear else {})
    bdn_p = safe(bdc.get("downside_scenario", {}).get("target_price"), "N/A")
    bdn_pt = safe(bdc.get("downside_scenario", {}).get("downside_pct"), "N/A")
    bdn_pr = safe(bdc.get("downside_scenario", {}).get("probability"), "N/A")
    bbase2_p = safe(bdc.get("base_case", {}).get("target_price"), "N/A")
    bbase2_pt = safe(bdc.get("base_case", {}).get("downside_pct"), "N/A")
    bbase2_pr = safe(bdc.get("base_case", {}).get("probability"), "N/A")
    bsoft_p = safe(bdc.get("soft_landing", {}).get("target_price"), "N/A")
    bsoft_pt = safe(bdc.get("soft_landing", {}).get("downside_pct"), "N/A")
    bsoft_pr = safe(bdc.get("soft_landing", {}).get("probability"), "N/A")
    bear_sum = safe(bear.get("overall_summary", "Bear case pending analysis.") if bear else "No data.")
    bear_risks = fmt_risks(bear.get("key_risks", []) if bear else [])
    brm = bear.get("downside_risk_metrics", {}) if bear else {}
    bear_maxdd = safe(brm.get("max_drawdown_potential"), "N/A")
    bear_var = safe(brm.get("value_at_risk_95"), "N/A")
    bear_cvar = safe(brm.get("cvar"), "N/A")

    if risk:
        pc = risk.get("position_calculator", {})
        rlvl = safe(risk.get("risk_assessment", {}).get("overall_risk_level"), "Medium")
        rscr = safe(risk.get("risk_assessment", {}).get("risk_score"), 50)
        rvol = safe(risk.get("risk_assessment", {}).get("volatility"), "Medium")
        rliq = safe(risk.get("risk_assessment", {}).get("liquidity_risk"), "Low")
        rup = safe(pc.get("upside_pct"), "N/A")
        rdown = safe(pc.get("downside_pct"), "N/A")
        rmax = round(safe(pc.get("max_allowed", 0.25), 0.25) * 100, 0)
        sl = safe(risk.get("stop_loss_plan", {}).get("hard_stop", {}).get("price"), "N/A")
        strail = safe(risk.get("stop_loss_plan", {}).get("trailing_stop", {}).get("activation_pct"), "N/A")
        stime = safe(risk.get("stop_loss_plan", {}).get("time_stop", {}).get("days"), "N/A")
        em = risk.get("emergency_protocol", {})
        em_mkt = safe(em.get("market_crash"), "N/A")
        em_sgl = safe(em.get("single_stock_crash"), "N/A")
        em_liq = safe(em.get("liquidity_crisis"), "N/A")
    else:
        rlvl, rscr, rvol, rliq = "Medium", 50, "Medium", "Low"
        rup, rdown, rmax = "N/A", "N/A", 25.0
        sl, strail, stime = "N/A", 10, 21
        em_mkt, em_sgl, em_liq = "Keep 50% cash", "Stop immediately", "Sell liquid first"

    risk_inputs_degraded_display = _risk_inputs_degraded_display(risk)
    liquidity_note_display = _liquidity_note_display(risk)

    if port:
        tp = port.get("trade_plan", {})
        t1 = safe(tp.get("exit_targets", {}).get("target_1"), "N/A")
        t1p = safe(tp.get("exit_targets", {}).get("target_1_pct"), "N/A")
        t2 = safe(tp.get("exit_targets", {}).get("target_2"), "N/A")
        t2p = safe(tp.get("exit_targets", {}).get("target_2_pct"), "N/A")
        tw = safe(tp.get("time_window"), "1-3个月")
        tdec = safe(tp.get("decision_summary"), f"{dec}（综合分{overall}）")
        tzone = safe(tp.get("entry_zones", {}).get("primary"), f"near {price}")
        tinit = safe(tp.get("position", {}).get("initial_pct"), rec)
        tadd = safe(tp.get("position", {}).get("add_on_drop"), "N/A")
        tmax = safe(tp.get("position", {}).get("max_total_pct"), rec)
        slpct = safe(tp.get("stop_loss", {}).get("pct"), "N/A")
        bkp = safe(port.get("bull_vs_bear_summary", {}).get("bull_key_point"), "N/A")
        bekp = safe(port.get("bull_vs_bear_summary", {}).get("bear_key_point"), "N/A")
        tie = safe(port.get("bull_vs_bear_summary", {}).get("final_tiebreaker"), "风控优先，顺势而为")
    else:
        t1, t1p, t2, t2p = "N/A", "N/A", "N/A", "N/A"
        tw = "1-3个月"
        tdec = f"{dec}（综合分{overall}）"
        tzone = f"near {price}"
        tinit, tadd, tmax = rec, "N/A", rec
        slpct = "N/A"
        bkp, bekp = bull_sum, bear_sum
        tie = "风控优先，等待更好入场" if dec == "持有" else "顺势而为"

    tw = _normalize_time_window_display(tw)

    tdec = _align_portfolio_decision_summary(tdec)

    if now.month < 12:
        review_dt = now.replace(month=now.month + 1).strftime("%Y-%m-%d")
    else:
        review_dt = now.replace(year=now.year + 1, month=1).strftime("%Y-%m-%d")

    if sl == "N/A" and price != "N/A":
        try:
            sl = round(float(price) * 0.85, 2)
            slpct = f"-{round((1 - float(sl) / float(price)) * 100, 1)}%"
        except (TypeError, ValueError, ZeroDivisionError):
            pass

    fpe_eval = eval_pe(fpe)
    froe_eval = eval_roe(froe)
    rsi14_eval = eval_rsi(rsi14)

    dec_emoji, dec_cn = _decision_emoji_and_cn(overall)
    rlvl_cn = _risk_level_cn(rlvl)

    dim = build_dimension_statuses(fs, ts_s, sent_s, news_s, 0, 0, rlvl, rlvl_cn)
    fs_status = dim["fs_status"]
    ts_status = dim["ts_status"]
    sent_status = dim["sent_status"]
    news_status = dim["news_status"]

    (
        sentiment_data_line,
        sent_summary,
        sentiment_temp_line,
        sentiment_footer_en,
    ) = build_sentiment_display(sent, sent_s)

    fund_summary = (
        "基本面良好，估值合理。"
        if fs >= 70
        else ("基本面较弱，关注风险。" if fs < 50 else "基本面一般，建议观望。")
    )
    tech_summary = f"{ma_arr}，{msig}，RSI={rsi14}({rsi14_eval})"
    news_summary_text_val = news_summary_for_table
    bull_summary = bull_sum if bull_sum else "多头逻辑待分析。"
    bear_summary = bear_sum if bear_sum else "空头逻辑待分析。"
    risk_summary = f"风险等级{rlvl}，建议仓位{rec}，最大仓位{rmax}%。详情见§7。"

    t1_str = f"{t1}元" if t1 != "N/A" else "待定"
    t2_str = f"{t2}元" if t2 != "N/A" else "待定"
    sl_str = f"{sl}元" if sl != "N/A" else "待定"

    core_risks_text = build_core_risks_text(bear)
    mon = build_monitoring_plan()

    df_f = "✅" if (fund and fund.get("success")) else "❌"
    df_t = "✅" if (tech and tech.get("success")) else "❌"
    df_s = "✅" if sent else "⚠️ N/A"
    df_n = "✅" if (news and news.get("success")) else "❌"

    bar_str = build_bar_str(fs, ts_s, sent_s, news_s, bull_s, bear_s, overall)

    forecast_info = (fund.get("data", {}).get("forecast") if fund else None) or None
    forecast_section = build_forecast_section(forecast_info)

    detail_md = format_fundamental_analysis_md(km, bi, _f_scores)
    if detail_md:
        fundamental_report_body = f"{detail_md}\n\n{fund_txt}"
    else:
        fundamental_report_body = (
            f"**PE(TTM)：** {fpe}（{fpe_eval}）| **PB：** {fpb} | **ROE：** {froe}%（{froe_eval}）\n"
            f"**资产负债率：** {fdebt}% | **行业：** {find}\n"
            f"基本面评分：{fs}/100"
            + (
                f"（成长:{growth_score_val} | 盈利:{profit_score_val} | 估值:{valuation_score_val} | 质量:{quality_score_val}）"
                if _f_scores
                else ""
            )
            + f" - {fund_txt}"
        )

    tracking_summary = ""
    if fund and fund.get("success"):
        try:
            from report_generator.archive import StockArchive

            folder_name = str(fname2).strip() if fname2 and str(fname2).strip() != "N/A" else (
                str(stock_name).strip() if stock_name else stock_code
            )
            arch = StockArchive(stock_code, folder_name)
            tracking_summary = arch.build_tracking_summary(limit=4)
        except Exception:
            tracking_summary = ""

    code_display = canonical_reports_folder_code(stock_code) or stock_code

    # Phase 0: Business Profile
    business_profile_md = ""
    if phase0 and phase0.get("success"):
        business_profile_md = phase0.get("profile_md", "")
    business_profile_available = bool(business_profile_md)

    return {
        "stock_name": fname2,
        "stock_code": code_display,
        "report_date": f"{date_s} {time_s}（北京时间）",
        "date_s": date_s,
        "time_s": time_s,
        "_ts": ts,
        "overall_score": overall,
        "decision_emoji": dec_emoji,
        "decision": dec_cn,
        "conviction": conv,
        "fundamental_score": fs,
        "fs": fs,
        "growth_score_val": growth_score_val,
        "profit_score_val": profit_score_val,
        "valuation_score_val": valuation_score_val,
        "quality_score_val": quality_score_val,
        "fundamental_status": fs_status,
        "fundamental_summary": fund_summary,
        "business_profile": business_profile_md,
        "business_profile_available": business_profile_available,
        "technical_score": ts_s,
        "technical_status": ts_status,
        "technical_summary": tech_summary,
        "sentiment_score": sent_s,
        "sentiment_status": sent_status,
        "sentiment_summary": sent_summary,
        "news_score": news_s,
        "news_status": news_status,
        "news_summary": news_summary_text_val,
        # 重组/借壳警告
        "restructuring_warning": _build_restructuring_warning(ns),
        "bullish_score": bull_s,
        "bullish_summary": bull_summary,
        "bearish_score": bear_s,
        "bearish_summary": bear_summary,
        "risk_score": rscr,
        "risk_level": rlvl_cn,
        "risk_summary": risk_summary,
        "risk_inputs_degraded_display": risk_inputs_degraded_display,
        "liquidity_note_display": liquidity_note_display,
        "entry_range": tzone,
        "initial_position": tinit,
        "add_position": tadd if tadd != "N/A" else "暂无",
        "max_position": tmax,
        "stop_loss": sl_str,
        "stop_loss_pct": slpct if slpct != "N/A" else "待定",
        "target_1": t1_str,
        "target_2": t2_str,
        "holding_period": tw,
        "core_risks_text": core_risks_text,
        "fundamental_report": fundamental_report_body,
        "technical_report": (
            f"**当前价：** {price}元\n"
            f"**均线：** MA5={ma5} | MA10={ma10} | MA20={ma20} | MA60={ma60} | MA120={ma120}\n"
            f"**MA排列：** {ma_arr} | **MACD信号：** {msig}\n"
            f"**RSI(14)：** {rsi14}（{rsi14_eval}）| **BOLL位置：** {bpos}\n"
            f"技术面评分：{ts_s}/100 - {tech_sum}"
        ),
        "sentiment_report": (
            f"{sentiment_data_line}\n"
            f"{sentiment_temp_line}\n"
            f"情绪面评分：{sent_s}/100 - {sentiment_footer_en}"
        ),
        "news_report": (
            f"**近30天新闻：** {ntotal}条（正面{npos} | 中性{nneu} | 负面{nneg}）\n"
            f"**关键事件：**\n{kevents if kevents else '暂无重大事件'}\n\n"
            f"**内容摘要：**\n{news_body_for_section or '暂无有效摘要。'}\n\n"
            f"新闻面评分：{news_s}/100"
        ),
        "bullish_report": (
            f"**多头评分：** {bull_s}/100 - {bull_sum}\n\n"
            f"**情景分析：**\n"
            f"- 乐观情景：目标价 {bup_p}元（+{bup_pt}%，概率 {bup_pr}%）\n"
            f"- 基准情景：目标价 {bbase_p}元（+{bbase_pt}%，概率 {bbase_pr}%）\n"
            f"- 保守情景：目标价 {bcon_p}元（+{bcon_pt}%，概率 {bcon_pr}%）\n\n"
            f"**催化剂：**\n{catalysts_text}\n\n"
            f"**被低估的正面因素：**\n{bull_u_txt if bull_u_txt else '暂无'}"
        ),
        "bearish_report": (
            f"**空头评分：** {bear_s}/100 - {bear_summary}\n\n"
            f"**情景分析：**\n"
            f"- 下行情景：目标价 {bdn_p}元（{bdn_pt}%，概率 {bdn_pr}%）\n"
            f"- 基准情景：目标价 {bbase2_p}元（{bbase2_pt}%，概率 {bbase2_pr}%）\n"
            f"- 软着陆：目标价 {bsoft_p}元（{bsoft_pt}%，概率 {bsoft_pr}%）\n\n"
            f"**核心风险：**\n{bear_risks if bear_risks else '暂无重大风险'}\n\n"
            f"**风险指标：** 最大回撤={bear_maxdd} | VaR(95%)={bear_var} | CVaR={bear_cvar}"
        ),
        "risk_report": (
            f"**风险等级：** {rlvl_cn} | **风险评分：** {rscr}/100\n"
            f"**波动性：** {rvol} | **流动性风险：** {rliq}\n\n"
            f"**仓位计算：** 上涨+{rup}% / 下跌-{rdown}% | 推荐仓位：{rec} | 最大：{rmax}%\n\n"
            f"**止损计划：**\n"
            f"- 硬止损：低于 {sl_str} → 立即清仓\n"
            f"- 移动止损：从高点回落 {strail}% → 减仓\n"
            f"- 时间止损：持有 {stime} 个交易日 → 重新评估\n\n"
            f"**应急方案：**\n"
            f"- 市场崩盘：{em_mkt}\n"
            f"- 单票崩盘：{em_sgl}\n"
            f"- 流动性危机：{em_liq}"
        ),
        "portfolio_report": (
            f"**最终决策：** {tdec}\n"
            f"**买入区间：** {tzone}\n"
            f"**初始仓位：** {tinit}% | **加仓：** {tadd if tadd != 'N/A' else '暂无'} | **最大：** {tmax}%\n"
            f"**止损：** {sl_str}（{slpct}）\n"
            f"**目标1：** {t1_str}（减半）| **目标2：** {t2_str}（清仓）\n"
            f"**持有期：** {tw} | **复查日期：** {review_dt}\n\n"
            f"**多空博弈：**\n"
            f"- 多头核心逻辑：{bkp}\n"
            f"- 空头核心逻辑：{bekp}\n"
            f"- 最终裁决：{tie}"
        ),
        "daily_monitor": mon["daily_mon"],
        "weekly_monitor": mon["weekly_mon"],
        "monthly_monitor": mon["monthly_mon"],
        "bar_str": bar_str,
        "df_f": df_f,
        "df_t": df_t,
        "df_s": df_s,
        "df_n": df_n,
        "forecast_section": forecast_section,
        "tracking_summary": tracking_summary,
    }
