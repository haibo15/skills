#!/usr/bin/env python3
"""
Wiki Lint 健康检查脚本
检查：研报过时、孤儿概念页、持仓缺口、不完整研报
每月1号由 cron 自动运行，结果写入 temp/wiki_lint_report.txt
"""
import os
import sys
import re
from datetime import datetime, timedelta
from pathlib import Path

# Windows console encoding fix
if sys.platform == "win32":
    os.system("chcp 65001 > nul 2>&1")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


REPORTS_ROOT = Path(r"D:\openclaw_workspace\skills\multi-agent-research\reports")
WIKI_PAGES = Path(r"D:\openclaw_workspace\wiki\pages")
PORTFOLIO_PATH = Path(r"D:\openclaw_workspace\portfolio.md")
REPORT_OUT = Path(r"D:\openclaw_workspace\temp\wiki_lint_report.txt")

TODAY = datetime.now()
THREE_MONTHS_AGO = TODAY - timedelta(days=90)


def get_portfolio_codes():
    content = PORTFOLIO_PATH.read_text(encoding="utf-8")
    return re.findall(r"(\d{6})", content)


def code_to_prefix(code):
    """纯代码转目录前缀（需要确定交易所）"""
    # A股按交易所前缀
    if code.startswith(('000', '001', '002', '003', '300', '301')):
        return 'SZ' + code
    elif code.startswith(('600', '601', '603', '605', '688', '689')):
        return 'SH' + code
    else:
        return code


def get_report_companies():
    """
    快速获取研报公司列表。
    返回：dict {纯代码: {"prefix": ..., "name": ..., "has_profile": bool, "mtime": float}}
    只 stat business_profile 文件，不读内容。
    """
    companies = {}
    if not REPORTS_ROOT.exists():
        return companies
    for d in REPORTS_ROOT.iterdir():
        if not d.is_dir() or d.name.startswith("-"):
            continue
        m = re.match(r"^([A-Z]{2}\d{6})_(.+)$", d.name)
        if not m:
            continue
        prefix, name = m.group(1), m.group(2)
        pure_code = prefix[2:]  # 去掉交易所前缀
        profile_path = d / "business_profile" / f"{d.name}.md"
        has_profile = profile_path.exists()
        mtime = profile_path.stat().st_mtime if has_profile else None
        companies[pure_code] = {"prefix": prefix, "name": name, "has_profile": has_profile, "mtime": mtime}
    return companies


def get_concept_pages():
    """获取 wiki/pages/concepts/ 下的所有 .md 页面"""
    pages = []
    if not WIKI_PAGES.exists():
        return pages
    concepts_dir = WIKI_PAGES / "concepts"
    if not concepts_dir.exists():
        return pages
    for f in concepts_dir.rglob("*.md"):
        pages.append({"path": f, "name": f.stem, "rel": str(f.relative_to(WIKI_PAGES))})
    return pages


def extract_wiki_links(content):
    return re.findall(r"\[\[([^\]]+)\]\]", content)


def check_stale_reports(companies):
    """文件 mtime 超过3个月的研报"""
    results = []
    for code, info in companies.items():
        if not info["has_profile"] or not info["mtime"]:
            continue
        file_date = datetime.fromtimestamp(info["mtime"])
        if file_date < THREE_MONTHS_AGO:
            results.append({
                "code": code,
                "name": info["name"],
                "file_date": file_date.strftime("%Y-%m-%d"),
                "days_ago": (TODAY - file_date).days
            })
    return results


def check_orphan_concepts(pages):
    """概念页但没有被任何页面引用"""
    # 收集所有页面的出链
    all_link_targets = set()
    wiki_root = Path(r"D:\openclaw_workspace\wiki")
    for f in wiki_root.rglob("*.md"):
        try:
            content = f.read_text(encoding="utf-8")
        except:
            continue
        for link in extract_wiki_links(content):
            all_link_targets.add(link)

    orphans = []
    for p in pages:
        name = p["name"]
        # 判断是否被引用：链接名 / 标题 任一匹配
        if not any(name in t or t in name for t in all_link_targets):
            orphans.append({"page": p["rel"], "name": name})
    return orphans


def check_portfolio_gaps(companies, portfolio_codes):
    """持仓但没有研报"""
    gaps = []
    for code in portfolio_codes:
        if code not in companies:
            gaps.append({"code": code, "reason": "持仓但无研报"})
    return gaps


def check_incomplete(companies):
    """有目录但无 business_profile"""
    return [
        {"code": code, "name": info["name"], "reason": "有目录但无研报"}
        for code, info in companies.items()
        if not info["has_profile"]
    ]


def main():
    print("=== Wiki Lint 健康检查 ===")
    print(f"检查时间：{TODAY.strftime('%Y-%m-%d %H:%M')}")
    print()

    portfolio_codes = get_portfolio_codes()
    companies = get_report_companies()
    concept_pages = get_concept_pages()

    print(f"研报公司数：{len(companies)}")
    print(f"持仓股票数：{len(portfolio_codes)}")
    print(f"概念页数：{len(concept_pages)}")
    print()

    print("[1/4] 研报过时检查...")
    stale_reports = check_stale_reports(companies)
    print(f"       {len(stale_reports)} 个研报超过3个月未更新")

    print("[2/4] 孤儿概念页检查...")
    orphan_pages = check_orphan_concepts(concept_pages)
    print(f"       {len(orphan_pages)} 个孤儿概念页")

    print("[3/4] 持仓缺口检查...")
    report_gaps = check_portfolio_gaps(companies, portfolio_codes)
    print(f"       {len(report_gaps)} 个持仓缺口")

    print("[4/4] 不完整研报检查...")
    incomplete = check_incomplete(companies)
    print(f"       {len(incomplete)} 个不完整研报")

    # 生成报告
    lines = []
    lines.append("=" * 60)
    lines.append("Wiki Lint 健康检查报告")
    lines.append(f"检查时间：{TODAY.strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"研报公司数：{len(companies)} | 持仓股票数：{len(portfolio_codes)}")
    lines.append(f"概念页数：{len(concept_pages)}")
    lines.append("=" * 60)

    lines.append(f"\n## 研报过时检查（文件修改时间超过3个月）共 {len(stale_reports)} 项")
    if stale_reports:
        lines.append("| 代码 | 公司 | 文件日期 | 距今天数 |")
        lines.append("|------|------|----------|----------|")
        for s in sorted(stale_reports, key=lambda x: x["days_ago"], reverse=True):
            lines.append(f"| {s['code']} | {s['name']} | {s['file_date']} | {s['days_ago']}天 |")
    else:
        lines.append("[OK] 暂无过时研报")

    lines.append(f"\n## 孤儿概念页检查（concepts/ 下未被引用的页面）共 {len(orphan_pages)} 项")
    if orphan_pages:
        lines.append("| 页面 |")
        lines.append("|------|")
        for o in orphan_pages:
            lines.append(f"| {o['page']} |")
    else:
        lines.append("[OK] 暂无孤儿概念页")

    lines.append(f"\n## 研报缺口检查（持仓但无研报）共 {len(report_gaps)} 项")
    if report_gaps:
        lines.append("| 代码 | 建议 |")
        lines.append("|------|------|")
        for g in report_gaps:
            lines.append(f"| {g['code']} | {g['reason']} |")
    else:
        lines.append("[OK] 暂无研报缺口")

    lines.append(f"\n## 不完整研报检查（有目录但无 business_profile）共 {len(incomplete)} 项")
    if incomplete:
        lines.append("| 代码 | 公司 | 建议 |")
        lines.append("|------|------|------|")
        for i in incomplete:
            lines.append(f"| {i['code']} | {i['name']} | {i['reason']} |")
    else:
        lines.append("[OK] 暂无不完整研报")

    lines.append("\n" + "=" * 60)
    lines.append("检查完成")
    lines.append("=" * 60)

    report = "\n".join(lines)
    print("\n" + report)

    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(report, encoding="utf-8")
    print(f"\n报告已保存到：{REPORT_OUT}")


if __name__ == "__main__":
    main()
