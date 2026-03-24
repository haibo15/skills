"""
Phase 0: 公司研究员
===================
生成公司业务档案骨架，主会话通过 mcporter 手动联网注入高质量数据。

【2026-03-24 重构自 coordinator.py】
"""

import os
import sys
import asyncio
import logging
import subprocess
import json
from typing import Dict, Any, Optional

# 路径设置（与 coordinator.py 一致）
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)
sys.path.insert(0, _BASE_DIR)

# 导入日志配置（自动初始化）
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


# ============================================================================
# LLM 辅助：调用 MiniMax API 填充业务档案
# ============================================================================
async def _call_minimax_llm(
    system_prompt: str,
    user_prompt: str,
    model: str = "MiniMax-Text-01",
    timeout: int = 120,
) -> str:
    """
    直接调用 MiniMax Chat Completions API（不经过 OpenClaw Tool）。
    自动重试：429 / 500 错误最多 3 次（指数退避）。
    """
    import urllib.request
    import urllib.error

    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
        _logger.warning("[LLM] MINIMAX_API_KEY 未配置，跳过 LLM 填充")
        return ""

    url = "https://api.minimax.chat/v1/text/chatcompletion_v2"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 8192,
        "temperature": 0.3,
    }

    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                return content.strip()

        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code in (429, 500, 502, 503, 504):
                wait = (2 ** attempt) * 5
                _logger.warning(f"[LLM] MiniMax HTTP {e.code}，{wait}s 后重试 ({attempt+1}/3)")
                if attempt < 3:
                    await asyncio.sleep(wait)
                    continue
            _logger.warning(f"[LLM] MiniMax HTTP {e.code} 非可重试错误: {body[:300]}")
            break

        except Exception as ex:
            _logger.warning(f"[LLM] MiniMax 调用异常: {ex}")
            break

    return ""


# ============================================================================
# LLM 辅助：MiniMax MCP web_search 联网搜索
# 通过 mcporter call minimax.web_search 调用（主会话 shell 100% 成功）。
# 注意：Python subprocess 继承不到 MCP daemon，此函数在代码内调用通常失败；
# 因此 Phase0 高质量档案由主会话手动注入，此函数仅作备用保留。
# ============================================================================
async def _search_company_minimax_mcp(
    stock_name: str,
    stock_code: str,
    max_results_per_query: int = 8,
) -> str:
    """
    通过 mcporter call minimax.web_search 联网搜索公司信息。
    注意：主会话 shell 调用 100% 成功；subprocess 调用（Python内）会失败。
    """
    clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.HK', '')

    queries = [
        f"{stock_name} 公司主营业务 主要产品",
        f"{stock_name} 2025年 业绩 营收 净利润",
        f"{stock_name} 2025 最新动态 爆款游戏",
        f"{stock_name} 竞争优势 风险 催化",
    ]

    merged = []

    # 硬编码 mcporter.cmd 路径（Windows）
    mcporter_cmd = r"C:\Users\bangsun\AppData\Roaming\npm\mcporter.cmd"

    for query in queries:
        try:
            result = subprocess.run(
                [mcporter_cmd, "call", "minimax.web_search", f"query={query}"],
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
                errors="replace",
            )
            if result.returncode != 0:
                _logger.warning(f"[Phase0] mcporter call failed: {result.stderr[:200]}")
                continue

            output = result.stdout.strip()
            if not output:
                continue

            try:
                data = json.loads(output)
            except json.JSONDecodeError:
                _logger.warning(f"[Phase0] mcporter output is not valid JSON: {output[:200]}")
                continue

            organic = data.get("organic", [])
            if isinstance(organic, list):
                merged.extend(organic)

        except subprocess.TimeoutExpired:
            _logger.warning(f"[Phase0] mcporter call timeout on query: {query}")
        except Exception as e:
            _logger.warning(f"[Phase0] mcporter exception: {e}")

    if not merged:
        _logger.warning("[Phase0] MiniMax web_search 搜索无结果，跳过联网信息")
        return ""

    # 去重
    seen = set()
    unique = []
    for item in merged:
        if not isinstance(item, dict):
            continue
        k = (item.get("title", "") or "", item.get("link", "") or "")
        if k[0] and k[1] and k not in seen:
            seen.add(k)
            unique.append(item)
        elif not k[1]:
            unique.append(item)
        if len(unique) >= 20:
            break

    # 格式化为可读字符串
    lines = ["\n【联网搜索结果 — 请基于以下真实信息填写档案】\n"]
    for i, item in enumerate(unique, 1):
        title = item.get("title", "无标题")
        link = item.get("link", "")
        snippet = item.get("snippet", "")
        date = item.get("date", "")
        date_str = f" [{date}]" if date else ""
        if snippet:
            lines.append(f"{i}. {title}{date_str}")
            lines.append(f"   来源: {link}")
            lines.append(f"   内容: {snippet[:400]}")
            lines.append("")
        else:
            lines.append(f"{i}. {title}{date_str} — {link}")

    result_text = "\n".join(lines)
    _logger.info(f"[Phase0] MiniMax web_search 完成，获取 {len(unique)} 条结果")
    return result_text


# ============================================================================
# LLM 填充：骨架 + 联网搜索 → 填满业务档案
# 注意：【2026-03-24】此函数默认被跳过，高质量数据由主会话手动注入。
# ============================================================================
async def _fill_profile_with_llm(
    skeleton_md: str,
    stock_code: str,
    stock_name: str,
    basic_info: Dict[str, Any],
    profile_path: str,
) -> str:
    """
    Phase0 LLM 填充：骨架 + Tushare 数据 + MiniMax MCP 联网搜索 → LLM 研究 → 填满档案。
    【2026-03-24】默认跳过，主会话手动注入高质量数据。
    """
    industry = basic_info.get("industry", "—")
    market = basic_info.get("market", "—")
    list_date = basic_info.get("list_date", "—")

    system_prompt = f"""你是一名资深 A 股公司基本面研究员，擅长通过公开信息深度研究一家公司。

你的任务是：根据提供的骨架档案和 Tushare 基础数据，研究清楚目标公司的业务本质，
并将骨架中的「待研究填写」章节填满。

【原则】
1. **主要收入来源优先**：骨架表格中占比最大的业务（TOP 3-5）必须全部覆盖，按占比从高到低填写，不能只写新产品而忽略主要收入来源
2. 具体不抽象：每个主要业务要写清具体产品/服务名称，不要泛泛而谈
3. 逻辑链完整：利好/利空要写清楚「事件→业务→财务/估值→股价」的传导链
4. 置信度诚实：不确定处标注「待核实」
5. 催化要可监测：写能跟踪、对股价有实质影响的信号，**优先关注近期（6个月内）的事件**
6. 不要复制无关的行业科普内容，专注目标公司本身

【输出格式】
直接输出一份完整填写的公司业务档案 Markdown，不含思考过程，不含「以下是答案」之类的废话。
只输出 Markdown 本身，开头是 # 公司业务档案：..."""

    user_prompt = f"""研究并填写以下公司业务档案骨架。

【股票】{stock_name}（{stock_code}）
【行业】{industry} | 【上市板块】{market} | 【上市日期】{list_date}

【现有骨架】
{skeleton_md}

【最核心要求 — 主要收入来源必须覆盖】
骨架中的"主营构成"表格列出了公司各业务板块的收入占比，
**必须按收入占比从高到低，逐一填写每个主要业务板块的具体产品/服务**。
占比大的业务（TOP 3-5）必须写清楚是什么产品/服务，不能遗漏。

【近期动态补充】
在覆盖主要业务的基础上，再搜索**2025-2026年的最新动态**：
- 新上线的产品/服务
- 新进入的市场或客户
- 新签订的重大合同

请仔细阅读以上骨架，通过搜索了解：
1. 这家公司具体做什么产品/服务（**必须覆盖主营表格中所有占比大的业务，按占比从高到低写**）
2. 主要收入来源是什么（靠什么赚钱）
3. 核心竞争优势和主要竞争对手
4. 主要风险和潜在催化因素（重点找近期6个月内的催化事件）

然后填写骨架中所有「待研究填写」的部分，保留原有的格式和标题结构。
只输出填好后的完整 Markdown，不要改动已有的数据表格内容。"""

    # Step 1: 联网搜索（通过 MiniMax MCP；subprocess 继承 MCP daemon 环境通常失败，建议主会话手动注入）
    _logger.info(f"[Phase0] MiniMax MCP 联网搜索 {stock_name} 最新信息…")
    search_results = await _search_company_minimax_mcp(stock_name, stock_code)

    # Step 2: 拼入 prompt
    if search_results:
        user_prompt_with_search = user_prompt + "\n" + search_results
        _logger.info(f"[Phase0] 已将联网结果拼入 prompt（额外约 {len(search_results)} 字）")
    else:
        user_prompt_with_search = user_prompt
        _logger.info(f"[Phase0] 无联网结果，仅用 LLM 训练知识生成")

    # Step 3: 调用 LLM 填充
    _logger.info(f"[Phase0] 调用 MiniMax 深度研究 {stock_name}…")
    result = await _call_minimax_llm(system_prompt, user_prompt_with_search)

    if not result:
        _logger.warning("[Phase0] LLM 返回为空，保留骨架")
        return skeleton_md

    # 清理 markdown 代码块包裹
    result = result.strip()
    if result.startswith("```markdown"):
        result = result[10:]
    elif result.startswith("```"):
        result = result[3:]
    if result.endswith("```"):
        result = result[:-3]
    result = result.strip()

    return result


# ============================================================================
# Phase 0 主函数
# ============================================================================
async def run_phase0(
    stock_code: str,
    stock_name: str = "",
    force_refresh: Optional[bool] = None,
) -> Dict:
    """
    Phase 0：先搞清楚公司做什么业务、怎么赚钱，生成 Business Profile。
    所有后续分析师（Phase 1/2）共享此档案。

    【2026-03-24】默认跳过 LLM 填充，高质量数据由主会话手动联网注入。
    骨架生成后主会话执行：
        mcporter call minimax.web_search query="<公司名> ..."
    然后手工写入档案文件，再跑 Phase1/2。
    """
    results: Dict[str, Any] = {
        "company_profile": {},
        "stock_name": "",
        "profile_md": "",
        "profile_path": "",
        "success": False,
    }

    if not _PHASE0_OK:
        _logger.warning("[Phase0] 公司研究员不可用，跳过")
        return results

    fr = _resolve_business_profile_force_refresh(force_refresh)
    if fr:
        _logger.info("[Phase0] 业务档案：强制刷新（将覆盖已有文件）")

    try:
        _logger.info(f"[Phase0] 公司研究员 → {stock_name or stock_code}")
        profile_res = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: research_company(stock_code, stock_name, force_refresh=fr),
        )
        if profile_res.get("success"):
            results["success"] = True
            results["company_profile"] = profile_res.get("profile", profile_res.get("basic_info", {}))
            results["stock_name"] = profile_res.get("stock_name") or stock_name or ""
            results["profile_path"] = profile_res.get("profile_path", "")
            reused = profile_res.get("profile_reused_from_disk")
            skeleton_md = profile_res.get("profile_md", "")

            # ---- LLM 填充：【2026-03-24】默认跳过，主会话手动注入高质量数据 ----
            skip_llm_fill = os.environ.get("SKIP_PHASE0_LLM_FILL", "1").strip().lower() in ("1", "true", "yes")
            needs_llm_fill = (
                not skip_llm_fill and (fr or not reused) and skeleton_md
                and "待研究填写" in skeleton_md
            )
            if skip_llm_fill:
                _logger.info(f"[Phase0] SKIP_PHASE0_LLM_FILL=1，已跳过 LLM 填充，将在主会话手动联网注入高质量数据")
            elif needs_llm_fill:
                _logger.info(f"[Phase0] LLM 搜索填充中…")
                basic_info = profile_res.get("basic_info", {})
                filled_md = await _fill_profile_with_llm(
                    skeleton_md=skeleton_md,
                    stock_code=stock_code,
                    stock_name=results["stock_name"] or stock_name,
                    basic_info=basic_info,
                    profile_path=results["profile_path"],
                )
                if filled_md and filled_md.strip():
                    skeleton_md = filled_md
                    if results["profile_path"]:
                        try:
                            with open(results["profile_path"], "w", encoding="utf-8") as f:
                                f.write(filled_md)
                            _logger.info(f"[Phase0]   LLM 填充完成，已写回: {results['profile_path']}")
                        except Exception as write_err:
                            _logger.warning(f"[Phase0]   LLM 填充写回失败: {write_err}")

            results["profile_md"] = skeleton_md
            if reused:
                _logger.info(f"[Phase0]   OK | 档案已复用（未覆盖）: {results['profile_path']}")
            else:
                _logger.info(f"[Phase0]   OK | 档案已写入: {results['profile_path']}")
        else:
            _logger.warning(f"[Phase0]   FAIL - {profile_res.get('error', '未知错误')}")
    except Exception as e:
        _logger.warning(f"[Phase0] WARN - 公司研究员异常: {e}")

    return results
