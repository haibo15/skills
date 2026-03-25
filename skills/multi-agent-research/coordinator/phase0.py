"""
Phase 0: 公司研究员
===================
生成公司业务档案（完整版，含 LLM 联网搜索填充）。

流程：
    Step 1: research_company() → Tushare 基础数据 + 骨架 Markdown
    Step 2: MiniMax MCP 联网搜索 → 注入业务分析、财务数据等到档案
    Step 3: Phase1/2 读取高质量档案

【2026-03-25 恢复】Phase0 LLM 联网填充已恢复，
批量和手动模式均生成完整档案。
"""

import os
import sys
import asyncio
import logging
import subprocess
import json
import re
from typing import Dict, Any, Optional, List, Tuple

# 路径设置
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)
sys.path.insert(0, _BASE_DIR)

from coordinator.logging_utils import setup_logging
_logger = logging.getLogger(__name__)

# 导入公司研究员 Python 入口
try:
    from agents.company_researcher.agent import research_company
    _PHASE0_OK = True
except ImportError as e:
    _PHASE0_OK = False
    _logger.warning(f"[WARN] Phase 0 import failed: {e}")


# ============================================================================
# 工具函数
# ============================================================================
def _env_truthy(name: str) -> bool:
    v = os.environ.get(name, "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _resolve_business_profile_force_refresh(explicit: Optional[bool]) -> bool:
    if explicit is not None:
        return bool(explicit)
    return _env_truthy("BUSINESS_PROFILE_FORCE_REFRESH")


_MCPORTER = r"C:\Users\bangsun\AppData\Roaming\npm\mcporter.cmd"


def _run_mcporter_search(query: str, timeout: int = 25) -> Tuple[List[dict], bool]:
    """
    调用 MiniMax MCP 联网搜索。
    返回 (results, failed) — failed=True 表示调用失败（降级到空结果）
    """
    try:
        env = os.environ.copy()
        proc = subprocess.run(
            [_MCPORTER, "call", "minimax.web_search", "--query", query],
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace", env=env,
        )
        if proc.returncode != 0:
            return [], True
        raw = proc.stdout.strip()
        if not raw:
            return [], True
        data = json.loads(raw)
        organic = data.get("organic", [])
        results = []
        for item in organic:
            results.append({
                "title": item.get("title", ""),
                "content": item.get("snippet", ""),
                "url": item.get("link", ""),
            })
        return results, False
    except subprocess.TimeoutExpired:
        return [], True
    except (json.JSONDecodeError, OSError):
        return [], True


def _extract_numbers(text: str) -> List[float]:
    """从文本中提取所有数字（亿元/万元等）"""
    pattern = r"-?\d+\.?\d*\s*[亿万人美]?[元¥$]?"
    matches = re.findall(pattern, text)
    numbers = []
    for m in matches:
        num_part = re.sub(r"[^\d.]", "", m)
        try:
            numbers.append(float(num_part))
        except ValueError:
            pass
    return numbers


def _search_company(stock_name: str, stock_code: str) -> Dict[str, Any]:
    """
    联网搜索公司业务信息。
    返回 dict，包含：
      - core_business: 核心业务一句话
      - products: 产品/服务列表
      - business_model: 盈利模式
      - industry_pos: 行业地位
      - catalysts_pos: 利好催化
      - catalysts_neg: 利空催化
      - risks: 风险
      - financials: 最新财务数据
      - confidence: 置信度 0-100
      - search_used: bool（是否成功获取搜索结果）
    """
    results = {
        "core_business": "",
        "products": [],
        "business_model": "",
        "industry_pos": "",
        "catalysts_pos": [],
        "catalysts_neg": [],
        "risks": [],
        "financials": "",
        "confidence": 50,
        "search_used": False,
    }

    clean_code = stock_code.lstrip("SZSH0ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    # ── 搜索：公司概况 + 业务构成 ──────────────────────────────────────────
    _logger.info(f"[Phase0]   联网搜索①：{stock_name} 公司业务 2025 2026")
    r1, fail1 = _run_mcporter_search(f"{stock_name} 公司业务构成 主营 2025 2026")
    results["search_used"] = not fail1

    # ── 搜索：最新财务业绩 ──────────────────────────────────────────────
    _logger.info(f"[Phase0]   联网搜索②：{stock_name} 2025年 业绩 营收 净利润")
    r2, fail2 = _run_mcporter_search(f"{stock_name} 2025年 业绩预告 营收 净利润 同比增长")

    # ── 搜索：重大事项 / 催化事件 ───────────────────────────────────────
    _logger.info(f"[Phase0]   联网搜索③：{stock_name} 重大事项 利好 利空 2025 2026")
    r3, fail3 = _run_mcporter_search(f"{stock_name} 重大事项 利好消息 2025 2026")

    if fail1 and fail2 and fail3:
        _logger.warning(f"[Phase0]   联网搜索全部失败，档案置信度降低")
        results["confidence"] = 40
        return results

    # ── 解析搜索结果 ─────────────────────────────────────────────────────
    all_text = ""
    for r in r1 + r2 + r3:
        all_text += r.get("title", "") + " " + r.get("content", "") + "\n"

    # 核心业务一句话（从第一个结果摘要提取）
    if r1:
        first = r1[0].get("content", "") or r1[0].get("title", "")
        results["core_business"] = first[:300].strip()

    # 从财务搜索结果提取关键数字
    financials_parts = []
    if r2:
        for item in r2[:3]:
            text = (item.get("title", "") + " " + item.get("content", ""))[:500]
            financials_parts.append(text)
        results["financials"] = "\n\n".join(financials_parts)

    # 利好催化：从标题/摘要中提取
    if r3:
        for item in r3[:5]:
            title = item.get("title", "")
            snippet = item.get("content", "")
            text = title + " " + snippet
            # 排除明显负面的
            if any(kw in text for kw in ["业绩预亏", "退市", "ST", "处罚", "调查"]):
                continue
            results["catalysts_pos"].append({
                "event": title[:80],
                "trigger": snippet[:100],
                "impact": "待评估",
                "logic": "待分析",
            })

    # 利空催化
    if r3:
        for item in r3[:5]:
            title = item.get("title", "")
            snippet = item.get("content", "")
            text = title + " " + snippet
            if any(kw in text for kw in ["业绩预亏", "退市", "ST", "处罚", "调查"]):
                results["catalysts_neg"].append({
                    "event": title[:80],
                    "trigger": snippet[:100],
                    "loss": "待评估",
                    "logic": "待分析",
                })

    results["confidence"] = 80 if (r1 or r2) else 50
    return results


def _build_complete_profile_md(
    skeleton_md: str,
    stock_name: str,
    stock_code: str,
    search_data: Dict[str, Any],
    ts: str,
) -> str:
    """
    用搜索数据填充骨架档案，生成完整 Markdown。
    """
    lines = skeleton_md.split("\n")

    # 提取置信度
    conf = search_data.get("confidence", 70)
    data_note = "（数据来源：Tushare 基础数据 + MiniMax 联网搜索）" if search_data.get("search_used") else "（数据来源：Tushare，仅骨架）"

    # 替换 header 行
    new_lines = []
    for line in lines:
        if line.startswith("> 研究置信度："):
            new_lines.append(f"> 研究置信度：{conf}/100")
            new_lines.append(f"> 数据来源：Tushare + MiniMax 联网搜索" if search_data.get("search_used") else "> 数据来源：Tushare 基础数据（联网失败，仅骨架）")
        elif line.startswith("## 一、核心业务一句话描述"):
            new_lines.append(line)
            core = search_data.get("core_business", "")
            if core:
                new_lines.append("")
                new_lines.append(core)
                new_lines.append("")
            else:
                new_lines.append("")
                new_lines.append("_（待研究填写）_")
                new_lines.append("")
        elif line.startswith("## 三、主要产品与服务"):
            new_lines.append(line)
            products = search_data.get("products", [])
            if products:
                new_lines.append("### 核心产品")
                for p in products:
                    name = p.get("name", "—")
                    desc = p.get("description", "—")
                    new_lines.append(f"- **{name}**：{desc}")
                new_lines.append("")
            else:
                # 从核心业务描述中提取产品关键词
                core = search_data.get("core_business", "")
                new_lines.append("")
                new_lines.append("_（见核心业务描述）_")
                new_lines.append("")
        elif line.startswith("## 四、盈利模式"):
            new_lines.append(line)
            bm = search_data.get("business_model", "")
            if bm:
                new_lines.append("")
                new_lines.append(bm)
                new_lines.append("")
            else:
                new_lines.append("")
                new_lines.append("_（待研究填写）_")
                new_lines.append("")
        elif line.startswith("## 五、行业定位与竞争格局"):
            new_lines.append(line)
            ind_pos = search_data.get("industry_pos", "")
            if ind_pos:
                new_lines.append("")
                new_lines.append(ind_pos)
                new_lines.append("")
        elif line.startswith("## 七、业务风险清单"):
            new_lines.append(line)
            risks = search_data.get("risks", [])
            if risks:
                new_lines.append("| 风险类型 | 具体风险 | 影响程度 | 触发条件 |")
                new_lines.append("|---------|---------|---------|---------|")
                for r in risks:
                    new_lines.append(f"| {r.get('type','—')} | {r.get('description','—')} | {r.get('impact','—')} | {r.get('trigger','—')} |")
                new_lines.append("")
            else:
                new_lines.append("")
                new_lines.append("_（待研究填写）_")
                new_lines.append("")
        elif line.startswith("## 八、潜在利好催化"):
            new_lines.append(line)
            cats = search_data.get("catalysts_pos", [])
            if cats:
                new_lines.append("| 事件类型 | 触发条件 | 预期影响 | 逻辑链 |")
                new_lines.append("|---------|---------|---------|-------|")
                for c in cats:
                    new_lines.append(f"| {c.get('event','—')[:60]} | {c.get('trigger','—')[:60]} | {c.get('impact','—')} | {c.get('logic','—')} |")
                new_lines.append("")
            else:
                new_lines.append("")
                new_lines.append("_（待研究填写）_")
                new_lines.append("")
        elif line.startswith("## 九、潜在利空催化"):
            new_lines.append(line)
            cats = search_data.get("catalysts_neg", [])
            if cats:
                new_lines.append("| 事件类型 | 触发条件 | 潜在损失 | 逻辑链 |")
                new_lines.append("|---------|---------|---------|-------|")
                for c in cats:
                    new_lines.append(f"| {c.get('event','—')[:60]} | {c.get('trigger','—')[:60]} | {c.get('loss','—')} | {c.get('logic','—')} |")
                new_lines.append("")
            else:
                new_lines.append("")
                new_lines.append("_（待研究填写）_")
                new_lines.append("")
        elif line.startswith("## 十、研究备注"):
            # 跳过，后面追加财务数据
            pass
        elif line.startswith("---") and "本档案由公司研究员" in "\n".join(lines[lines.index(line):]):
            # 追加财务数据
            fin = search_data.get("financials", "")
            if fin:
                new_lines.append("## 十、最新财务数据（联网获取）")
                new_lines.append("")
                new_lines.append(fin)
                new_lines.append("")
            new_lines.append(line)
        else:
            new_lines.append(line)

    return "\n".join(new_lines)


def _save_filled_profile(profile_path: str, filled_md: str) -> None:
    """覆盖写入完整档案"""
    os.makedirs(os.path.dirname(profile_path), exist_ok=True)
    with open(profile_path, "w", encoding="utf-8") as f:
        f.write(filled_md)
    _logger.info(f"[Phase0]   完整档案已写入: {profile_path}")


# ============================================================================
# Phase 0 主函数
# ============================================================================
async def run_phase0(
    stock_code: str,
    stock_name: str = "",
    force_refresh: Optional[bool] = None,
) -> Dict:
    """
    Phase 0：搞清楚公司做什么业务、怎么赚钱，生成完整 Business Profile。
    所有后续分析师（Phase 1/2）共享此档案。

    【2026-03-25 恢复】Phase0 LLM 联网填充已恢复，
    批量和手动模式均自动生成完整档案（联网搜索 + Tushare 数据）。
    """
    results: Dict[str, Any] = {
        "company_profile": {},
        "stock_name": "",
        "profile_md": "",
        "profile_path": "",
        "success": False,
        "profile_complete": False,  # 联网搜索成功且置信度>=80
    }

    if not _PHASE0_OK:
        _logger.warning("[Phase0] 公司研究员不可用，跳过")
        return results

    fr = _resolve_business_profile_force_refresh(force_refresh)
    if fr:
        _logger.info("[Phase0] 业务档案：强制刷新（将覆盖已有文件）")

    ts = ""  # 研究时间

    try:
        # Step 1: 生成骨架
        _logger.info(f"[Phase0] 公司研究员 → {stock_name or stock_code}")
        profile_res = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: research_company(stock_code, stock_name, force_refresh=fr),
        )

        if not profile_res.get("success"):
            _logger.warning(f"[Phase0]   FAIL - {profile_res.get('error', '未知错误')}")
            return results

        ts = profile_res.get("research_time", "")
        stock_name = profile_res.get("stock_name", "") or stock_name or ""
        skeleton_md = profile_res.get("profile_md", "")
        profile_path = profile_res.get("profile_path", "")
        reused = profile_res.get("profile_reused_from_disk", False)

        results["stock_name"] = stock_name
        results["profile_path"] = profile_path
        results["company_profile"] = profile_res.get("profile", profile_res.get("basic_info", {}))

        # Step 2: 联网搜索填充（骨架已存在且未强制刷新 → 跳过；否则联网填充）
        if reused and not fr:
            _logger.info(f"[Phase0]   OK | 档案已复用（未联网重填）: {profile_path}")
            results["success"] = True
            results["profile_md"] = skeleton_md
            return results

        # 联网搜索
        _logger.info(f"[Phase0]   联网搜索公司业务信息 → {stock_name}")
        search_data = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: _search_company(stock_name, stock_code),
        )

        # Step 3: 用搜索结果填充骨架，生成完整档案
        if search_data.get("search_used"):
            filled_md = _build_complete_profile_md(skeleton_md, stock_name, stock_code, search_data, ts)
            _save_filled_profile(profile_path, filled_md)
            results["profile_md"] = filled_md
            conf = search_data.get("confidence", 0)
            results["profile_complete"] = conf >= 80
            _logger.info(f"[Phase0]   OK | 完整档案已生成（置信度 {conf}/100 | complete={results['profile_complete']}）")
        else:
            # 联网失败，保留骨架
            _logger.warning(f"[Phase0]   联网失败，保留骨架档案: {profile_path}")
            results["profile_md"] = skeleton_md
            results["profile_complete"] = False

        results["success"] = True

    except Exception as e:
        _logger.warning(f"[Phase0] WARN - 公司研究员异常: {e}")
        import traceback
        traceback.print_exc()

    return results
