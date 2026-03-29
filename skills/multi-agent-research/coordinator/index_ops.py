"""
reports/index.md 分组索引的读取与追加。
"""

import logging
import os
import re
from typing import Dict

from report_generator.helpers import (
    canonical_reports_folder_code,
    plain_code_for_stock_info_lookup,
)
from report_generator.time_utils import now_shanghai

from coordinator.paths import COORD_DIR

_logger = logging.getLogger(__name__)

_REL_REPORT_PATH = re.compile(r"/reports/([^/]+)/reports/([^/]+\.md)$", re.IGNORECASE)


def _relative_path_for_index(report_path: str, stock_code: str) -> str:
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
    canon = canonical_reports_folder_code(stock_code)
    plain = plain_code_for_stock_info_lookup(stock_code)
    return {x for x in (stock_code, canon, plain) if x}


def _is_markdown_table_separator_line(line: str) -> bool:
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
    code_canon = canonical_reports_folder_code(stock_code)
    variants = _index_section_variants(stock_code)
    lines = content.split("\n")
    section_start = None
    for i, line in enumerate(lines):
        if line.startswith("## ") and any(f"（{v}）" in line for v in variants):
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
    index_path = os.path.join(COORD_DIR, "reports", "index.md")

    bull_s = bull.get("bullish_score", 50) if bull else 50
    bear_s = bear.get("bearish_score", 50) if bear else 50

    overall = round(bull_s * 0.6 + (100 - bear_s) * 0.4, 1)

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
