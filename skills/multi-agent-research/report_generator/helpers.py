"""
报告生成器 - 辅助工具模块
===========================
提供模板填充、格式化、安全取值等工具函数。

更新 (2026-03-20):
- 从 generator.py 拆分出来
- 职责：工具函数（safe/bar/fmt_*/eval_*/_decision_*/_load_template/_fill_template）
"""

import os
import re
from typing import Dict, Any


def canonical_reports_folder_code(stock_code: str) -> str:
    """
    reports/<代码>_<名称>/ 目录名中的代码段。
    A 股统一为雪球风格：SH600519、SZ002602（与资讯/公告脚本一致）。
    北交所 92xxxx：BJ920964（与 batch_manifest_北交所、sync_manifests_from_disk 一致）。
    港股：HK09868（小鹏汽车）、HK00700（腾讯）等，5位码加 HK 前缀。
    美股：保留 xxx.US；无法识别的代码原样返回（如 TSLA）。
    """
    if stock_code is None:
        return ""
    raw = str(stock_code).strip()
    if not raw:
        return ""
    c = raw.upper()
    if re.match(r"^(SH|SZ|BJ)\d{6}$", c):
        return _normalize_bj_folder_code(c)
    if re.search(r"\.(HK|US)$", c):
        return c
    c = re.sub(r"\.(SH|SZ|BJ)$", "", c, flags=re.I)
    if re.match(r"^(SH|SZ|BJ)\d{6}$", c):
        return _normalize_bj_folder_code(c)
    digits = re.sub(r"\D", "", c)
    if len(digits) == 6 and digits.isdigit():
        if digits.startswith("92"):
            return "BJ" + digits
        if digits.startswith("6") or digits.startswith("9"):
            return "SH" + digits
        return "SZ" + digits
    # 港股 5 位码 → HK 前缀
    if len(digits) == 5 and digits.isdigit():
        return "HK" + digits
    return c


def _normalize_bj_folder_code(c: str) -> str:
    """SH920964（旧误用）→ BJ920964；其余 SH/SZ/BJ 六位原样返回。"""
    m = re.match(r"^SH(92\d{4})$", c)
    if m:
        return "BJ" + m.group(1)
    return c


def plain_code_for_stock_info_lookup(stock_code: str) -> str:
    """用于 stock_list 查找的 A 股 6 位纯数字键。"""
    k = canonical_reports_folder_code(stock_code)
    m = re.match(r"^(SH|SZ|BJ)(\d{6})$", k)
    if m:
        return m.group(2)
    return k


def safe(data, default="N/A"):
    """安全取值：None/空/NaN → default"""
    if data is None: return default
    if isinstance(data, (int, float)) and str(data) not in ("nan", "None", ""): return data
    if isinstance(data, str) and data.strip(): return data
    return default


def truncate_plain_text(text: Any, max_chars: int, suffix: str = "…") -> str:
    """
    压缩空白后截断，用于研报「综合决策」一行与「新闻分析」章节，避免雪球/联网长文撑爆表格。
    """
    if text is None:
        return ""
    s = str(text).strip()
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s)
    if len(s) <= max_chars:
        return s
    if max_chars <= len(suffix):
        return suffix[:max_chars]
    return s[: max_chars - len(suffix)].rstrip() + suffix


def build_news_table_summary(
    ntotal: Any,
    npos: Any,
    nneu: Any,
    nneg: Any,
    news_s: Any,
    raw_long: Any,
    *,
    max_snippet: int = 140,
) -> str:
    """
    综合决策表里「新闻面 | 核心结论」：条数统计 + 评分 + 极短摘录（不堆全文）。
    """

    def _i(x: Any) -> int:
        try:
            return int(float(x))
        except (TypeError, ValueError):
            return 0

    try:
        ns = round(float(news_s), 1)
    except (TypeError, ValueError):
        ns = 50.0
    nt, np, nn, ng = _i(ntotal), _i(npos), _i(nneu), _i(nneg)
    head = f"近30天约{nt}条（正{np}/中{nn}/负{ng}），评分{ns}/100"
    snippet = truncate_plain_text(raw_long, max_snippet)
    low = snippet.lower()
    if not snippet or low in ("recent news is neutral.", "recent news is neutral"):
        return head
    if "港股新闻通道暂无有效摘要" in snippet and len(snippet) < 40:
        return head
    return f"{head}；{snippet}"


def bar(s):
    """生成进度条字符串（10格）"""
    try:
        f = max(0, min(10, int(float(s) / 10)))
        return chr(0x2588) * f + chr(0x2591) * (10 - f)
    except:
        return chr(0x2591) * 10


def fmt_cats(catalysts):
    """格式化催化剂列表"""
    if not catalysts: return "No clear catalysts"
    lines = []
    for i, c in enumerate(catalysts[:5], 1):
        lines.append(f"{i}. {safe(c.get('event'))} (prob:{safe(c.get('probability'))}%, impact:{safe(c.get('potential_impact'))})")
    return "\n".join(lines)


def fmt_risks(risks):
    """格式化风险列表"""
    if not risks: return "No major risks"
    lines = []
    for i, r in enumerate(risks[:5], 1):
        lines.append(f"{i}. {safe(r.get('risk'))} (severity:{safe(r.get('severity'))}, prob:{safe(r.get('probability'))}%)")
    return "\n".join(lines)


def fmt_events(events):
    """格式化关键事件列表"""
    if not events: return "No major events"
    lines = []
    for e in events[:5]:
        lines.append(f"- [{safe(e.get('date'))}] {safe(e.get('title','No title'))} (sentiment:{safe(e.get('sentiment','Neutral'))})")
    return "\n".join(lines)


def _load_template() -> str:
    """
    加载 Markdown 模板，失败时返回 None（触发降级简短正文）。

    优先级：
    1. 环境变量 ``REPORT_TEMPLATE_PATH``（绝对或相对路径，存在且可读）
    2. ``report_generator/templates/template.md``（推荐）
    3. 兼容旧路径 ``reports/template.md``（若仍存在）
    """
    _rg_dir = os.path.dirname(os.path.abspath(__file__))
    _skill_root = os.path.dirname(_rg_dir)

    candidates = []
    env = (os.environ.get("REPORT_TEMPLATE_PATH") or "").strip()
    if env:
        candidates.append(os.path.normpath(os.path.join(_skill_root, env) if not os.path.isabs(env) else env))
    candidates.append(os.path.join(_rg_dir, "templates", "template.md"))
    candidates.append(os.path.join(_skill_root, "reports", "template.md"))

    for tpl_path in candidates:
        if not tpl_path or not os.path.isfile(tpl_path):
            continue
        try:
            with open(tpl_path, encoding="utf-8") as f:
                return f.read()
        except OSError:
            continue
    return None


_IF_BLOCK = re.compile(
    r"\{\{#if\s+(\w+)\}\}(.*?)\{\{/if\}\}",
    re.DOTALL,
)


def _fill_template(tpl: str, vars_dict: dict) -> str:
    """
    模板填充：
    1. Handlebars 风格单层块 ``{{#if key}}...{{/if}}``（key 在 vars_dict 中，按 Python 真值判断）
    2. 简单占位符 ``{{key}}`` → str(value)
    """

    def _if_repl(m: re.Match) -> str:
        key = m.group(1)
        inner = m.group(2)
        val = vars_dict.get(key)
        if isinstance(val, str):
            keep = bool(val.strip())
        else:
            keep = bool(val)
        return inner if keep else ""

    result = _IF_BLOCK.sub(_if_repl, tpl)
    for k, v in vars_dict.items():
        result = result.replace(f"{{{{{k}}}}}", str(v))
    return result


def eval_pe(v):
    """评估PE水平（基于动态/TTM PE的新阈值）"""
    try:
        p = float(v)
        if p < 0: return "亏损"
        if p < 15: return "极低(深度价值)"
        if p < 25: return "偏低"
        if p < 35: return "合理"
        if p < 50: return "偏高"
        if p < 70: return "极高"
        return "疯狂"
    except: return "N/A"


def eval_roe(v):
    """评估ROE水平"""
    try:
        r = float(v)
        if r > 30: return "优秀"
        if r > 20: return "良好"
        if r > 15: return "一般"
        if r > 10: return "偏弱"
        return "差"
    except: return "N/A"


def eval_rsi(v):
    """评估RSI水平"""
    try:
        r = float(v)
        if r > 80: return "超买"
        if r > 70: return "偏热"
        if r > 50: return "偏强"
        if r > 30: return "偏弱"
        if r > 20: return "超卖"
        return "极弱"
    except: return "N/A"


def _decision_emoji_and_cn(score):
    """把分数转成中文决策+emoji"""
    if score >= 80:   return "🟢 强烈买入", "强烈买入"
    elif score >= 65: return "🟢 买入", "买入"
    elif score >= 50: return "🟡 持有", "持有"
    elif score >= 35: return "🟠 减仓", "减仓"
    else:             return "🔴 卖出", "卖出"


def _risk_level_cn(level):
    """风控等级中文"""
    mapping = {"low": "🟢 低", "medium": "🟡 中", "high": "🔴 高",
                "极低": "🟢 极低", "低": "🟢 低", "中": "🟡 中",
                "高": "🔴 高", "极高": "🔴 极高"}
    return mapping.get(str(level).lower(), f"🟡 {level}")
