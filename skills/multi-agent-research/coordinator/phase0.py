"""
Phase 0: 公司研究员
===================
生成公司业务档案(完整版)。

流程:
    Step 1: research_company() → Tushare 数据 + 骨架 Markdown
    Step 2: mcporter 联网搜索 → MiniMax Chat API LLM 推理写作 → 完整档案
    Step 3: Phase1/2 读取高质量档案

【2026-03-25 重写】Phase0 LLM 写作由 MiniMax Chat API 执行,
而非 Python 字符串注入--LLM 读取骨架 + 搜索结果,用自己的推理能力写档案。
"""

import os
import sys
import asyncio
import logging
import json
import re
from typing import Dict, Any, Optional, Tuple, List

# 路径设置
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)
sys.path.insert(0, _BASE_DIR)

from coordinator.logging_utils import setup_logging
from coordinator.market_kind import is_hk_stock

_logger = logging.getLogger(__name__)

# 导入公司研究员 Python 入口
try:
    from agents.company_researcher.agent import research_company as _research_company_py
    from agents.company_researcher.business_profile_md import _format_main_index_table
    _PHASE0_OK = True
except ImportError as e:
    _PHASE0_OK = False
    _research_company_py = None  # type: ignore
    _format_main_index_table = None  # type: ignore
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


def _run_mcporter_search(query: str, timeout: int = 20) -> Tuple[List[dict], bool]:
    """
    调用 MiniMax MCP 联网搜索。
    失败时自动降级到 Tavily API。
    返回 (results, failed)
    """
    # 先试 MiniMax MCP
    try:
        import subprocess as _subprocess
        env = os.environ.copy()
        proc = _subprocess.run(
            [_MCPORTER, "call", "minimax.web_search", "--query", query],
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace", env=env,
        )
        if proc.returncode == 0:
            raw = proc.stdout.strip()
            # 检查是否额度用尽
            if raw and "usage limit" not in raw.lower():
                data = json.loads(raw)
                organic = data.get("organic", [])
                if organic:
                    results = [{
                        "title": item.get("title", ""),
                        "content": item.get("snippet", ""),
                        "url": item.get("link", ""),
                    } for item in organic]
                    return results, False
    except Exception:
        pass

    # 降级到 Tavily
    return _run_tavily_search(query, timeout)


def _run_tavily_search(query: str, timeout: int = 15) -> Tuple[List[dict], bool]:
    """Tavily API 搜索（降级备用）"""
    try:
        import urllib.request, urllib.error

        api_key = os.environ.get("TAVILY_API_KEY", "")
        if not api_key:
            return [], True

        url = "https://api.tavily.com/search"
        payload = json.dumps({
            "api_key": api_key,
            "query": query,
            "max_results": 8,
            "search_depth": "fast",
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            results = [{
                "title": item.get("title", ""),
                "content": item.get("content", ""),
                "url": item.get("url", ""),
            } for item in data.get("results", [])[:8]]
            return results, len(results) == 0
    except Exception:
        return [], True


def _call_minimax_chat(
    messages: list,
    model: str = "MiniMax-M2.5",
    temperature: float = 0.3,
    timeout: int = 90,
) -> Tuple[str, bool]:
    """
    调用 MiniMax Chat Completion API,让 LLM 写作档案。
    """
    import urllib.request, urllib.error

    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
        _logger.warning(f"[Phase0] LLM 失败: MINIMAX_API_KEY 未设置 (len={len(api_key)})")
        return "", True

    url = "https://api.minimaxi.com/v1/text/chatcompletion_v2"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            choices = data.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", ""), False
            return "", True
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:200]
        _logger.warning(f"[Phase0] LLM HTTP错误 {e.code}: {body}")
        return "", True
    except Exception as e:
        _logger.warning(f"[Phase0] LLM 调用异常: {type(e).__name__}: {e}")
        return "", True


# ============================================================================
# MiniMax LLM 写作档案
# ============================================================================
def _build_llm_prompt(
    stock_name: str,
    stock_code: str,
    industry: str,
    market: str,
    skeleton_md: str,
    main_table_md: str,
    search_results: List[dict],
) -> list:
    """
    构建传给 MiniMax LLM 的消息列表,让 LLM 写作档案。
    搜索结果作为上下文,骨架作为参考格式。
    """
    # 格式化搜索结果摘要(每个结果取 title + snippet 前200字)
    search_context = ""
    if search_results:
        search_lines = []
        for i, r in enumerate(search_results[:10], 1):
            title = r.get("title", "")[:100]
            snippet = r.get("content", "")[:200]
            url = r.get("url", "")[:100]
            search_lines.append(f"[{i}] {title}\n   {snippet}\n   来源: {url}")
        search_context = "\n\n".join(search_lines)
    else:
        search_context = "(无搜索结果)"

    system_prompt = f"""你是一名资深A股基本面研究员,擅长结合数据与公开信息对公司进行全面深入的研究。

## 你的任务
为股票 **{stock_name}({stock_code})** 撰写公司业务档案。

## 档案格式(参考骨架)
{skeleton_md}

## 主营构成数据
{main_table_md if main_table_md else "(无详细数据)"}

## 联网搜索获取的最新信息
{search_context}

## 写作要求
1. 基于上述【骨架格式】和【搜索结果】,撰写公司业务档案
2. 覆盖章节一至九（一、核心业务描述;二、主营构成;三、主要产品与服务;四、盈利模式;五、行业定位;六、关键客户/渠道;七、风险清单;八、利好催化;九、利空催化）；**不要**写第十章，定量财务以 Phase1 基本面分析为准
3. 利好/利空要有"事件→业务→财务/估值→股价"完整逻辑链
4. 置信度诚实,不确定处写"待核实"
5. **直接输出 Markdown 正文**,不加任何解释,不要写"以下是..."这类前缀
6. 输出内容从 ## 一、核心业务一句话描述 开始，到 ## 九、利空催化 结束
"""

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"请为 {stock_name}({stock_code}) 撰写公司业务档案,直接输出完整 Markdown。"},
    ]


def _inject_llm_content_into_skeleton(
    skeleton_md: str,
    llm_content: str,
    ts: str,
    confidence: int,
) -> str:
    """
    将 LLM 生成的档案内容注入骨架。
    策略：
    - 保留骨架中「## 一、」之前的元数据（标题、研究时间、置信度等）
    - 其下全文由 LLM 输出的章节一至九替换（不再保留或追加第十章）
    """
    if not llm_content:
        return skeleton_md

    llm_content = llm_content.strip()
    skeleton_lines = skeleton_md.split("\n")
    meta_lines: List[str] = []
    for line in skeleton_lines:
        if line.startswith("## 一"):
            break
        meta_lines.append(line)

    result_parts: List[str] = []
    for line in meta_lines:
        if line.startswith("> 研究置信度："):
            result_parts.append(f"> 研究置信度：{confidence}/100")
        elif line.startswith("> 数据来源："):
            src = (
                "> 数据来源：Tushare（基础数据）+ MiniMax 联网搜索（2025-2026实时信息）"
                if confidence >= 80 else
                "> 数据来源：Tushare（基础数据）+ MiniMax LLM 推理"
            )
            result_parts.append(src)
        else:
            result_parts.append(line)

    result_parts.append("")
    result_parts.append(llm_content)
    return "\n".join(result_parts)


# ============================================================================
# Phase 0 主函数
# ============================================================================
async def run_phase0(
    stock_code: str,
    stock_name: str = "",
    force_refresh: Optional[bool] = None,
    skip_search: bool = True,
) -> Dict:
    """
    Phase 0:公司研究员生成完整 Business Profile。

    skip_search=True  (默认): 跳过联网搜索，只用 LLM 训练知识写档案（快）
    skip_search=False (用户要求联网): 联网搜索 → LLM 推理写作 → 实时档案
    """
    results: Dict[str, Any] = {
        "company_profile": {},
        "stock_name": "",
        "profile_md": "",
        "profile_path": "",
        "success": False,
        "profile_complete": False,
    }

    if is_hk_stock(stock_code):
        from coordinator.hk.phases import run_phase0 as hk_run_phase0_profile

        fr = _resolve_business_profile_force_refresh(force_refresh)
        hk_res = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: hk_run_phase0_profile(
                stock_code,
                stock_name or stock_code,
                with_search=not skip_search,
                tushare_name_trusted=True,
                allow_web_name_guess=True,
                refresh_profile=fr,
            ),
        )
        return {
            "company_profile": hk_res.get("basic_info", {}),
            "stock_name": hk_res.get("stock_name", stock_name),
            "profile_md": hk_res.get("profile_md", ""),
            "profile_path": hk_res.get("profile_path", ""),
            "success": hk_res.get("success", True),
            "profile_complete": hk_res.get("profile_complete", False),
        }

    if not _PHASE0_OK:
        _logger.warning("[Phase0] 公司研究员不可用,跳过")
        return results

    fr = _resolve_business_profile_force_refresh(force_refresh)
    ts = ""

    try:
        # Step 1: Python/Tushare 生成骨架
        _logger.info(f"[Phase0] Step1 → Tushare/骨架: {stock_name or stock_code}")
        profile_res = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: _research_company_py(stock_code, stock_name, force_refresh=fr),
        )

        if not profile_res.get("success"):
            _logger.warning(f"[Phase0]   FAIL - {profile_res.get('error', '未知错误')}, 使用空骨架+联网搜索继续")
            # ===== Tushare 失败时的后备流程：空骨架 + 联网搜索 + LLM =====
            from coordinator.file_ops import parse_stock_input
            folder_code, resolved_name = parse_stock_input(stock_code)
            disp = stock_name or resolved_name
            import os as _os
            from report_generator.helpers import canonical_reports_folder_code
            _base = _os.path.abspath(_os.path.join(_COORD_DIR, "..", "reports"))
            bp_dir = _os.path.join(_base, f"{folder_code}_{disp}", "business_profile")
            _os.makedirs(bp_dir, exist_ok=True)
            ts_now = ""
            _skeleton_body = (
                "## 一、核心业务一句话描述\n_（待联网搜索补填）_\n\n"
                "## 二、主营构成\n_（无 Tushare 数据）_\n\n"
                "## 三、主要产品与服务\n_（待研究填写）_\n\n"
                "## 四、盈利模式\n_（待研究填写）_\n\n"
                "## 五、行业定位\n_（待研究填写）_\n\n"
                "## 六、关键客户/渠道\n_（待研究填写）_\n\n"
                "## 七、风险清单\n_（待研究填写）_\n\n"
                "## 八、利好催化\n_（待研究填写）_\n\n"
                "## 九、利空催化\n_（待研究填写）_\n"
            )
            skeleton_md = f"# 公司业务档案：{disp} ({stock_code})\n> 研究时间：（联网搜索补填） | 研究置信度：50/100\n\n{_skeleton_body}"
            profile_path = _os.path.join(bp_dir, f"{folder_code}_{disp}.md")
            _logger.info(f"[Phase0]   后备骨架已创建: {profile_path} ({len(skeleton_md)} chars)")

            # 强制联网搜索（Tushare 失败时必须联网才能填充内容）
            _logger.info(f"[Phase0]   后备联网搜索(1次): {disp}")
            _q_fallback = (
                f"{disp} {stock_code} 核心业务 主要产品 业绩 营收 净利润 "
                f"重大事项 利好 利空 催化 2025 2026"
            )
            _search_results = []
            _fc = 0

            def _do_search():
                return _run_mcporter_search(_q_fallback)

            _r, _f = await asyncio.get_event_loop().run_in_executor(None, _do_search)
            if _f:
                _fc = 1
            else:
                _search_results.extend(_r)
            _search_ok = _fc < 1
            _logger.info(f"[Phase0]   后备搜索完成: {len(_search_results)} 条, 失败 {_fc}/1")

            # LLM 写作（skeleton_md 含标题元数据，注入时再拼接；
            # 传给 LLM 时去掉标题+时间行，避免 LLM 在正文中重复输出标题）
            _body_for_llm = "\n".join(skeleton_md.split("\n")[2:]).lstrip()
            _msgs = _build_llm_prompt(
                stock_name=disp,
                stock_code=stock_code,
                industry="未知",
                market="未知",
                skeleton_md=_body_for_llm,
                main_table_md="（无 Tushare 数据）",
                search_results=_search_results,
            )
            _conf = 80 if _search_ok else 50
            _llm_text, _llm_fail = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: _call_minimax_chat(_msgs, temperature=0.3, timeout=90),
            )
            if _llm_fail:
                _logger.warning(f"[Phase0]   后备 LLM 失败,保留骨架")
                with open(profile_path, "w", encoding="utf-8") as _f:
                    _f.write(skeleton_md)
                results["success"] = True
                results["profile_md"] = skeleton_md
                results["profile_path"] = profile_path
                results["profile_complete"] = False
                return results
            else:
                _logger.info(f"[Phase0]   后备 LLM 生成内容 ({len(_llm_text)} chars)")
                _filled = _inject_llm_content_into_skeleton(skeleton_md, _llm_text, ts_now, _conf)
                with open(profile_path, "w", encoding="utf-8") as _f:
                    _f.write(_filled)
                results["success"] = True
                results["profile_md"] = _filled
                results["profile_path"] = profile_path
                results["profile_complete"] = not _llm_fail
                _logger.info(f"[Phase0]   OK | complete={results['profile_complete']}")
                return results
        else:
            # ===== 正常流程（Tushare 数据可用） =====
            ts = profile_res.get("research_time", "")
            stock_name = profile_res.get("stock_name", "") or stock_name or ""
            skeleton_md = profile_res.get("profile_md", "")
            profile_path = profile_res.get("profile_path", "")
            reused = profile_res.get("profile_reused_from_disk", False)

            results["stock_name"] = stock_name
            results["profile_path"] = profile_path
            results["company_profile"] = profile_res.get("profile", profile_res.get("basic_info", {}))

            # 如果档案已存在且非强制刷新,跳过 LLM 填充
            if reused and not fr:
                _logger.info(f"[Phase0]   OK | 档案已复用: {profile_path}")
                results["success"] = True
                results["profile_md"] = skeleton_md
                return results

            basic_info = profile_res.get("basic_info", {})
            main_index = profile_res.get("main_index", {})
            industry = basic_info.get("industry", "未知")
            market = basic_info.get("market", "未知")

            # 主营构成表格：与骨架 build_business_profile_md 相同数据源（fina_mainbz → main_items）
            # 旧代码误用 main_index["rows"]，而 get_company_data 只填充 main_items，导致此处一直为空。
            main_table_md = ""
            if main_index.get("has_data") and _format_main_index_table:
                main_table_md = _format_main_index_table(main_index).strip()

            # Step 2: 联网搜索（批量模式跳过，节省额度和时间）
            if skip_search:
                _logger.info(f"[Phase0] Step2a → 跳过联网搜索（批量模式，仅用 LLM 训练知识）")
                search_results = []
                failed_count = 1  # 视为搜索失败，走降级路径（与单次联网同一阈值）
            else:
                _logger.info(f"[Phase0] Step2a → 联网搜索(1次): {stock_name}")
                search_results = []
                failed_count = 0

                # 单次综合 query，覆盖原 3 条意图（业务/业绩/事件），节省调用额度
                query = (
                    f"{stock_name} {industry} 核心业务 主要产品 业绩 营收 净利润 同比 "
                    f"重大事项 利好 利空 催化 2025 2026"
                )
                r, failed = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda q=query: _run_mcporter_search(q),
                )
                if failed:
                    failed_count = 1
                else:
                    search_results.extend(r)

            search_ok = failed_count < 1
            _logger.info(f"[Phase0]   搜索完成: {len(search_results)} 条, 失败 {failed_count}/1")

            # Step 3: MiniMax LLM 写作档案
            _logger.info(f"[Phase0] Step2b → MiniMax LLM 推理写作: {stock_name}")

            messages = _build_llm_prompt(
                stock_name=stock_name,
                stock_code=stock_code,
                industry=industry,
                market=market,
                skeleton_md="\n".join(skeleton_md.split("\n")[2:]).lstrip(),
                main_table_md=main_table_md,
                search_results=search_results,
            )

            confidence = 80 if search_ok else 50
            llm_content, llm_failed = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: _call_minimax_chat(messages, temperature=0.3, timeout=90),
            )

            if llm_failed:
                _logger.warning(f"[Phase0]   LLM 调用失败,保留骨架")
                results["profile_md"] = skeleton_md
                results["profile_complete"] = False
                # 保存骨架
                with open(profile_path, "w", encoding="utf-8") as f:
                    f.write(skeleton_md)
            else:
                _logger.info(f"[Phase0]   LLM 生成内容 ({len(llm_content)} chars)")
                filled_md = _inject_llm_content_into_skeleton(
                    skeleton_md, llm_content, ts, confidence
                )
                with open(profile_path, "w", encoding="utf-8") as f:
                    f.write(filled_md)
                results["profile_md"] = filled_md
                results["profile_complete"] = not llm_failed
                _logger.info(f"[Phase0]   OK | complete={results['profile_complete']}")

            results["success"] = True

    except Exception as e:
        _logger.warning(f"[Phase0] WARN - 异常: {e}")
        import traceback
        traceback.print_exc()

    return results
