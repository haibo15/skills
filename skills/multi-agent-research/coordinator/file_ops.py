"""
Coordinator - 文件操作模块
=============================
提供股票解析、JSON加载、报告保存、索引更新等文件操作。

更新 (2026-03-20):
- 从 coordinator.py 拆分出来
- 职责：parse_stock_input / _load_json / update_index / save_report
"""

import os
import sys
import json
import re
import logging

# 嵌套研报路径：.../reports/<代码>_<名称>/reports/<文件>.md
_REL_REPORT_PATH = re.compile(r"/reports/([^/]+)/reports/([^/]+\.md)$", re.IGNORECASE)
from typing import Dict, Tuple

from report_generator.time_utils import now_shanghai
from report_generator.helpers import (
    canonical_reports_folder_code,
    plain_code_for_stock_info_lookup,
)

# 路径
_COORD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _COORD_DIR)

# 导入研报生成器
try:
    from report_generator.generator import generate as gen_report
    _GEN_AVAILABLE = True
except ImportError:
    _GEN_AVAILABLE = False

_logger = logging.getLogger(__name__)

# ============================================================================
# 股票信息映射
# ============================================================================

# ============================================================================
# 股票信息映射（硬编码优先股票，备选从 stock_list_*.json 动态加载）
# ============================================================================

# 基础目录
_REPORTS_BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reports')

def _load_stock_list_cache():
    cache = {}
    if not os.path.exists(_REPORTS_BASE):
        return cache
    try:
        for fn in os.listdir(_REPORTS_BASE):
            if fn.startswith('stock_list_') and fn.endswith('.json'):
                path = os.path.join(_REPORTS_BASE, fn)
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                for item in data:
                    code = item.get('code', '')
                    name = item.get('name', '')
                    if code and name:
                        cache[code] = name
    except Exception:
        pass
    return cache

_stock_list_cache = None

def _get_stock_name_from_list(code):
    global _stock_list_cache
    if _stock_list_cache is None:
        _stock_list_cache = _load_stock_list_cache()
    name = _stock_list_cache.get(code, '')
    if name:
        return name
    for prefix in ('SH', 'SZ'):
        if code.startswith(prefix):
            name = _stock_list_cache.get(code[len(prefix):], '')
            if name:
                return name

# ============================================================================
# 股票信息映射（从 stock_list_*.json 动态加载）
# ============================================================================

_REPORTS_BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")

def _load_stock_list_cache():
    cache = {}
    if not os.path.exists(_REPORTS_BASE):
        return cache
    try:
        for fn in os.listdir(_REPORTS_BASE):
            if fn.startswith("stock_list_") and fn.endswith(".json"):
                path = os.path.join(_REPORTS_BASE, fn)
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data:
                    code = item.get("code", "")
                    name = item.get("name", "")
                    ts_code = item.get("ts_code", "")
                    if code and name:
                        cache[code] = {"name": name, "ts_code": ts_code}
    except Exception:
        pass
    return cache

_stock_list_cache = None

def _get_stock_info_from_list(code):
    global _stock_list_cache
    if _stock_list_cache is None:
        _stock_list_cache = _load_stock_list_cache()
    # Try direct match
    info = _stock_list_cache.get(code, {})
    if info:
        return info
    # Try without SH/SZ prefix
    for prefix in ("SH", "SZ"):
        if code.startswith(prefix):
            info = _stock_list_cache.get(code[len(prefix):], {})
            if info:
                return info
    return {}

def _get_stock_name_from_list(code):
    info = _get_stock_info_from_list(code)
    return info.get("name", "")

STOCK_INFO = {}  # 保留空字典，兼容现有代码

def parse_stock_input(user_input: str) -> Tuple[str, str]:
    """解析用户输入，提取股票代码和名称"""
    user_input = user_input.strip()

    # 格式: "贵州茅台(600519)"
    m = re.search(r'\(([^)]+)\)', user_input)
    if m:
        code = m.group(1).strip()
        name = user_input.replace(f"({m.group(1)})", "").strip()
        return code, name

    # 格式: "腾讯控股 0700.HK"
    parts = user_input.split()
    if len(parts) >= 2:
        return parts[-1].strip(), ' '.join(parts[:-1]).strip()

    # 从 stock_list 动态查找
    code = user_input.strip()
    name = _get_stock_name_from_list(code)
    if name:
        return code, name
    # 尝试纯数字 code
    return code, code


def _resolve_display_name(stock_code: str, stock_name: str, phase1: Dict) -> str:
    """索引与文件夹用中文名：优先 Tushare basic_info.name。"""
    bi = (
        phase1.get("fundamental", {}).get("data", {}).get("basic_info", {})
        if phase1
        else {}
    )
    if bi.get("name"):
        return str(bi["name"]).strip()
    # 从 stock_list 动态查找
    mapped = _get_stock_name_from_list(stock_code)
    if mapped:
        return mapped
    if stock_name and str(stock_name).strip() != str(stock_code).strip():
        return str(stock_name).strip()
    return str(stock_name or stock_code).strip()


def _relative_path_for_index(report_path: str, stock_code: str) -> str:
    """从绝对路径得到写入 index 的相对路径（相对 reports/）。"""
    if not report_path:
        ts_fb = now_shanghai().strftime("%Y%m%d_%H%M")
        return f"{canonical_reports_folder_code(stock_code)}_{ts_fb}.md"
    normalized = report_path.replace("\\", "/")
    m = _REL_REPORT_PATH.search(normalized)
    if m:
        folder, fname = m.group(1), m.group(2)
        return f"{folder}/reports/{fname}"
    return os.path.basename(normalized) or f"{stock_code}.md"


def _index_section_variants(stock_code: str) -> set:
    """匹配 index 里「（代码）」的旧写法（如 002602）与新写法（SZ002602）。"""
    canon = canonical_reports_folder_code(stock_code)
    plain = plain_code_for_stock_info_lookup(stock_code)
    return {x for x in (stock_code, canon, plain) if x}


def _is_markdown_table_separator_line(line: str) -> bool:
    """
    识别 GFM 表格分隔行。旧版索引曾用「| ---------------- | ...」，
    仅用 |------| 会匹配失败，导致重复追加整段分组。
    """
    s = line.strip()
    if not s.startswith("|"):
        return False
    cells = [c.strip() for c in s.split("|") if c.strip() != ""]
    if len(cells) < 2:
        return False
    for c in cells:
        if not all(ch in "-: " for ch in c):
            return False
    return True


def _insert_index_entry(
    content: str,
    stock_code: str,
    display_name: str,
    entry: str,
    stock_header: str,
) -> str:
    """在「（代码）」对应分组下插入一行；按多种代码写法匹配旧标题。无分组则追加新分组。"""
    code_canon = canonical_reports_folder_code(stock_code)
    variants = _index_section_variants(stock_code)
    lines = content.split("\n")
    section_start = None
    for i, line in enumerate(lines):
        if line.startswith("## ") and any(
            f"（{v}）" in line for v in variants
        ):
            section_start = i
            break

    if section_start is None:
        return content.rstrip() + f"\n\n{stock_header}{entry}\n"

    lines[section_start] = f"## {display_name}（{code_canon}）"

    sep_idx = None
    for j in range(section_start + 1, len(lines)):
        line = lines[j]
        if line.startswith("## ") and j > section_start:
            break
        if _is_markdown_table_separator_line(line):
            sep_idx = j
            break

    if sep_idx is None:
        return content.rstrip() + f"\n\n{stock_header}{entry}\n"

    lines.insert(sep_idx + 1, entry)
    return "\n".join(lines)


def _load_json(path: str) -> dict:
    """安全加载 JSON 文件"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


# ============================================================================
# Phase 3: 生成并保存研报
# ============================================================================
def update_index(
    stock_code: str,
    display_name: str,
    report_path: str,
    bull: Dict,
    bear: Dict,
    risk: Dict,
    port: Dict,
):
    """每次研报生成后自动追加到 reports/index.md（分组格式）。display_name 为股票简称（中文）。"""
    index_path = os.path.join(_COORD_DIR, "reports", "index.md")

    # 提取多头/空头分数
    bull_s = bull.get("bullish_score", 50) if bull else 50
    bear_s = bear.get("bearish_score", 50) if bear else 50

    # 综合评分：由多头和空头分数计算（多头权重60%，空头100-空头分数权重40%）
    overall = round(bull_s * 0.6 + (100 - bear_s) * 0.4, 1)

    # 决策：根据多空力量对比
    diff = bull_s - bear_s
    if diff > 15:
        decision = "买入"
    elif diff < -15:
        decision = "减仓"
    else:
        decision = "持有"

    rlvl = "N/A"
    if risk:
        rlvl = risk.get("risk_assessment", {}).get("overall_risk_level", "N/A")

    now = now_shanghai().strftime("%Y-%m-%d %H:%M")
    rel_path = _relative_path_for_index(report_path, stock_code)
    code_canon = canonical_reports_folder_code(stock_code)

    # 「股票名称」列：显示简称，链接指向嵌套 reports 下的 md；代码列与 reports/ 目录一致
    entry = (
        f"| {now} | [{display_name}]({rel_path}) | {code_canon} | **{overall}** | "
        f"{decision} | {bull_s} | {bear_s} | {rlvl} |"
    )

    stock_header = f"## {display_name}（{code_canon}）\n\n"
    stock_header += "| 时间（北京时间） | 股票名称 | 股票代码 | 综合评分 | 决策 | 多头评分 | 空头评分 | 风险等级 |\n"
    stock_header += "|------|---------|---------|---------|------|---------|---------|---------|\n"

    try:
        if not os.path.exists(index_path):
            with open(index_path, "w", encoding="utf-8") as f:
                f.write("# 研报历史索引\n\n")
                f.write("(按股票分组，每组内按时间倒序排列；表中时间为北京时间。)\n\n")
                f.write(stock_header)
                f.write(entry + "\n")
            _logger.info(f"[Phase3] Created grouped index.md: {display_name}")
            return

        with open(index_path, "r", encoding="utf-8") as f:
            content = f.read()

        content = _insert_index_entry(content, stock_code, display_name, entry, stock_header)

        with open(index_path, "w", encoding="utf-8") as f:
            f.write(content)
        _logger.info(f"[Phase3] Index updated (grouped): {display_name}")

    except Exception as e:
        _logger.warning(f"[Phase3] WARN - 索引更新失败: {e}")


def _persist_fundamental_archive(phase1: Dict, stock_code: str, display_name: str) -> None:
    """基本面采集结果 → financials/、metrics/、meta.json（与 StockArchive 一致）。"""
    fund = phase1.get("fundamental") if phase1 else None
    if not fund or not fund.get("success"):
        return
    try:
        from agents.fundamental_analyst.key_metrics import calculate_key_metrics
        from agents.fundamental_analyst.financial_score import calculate_financial_score
        from report_generator.archive import StockArchive

        metrics = calculate_key_metrics(fund)
        scores = calculate_financial_score(metrics)
        metrics["financial_score"] = scores["total"]
        metrics["financial_score_breakdown"] = {
            "growth": scores["growth_score"],
            "profitability": scores["profitability_score"],
            "valuation": scores["valuation_score"],
            "quality": scores.get("quality_score"),
        }
        income = fund.get("data", {}).get("income") or []
        bi = fund.get("data", {}).get("basic_info") or {}
        fina = fund.get("data", {}).get("financial_indicators") or []
        arch = StockArchive(stock_code, display_name)
        arch.save_quarterly_data(income, metrics, bi, fina_list=fina)
    except Exception as e:
        _logger.warning(f"[Phase3] WARN - 财务存档失败: {e}")


# ============================================================================
# Manifest 同步（与 reports/batch_manifest_*.json 统一结构一致）
# ============================================================================
# 每条 stocks[code] 固定字段顺序：status, name, stock_name, market, ts_code,
# attempts, last_attempt, error, report_path, profile_complete
# 根对象：stocks, completed, pending, failed, total, last_updated


def _manifest_pure_code(stock_code: str) -> str:
    """去掉 SH/SZ/BJ 前缀，得到六位数字代码（勿用 lstrip('SH')，会按字符集误剥）。"""
    s = str(stock_code).strip().upper()
    for p in ("SH", "SZ", "BJ"):
        if s.startswith(p):
            return s[len(p) :]
    return s


def _manifest_market_for_pure_code(pure_code: str) -> str:
    """根据纯数字代码判断所属板块（与 batch_runner 拆分 manifest 一致）。"""
    if not pure_code:
        return "沪市主板"
    if pure_code.startswith("688"):
        return "科创板"
    if pure_code.startswith("300"):
        return "创业板"
    if pure_code.startswith("92"):
        return "北交所"
    if pure_code.startswith(("600", "601", "603", "605", "689")):
        return "沪市主板"
    if pure_code.startswith(("000", "001", "002", "003", "301", "302")):
        return "深市主板"
    if pure_code.startswith("0"):
        return "深市主板"
    if pure_code.startswith("3"):
        return "深市主板"
    if pure_code.startswith("6"):
        return "沪市主板"
    return "深市主板"


def _manifest_ts_code(pure_code: str, market: str) -> str:
    if market in ("沪市主板", "科创板"):
        return f"{pure_code}.SH"
    if market == "北交所":
        return f"{pure_code}.BJ"
    return f"{pure_code}.SZ"


def _manifest_win_report_path(path: str) -> str:
    """与磁盘上 batch_manifest 中 report_path 风格一致（绝对路径 + 反斜杠）。"""
    if not path:
        return ""
    try:
        return os.path.abspath(path).replace("/", "\\")
    except Exception:
        return path or ""


def _recount_manifest_root(data: dict) -> None:
    st = data.get("stocks") or {}
    data["completed"] = sum(1 for v in st.values() if v.get("status") == "completed")
    data["pending"] = sum(1 for v in st.values() if v.get("status") == "pending")
    data["failed"] = sum(1 for v in st.values() if v.get("status") == "failed")
    data["total"] = len(st)
    data["last_updated"] = now_shanghai().strftime("%Y-%m-%d %H:%M:%S")


def update_manifest_for_stock(
    stock_code: str,
    profile_complete: bool = True,
    report_path: str = None,
    error: str = "",
    completed: bool = True,
    stock_name: str = None,
) -> None:
    """
    研报生成后，更新对应市场的 batch_manifest_*.json 中该股票的台账行。

    写入结构与本技能 `normalize_batch_manifests.py` 统一后的 schema 一致；
    顶层 completed/pending/failed/total 由全表重算，避免增量加减漂移。

    参数:
        stock_code:       股票代码（如 "600519"、"SZ300750"、"BJ920964"）
        profile_complete: 业务档案是否完整
        report_path:      研报 .md 绝对或相对路径（成功时建议传入）
        error:            失败时的错误摘要（会截断到 500 字符）
        completed:        True → status=completed；False → status=failed
        stock_name:       可选；传入时用其同时填充 name / stock_name（便于与 index 简称一致）
    """
    pure_code = _manifest_pure_code(stock_code)
    market = _manifest_market_for_pure_code(pure_code)

    manifest_map = {
        "沪市主板": os.path.join(_COORD_DIR, "reports", "batch_manifest_沪市主板.json"),
        "深市主板": os.path.join(_COORD_DIR, "reports", "batch_manifest_深市主板.json"),
        "科创板": os.path.join(_COORD_DIR, "reports", "batch_manifest_科创板.json"),
        "创业板": os.path.join(_COORD_DIR, "reports", "batch_manifest_创业板.json"),
        "北交所": os.path.join(_COORD_DIR, "reports", "batch_manifest_北交所.json"),
    }

    manifest_path = manifest_map.get(market)
    if not manifest_path or not os.path.exists(manifest_path):
        _logger.debug(f"[Manifest] 无对应 manifest 文件: {market}")
        return

    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        _logger.warning(f"[Manifest] 加载失败 {manifest_path}: {e}")
        return

    stocks = data.get("stocks") or {}
    if pure_code not in stocks:
        _logger.debug(f"[Manifest] 股票 {pure_code} 不在 manifest 中，跳过")
        return

    old = stocks[pure_code]
    display = (
        (stock_name or "").strip()
        or old.get("stock_name")
        or old.get("name")
        or _get_stock_name_from_list(pure_code)
        or pure_code
    )
    ts_code = old.get("ts_code") or _manifest_ts_code(pure_code, market)
    attempts = int(old.get("attempts") or 0) + 1
    last_attempt = now_shanghai().strftime("%Y-%m-%d %H:%M:%S")

    if completed:
        status = "completed"
        err = ""
        prof = bool(profile_complete)
        rp = (
            _manifest_win_report_path(report_path)
            if report_path
            else (old.get("report_path") or "")
        )
    else:
        status = "failed"
        prof = bool(old.get("profile_complete", False))
        rp = _manifest_win_report_path(report_path) if report_path else (old.get("report_path") or "")
        err = (error or old.get("error") or "")[:500]

    new_entry = {
        "status": status,
        "name": display,
        "stock_name": display,
        "market": market,
        "ts_code": ts_code,
        "attempts": attempts,
        "last_attempt": last_attempt,
        "error": err,
        "report_path": rp,
        "profile_complete": prof,
    }
    stocks[pure_code] = new_entry
    data["stocks"] = stocks
    _recount_manifest_root(data)

    try:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        _logger.info(f"[Manifest] 已同步: {pure_code} → {market} (status={status})")
    except Exception as e:
        _logger.warning(f"[Manifest] 写入失败 {manifest_path}: {e}")


def save_report(stock_code: str, stock_name: str,
                phase1: Dict, bull: Dict, bear: Dict,
                risk: Dict, port: Dict,
                phase0: Dict = None) -> Tuple[str, str]:
    """调用 generator 生成研报并保存"""

    reports_dir = os.path.join(_COORD_DIR, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    ts = now_shanghai().strftime("%Y%m%d_%H%M")

    display_name = _resolve_display_name(stock_code, stock_name, phase1)
    _persist_fundamental_archive(phase1, stock_code, display_name)

    # 优先用专业的 generator
    # 注意：gen_report 成功写入后必须与 update_index 解耦 —— 若索引更新抛错而落入外层 except，
    # 会再执行 fallback，同一次运行生成两份研报（历史 BUG）。
    if _GEN_AVAILABLE:
        try:
            md, path = gen_report(
                stock_code=stock_code,
                stock_name=display_name,
                fund=phase1.get("fundamental"),
                tech=phase1.get("technical"),
                sent=phase1.get("sentiment"),
                news=phase1.get("news"),
                bull=bull,
                bear=bear,
                risk=risk,
                port=port,
                phase0=phase0,
            )
        except Exception as e:
            _logger.warning(f"[Phase3] WARN - 研报生成器异常，降级处理: {e}")
        else:
            if path:
                _logger.info(f"[Phase3] OK - 研报已保存: {path}")
                try:
                    update_index(stock_code, display_name, path, bull, bear, risk, port)
                    # 同步更新 manifest
                    update_manifest_for_stock(
                        stock_code=stock_code,
                        profile_complete=True,
                        report_path=path,
                        stock_name=display_name,
                    )
                except Exception as e:
                    _logger.warning(f"[Phase3] WARN - 索引/Manifest 更新失败（研报已落盘，不降级重复生成）: {e}")
                return md, path

    # Fallback: 简单文本报告（仅当 gen_report 抛错或未写出 path 时）
    return _save_report_fallback(
        stock_code, stock_name, phase1, bull, bear, risk, port, reports_dir, ts, phase0
    )


def _save_report_fallback(stock_code: str, stock_name: str,
                          phase1: Dict, bull: Dict, bear: Dict,
                          risk: Dict, port: Dict,
                          reports_dir: str, ts: str,
                          phase0: Dict = None) -> Tuple[str, str]:
    """降级研报生成（generator 不可用时）"""
    resolved_name = _resolve_display_name(stock_code, stock_name, phase1)
    key = canonical_reports_folder_code(stock_code)
    fname = f"{key}_{ts}.md"
    # 保存到股票专属文件夹（与 generate 保持一致）
    stock_folder = os.path.join(reports_dir, f"{key}_{resolved_name}")
    os.makedirs(stock_folder, exist_ok=True)
    out = os.path.join(stock_folder, "reports")
    os.makedirs(out, exist_ok=True)
    fpath = os.path.join(out, fname)

    fund = phase1.get("fundamental", {})
    tech = phase1.get("technical", {})
    price = "N/A"
    if tech.get("success"):
        price = str(tech.get("data", {}).get("current_price", "N/A"))

    bull_s = bull.get("bullish_score", 50) if bull else 50
    bear_s = bear.get("bearish_score", 50) if bear else 50
    sent_t = phase1.get("sentiment", {}).get("sentiment_temperature", 50)
    fs = 50
    if fund.get("success"):
        pe = fund.get("data", {}).get("basic_info", {}).get("pe", 50)
        try:
            fs = max(0, min(100, 50 + (20 - min(pe, 50)) * 0.4))
        except Exception:
            pass

    overall = round(fs*0.25 + 50*0.20 + sent_t*0.15 + 50*0.15 + bull_s*0.125 + (100-bear_s)*0.125, 1)

    md = f"""# Multi-Agent Research Report: {resolved_name} ({stock_code})

Generated: {now_shanghai().strftime('%Y-%m-%d %H:%M')} (北京时间)
Framework: Multi-Agent Research v1.0 (Phase 1+2+3)

---

## Core Decision

| Metric | Value |
|--------|-------|
| **Composite Score** | **{overall}/100** |
| Bullish Score | {bull_s} |
| Bearish Score | {bear_s} |
| Sentiment | {sent_t} |
| Current Price | {price} |

---

## Phase 1 Data

**Fundamental:** {'OK' if fund.get('success') else 'FAIL'}
**Technical:**  {'OK' if tech.get('success') else 'FAIL'}

## Phase 2 Data

**Bullish Researcher:** {'OK' if bull else 'N/A'}
**Bearish Researcher:** {'OK' if bear else 'N/A'}
**Risk Manager:**       {'OK' if risk else 'N/A'}
**Portfolio Manager:**   {'OK' if port else 'N/A'}

---

*Auto-generated by Multi-Agent Research Framework*
"""

    try:
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(md)
        _logger.info(f"[Phase3] OK - Fallback研报已保存: {fpath}")
    except Exception as e:
        _logger.error(f"[Phase3] ERROR - 研报保存失败: {e}")
        fpath = None

    if fpath:
        try:
            update_index(stock_code, resolved_name, fpath, bull, bear, risk, port)
            update_manifest_for_stock(
                stock_code=stock_code,
                profile_complete=True,
                report_path=fpath,
                stock_name=resolved_name,
            )
        except Exception as e:
            _logger.warning(f"[Phase3] WARN - Fallback 后索引/Manifest 更新失败: {e}")

    return md, fpath if fpath else ""
