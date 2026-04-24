"""
公司研究员 - Business Profile Markdown 生成
===========================================
将结构化数据格式化为 Markdown 业务档案。

**主路径**：``reports/<规范化代码>_<公司简称>/business_profile/{代码}_{公司名}.md``，
与该公司研报输出目录一致。
"""

import glob
import os
import re
from typing import Dict, Any, List, Optional

_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_AGENT_DIR, '..', '..'))

from report_generator.helpers import canonical_reports_folder_code


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _format_main_index_table(main_index: Dict[str, Any]) -> str:
    """
    将 fina_mainbz 数据格式化为 Markdown 表格。

    fina_mainbz 字段说明：
    - bz_item: 业务板块名称
    - bz_code: P=产品(有数据), I=行业(仅汇总), D=其他
    - bz_sales: 营业收入（元）
    - bz_profit: 营业利润（元，可能为 NaN）
    - bz_cost: 营业成本（元，可能为 NaN）
    - end_date: 报告期

    占比 = bz_sales / 该期总营收 × 100%
    只展示 bz_code=P（产品）的记录（行业汇总/I记录无细分数据）。
    """
    if not main_index.get("has_data"):
        reason = main_index.get("reason", "无数据")
        return f"_（主营构成数据暂无，{reason}）_"

    items = main_index.get("main_items", [])
    if not items:
        return "_（主营构成数据暂无）_"

    # 取最新报告期
    latest_date = max((str(i.get("end_date", "")) for i in items), default="")
    latest_items = [i for i in items if str(i.get("end_date", "")) == latest_date]

    # 只取产品记录（bz_code=P），排除行业汇总（I）和其它（D）
    product_items = [i for i in latest_items if str(i.get("bz_code", "")) == "P"]
    if not product_items:
        product_items = latest_items

    # 计算总收入（用于算占比）
    total_sales = sum(
        float(i.get("bz_sales") or 0)
        for i in product_items
        if i.get("bz_sales") is not None
    )

    if not product_items:
        return f"_（主营构成数据暂无，当前报告期 {latest_date} 无产品记录）_"

    lines = [
        "| 业务板块 | 收入(亿元) | 收入占比 | 营业利润(亿元) | 备注 |",
        "|---------|-----------|---------|-------------|------|",
    ]

    def safe_yi(val):
        """将元转为亿元，保留2位小数；NaN/None返回'—'"""
        if val is None:
            return "—"
        try:
            v = float(val)
            if str(v) == "nan":
                return "—"
            return f"{v / 1e8:.2f}"
        except (TypeError, ValueError):
            return "—"

    # bz_code 中文映射
    bz_code_map = {
        "P": "产品线",
        "I": "行业",
        "D": "地区",
    }

    for item in product_items[:10]:  # 最多10条
        name = str(item.get("bz_item") or "—").strip()
        bz_sales = float(item.get("bz_sales") or 0)
        bz_profit = item.get("bz_profit")
        bz_code = str(item.get("bz_code", "P"))
        bz_code_cn = bz_code_map.get(bz_code, bz_code)

        sales_yi = bz_sales / 1e8
        rate_pct = (bz_sales / total_sales * 100) if total_sales > 0 else 0

        lines.append(
            f"| {name} | {sales_yi:.2f} | {rate_pct:.1f}% | {safe_yi(bz_profit)} | {bz_code_cn} |"
        )

    lines.append(
        f"\n_数据来源：fina_mainbz | 报告期：{latest_date} | 共 {len(product_items)} 个产品板块_"
    )

    return "\n".join(lines)


def _normalize_ts_code_for_filename(stock_code: str) -> str:
    """将股票代码规范化为目录名格式，如 SZ002602"""
    code = stock_code.strip().upper()
    if code.startswith("SZ") or code.startswith("SH"):
        return code
    # 判断交易所
    if len(code) == 6:
        if code.startswith(("000", "001", "002", "003", "300", "301")):
            return f"SZ{code}"
        elif code.startswith(("600", "601", "603", "605", "688")):
            return f"SH{code}"
        elif code.startswith(("400", "430", "830")):
            return f"SZ{code}"  # 新三板
        elif code.startswith(("8", "4", "9")):
            return f"BJ{code}"  # 北交所
    return code


def _sanitize_stock_name_for_filename(name: str) -> str:
    """公司名用于文件名：去非法字符、空白变下划线、限长。"""
    if not name or not str(name).strip():
        return ""
    s = str(name).strip()
    for ch in r'\/:*?"<>|':
        s = s.replace(ch, "_")
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:48] if s else ""


def _reports_root() -> str:
    return os.path.join(_REPO_ROOT, "reports")


def company_report_folder_path(stock_code: str, display_name: str) -> str:
    """
    与研报一致：``reports/SZ300277_海联讯/``（display_name 为简称，与 Tushare/用户输入一致）。
    """
    key = canonical_reports_folder_code(stock_code)
    disp = (display_name or "").strip() or key
    return os.path.join(_reports_root(), f"{key}_{disp}")


def business_profile_directory(stock_code: str, display_name: str) -> str:
    """``reports/<代码>_<简称>/business_profile/``"""
    return os.path.join(company_report_folder_path(stock_code, display_name), "business_profile")


def preferred_profile_filename(stock_code: str, stock_name: str) -> str:
    """
    主文件名：`SZ002602_世纪华通.md`；无公司名时退化为 `SZ002602.md`。
    """
    norm = _normalize_ts_code_for_filename(stock_code)
    sn = _sanitize_stock_name_for_filename(stock_name)
    if sn:
        return f"{norm}_{sn}.md"
    return f"{norm}.md"


def _collect_profile_candidates_in_reports(stock_code: str, stock_name: str) -> List[str]:
    """在 ``reports/<代码>_*/business_profile/`` 下收集可能匹配的 .md 路径。"""
    key = canonical_reports_folder_code(stock_code)
    norm = _normalize_ts_code_for_filename(stock_code)
    reports_root = _reports_root()
    found: List[str] = []

    for company_dir in glob.glob(os.path.join(reports_root, f"{key}_*")):
        if not os.path.isdir(company_dir):
            continue
        bp_dir = os.path.join(company_dir, "business_profile")
        if not os.path.isdir(bp_dir):
            continue
        if stock_name and str(stock_name).strip():
            fn = preferred_profile_filename(stock_code, stock_name)
            p = os.path.join(bp_dir, fn)
            if os.path.isfile(p):
                found.append(p)
        leg = os.path.join(bp_dir, f"{norm}.md")
        if os.path.isfile(leg):
            found.append(leg)
        for p in glob.glob(os.path.join(bp_dir, f"{norm}_*.md")):
            if os.path.isfile(p):
                found.append(p)

    return found


def find_existing_profile_path(stock_code: str, stock_name: str = "") -> Optional[str]:
    """
    查找已存在的档案路径（用于复用或读取）。

    顺序：
    1. ``reports/<代码>_<简称>/business_profile/`` 下匹配文件（优先与 stock_name 一致的文件名）；
    2. 同目录下任意 ``代码_*.md`` / ``代码.md``（多匹配时取最近修改）。
    """
    rep = _collect_profile_candidates_in_reports(stock_code, stock_name)
    if rep:
        return max(set(rep), key=os.path.getmtime)

    return None


def build_business_profile_md(
    stock_code: str,
    stock_name: str,
    basic_info: Dict[str, Any],
    main_index: Dict[str, Any],
    research_time: str,
    business_confidence: int = 70,
    research_notes: str = "",
    # 以下字段由LLM填充
    main_business: str = "",
    products: List[Dict[str, str]] = None,
    business_model: str = "",
    industry_position: str = "",
    moat: str = "",
    key_customers: str = "",
    risks: List[Dict[str, str]] = None,
    catalysts_positive: List[Dict[str, str]] = None,
    catalysts_negative: List[Dict[str, str]] = None,
) -> str:
    """
    生成完整的 Business Profile Markdown 文档。

    Returns:
        Markdown 格式的公司业务档案字符串
    """
    if products is None:
        products = []
    if risks is None:
        risks = []
    if catalysts_positive is None:
        catalysts_positive = []
    if catalysts_negative is None:
        catalysts_negative = []

    industry = basic_info.get("industry", "—")
    market = basic_info.get("market", "—")
    list_date = basic_info.get("list_date", "—")

    lines: List[str] = []

    # Header
    lines.append(f"# 公司业务档案：{stock_name} ({_normalize_ts_code_for_filename(stock_code)})")
    lines.append(f"> 研究时间：{research_time} | 研究置信度：{business_confidence}/100")
    lines.append("")

    # 一、核心业务一句话
    lines.append("## 一、核心业务一句话描述")
    lines.append("")
    lines.append(main_business or "_（待研究填写）_")
    lines.append("")

    # 二、主营构成
    lines.append("## 二、主营构成（最新年度）")
    lines.append("")
    lines.append(_format_main_index_table(main_index))
    lines.append("")

    # 三、主要产品与服务
    lines.append("## 三、主要产品与服务")
    lines.append("")
    if products:
        lines.append("### 核心产品")
        for p in products:
            name = p.get("name", "—")
            desc = p.get("description", "—")
            lines.append(f"- **{name}**：{desc}")
        lines.append("")
    else:
        lines.append("_（待研究填写）_")
        lines.append("")

    # 四、盈利模式
    lines.append("## 四、盈利模式")
    lines.append("")
    lines.append(business_model or "_（待研究填写）_")
    lines.append("")

    # 五、行业定位与竞争格局
    lines.append("## 五、行业定位与竞争格局")
    lines.append("")
    lines.append(f"**行业：** {industry} | **上市板块：** {market} | **上市日期：** {list_date}")
    lines.append("")
    lines.append(industry_position or "_（待研究填写）_")
    lines.append("")
    if moat:
        lines.append("### 护城河")
        lines.append("")
        lines.append(moat)
        lines.append("")

    # 六、关键客户/渠道
    if key_customers:
        lines.append("## 六、关键客户/渠道")
        lines.append("")
        lines.append(key_customers)
        lines.append("")

    # 七、业务风险
    lines.append("## 七、业务风险清单")
    lines.append("")
    if risks:
        lines.append("| 风险类型 | 具体风险 | 影响程度 | 触发条件 |")
        lines.append("|---------|---------|---------|---------|")
        for r in risks:
            risk_type = r.get("type", "—")
            risk_desc = r.get("description", "—")
            impact = r.get("impact", "—")
            trigger = r.get("trigger", "—")
            lines.append(f"| {risk_type} | {risk_desc} | {impact} | {trigger} |")
        lines.append("")
    else:
        lines.append("_（待研究填写）_")
        lines.append("")

    # 八、潜在利好催化
    lines.append("## 八、潜在利好催化")
    lines.append("")
    if catalysts_positive:
        lines.append("| 事件类型 | 触发条件 | 预期影响 | 逻辑链 |")
        lines.append("|---------|---------|---------|-------|")
        for c in catalysts_positive:
            event = c.get("event", "—")
            trigger = c.get("trigger", "—")
            impact = c.get("impact", "—")
            logic = c.get("logic", "—")
            lines.append(f"| {event} | {trigger} | {impact} | {logic} |")
        lines.append("")
    else:
        lines.append("_（待研究填写）_")
        lines.append("")

    # 九、潜在利空催化
    lines.append("## 九、潜在利空催化")
    lines.append("")
    if catalysts_negative:
        lines.append("| 事件类型 | 触发条件 | 潜在损失 | 逻辑链 |")
        lines.append("|---------|---------|---------|-------|")
        for c in catalysts_negative:
            event = c.get("event", "—")
            trigger = c.get("trigger", "—")
            loss = c.get("loss", "—")
            logic = c.get("logic", "—")
            lines.append(f"| {event} | {trigger} | {loss} | {logic} |")
        lines.append("")
    else:
        lines.append("_（待研究填写）_")
        lines.append("")

    # 十、研究备注
    if research_notes:
        lines.append("## 十、研究备注")
        lines.append("")
        lines.append(research_notes)
        lines.append("")

    lines.append("---")
    lines.append(f"_本档案由公司研究员 Agent 自动生成 | 如有疑问请人工核实_")

    return "\n".join(lines)


def save_business_profile(profile_md: str, stock_code: str, stock_name: str = "") -> str:
    """
    将 Business Profile Markdown 保存到
    ``reports/<代码>_<简称>/business_profile/{规范化代码}_{公司名}.md``。

    会创建 ``reports/<代码>_<简称>/`` 与 ``business_profile`` 子目录（与该公司研报目录一致）。

    Returns:
        保存的文件路径
    """
    disp = (stock_name or "").strip() or canonical_reports_folder_code(stock_code)
    bp_dir = business_profile_directory(stock_code, disp)
    _ensure_dir(bp_dir)
    filename = preferred_profile_filename(stock_code, stock_name)
    filepath = os.path.join(bp_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(profile_md)

    return filepath


def load_business_profile(stock_code: str, stock_name: str = "") -> Optional[str]:
    """
    读取已有的 Business Profile（见 find_existing_profile_path 查找顺序）。

    Returns:
        Markdown 内容，如果没有则返回 None
    """
    path = find_existing_profile_path(stock_code, stock_name or "")
    if not path:
        return None

    with open(path, "r", encoding="utf-8") as f:
        return f.read()
