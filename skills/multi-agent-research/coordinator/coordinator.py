"""
主协调器 (Coordinator) - Phase 2 完整版
==========================================
多智能体投研框架的核心编排脚本。

模块划分 (2026-03-20 重构):
- logging_utils.py: 日志配置（setup_logging + ConsoleHandler）
- file_ops.py: 文件操作（parse_stock_input / update_index / save_report）
- coordinator.py: 主流程（Phase 1 + Phase 2 + analyze_stock + main）

功能：
1. 解析用户输入（股票代码、公司名称）
2. Phase 1：基本面优先；默认可并行「技术+情绪」，新闻单独串行（避免与情绪同时打 Tavily）
4. Phase 2：默认可并行「多头+空头」；风控与组合经理始终串行
5. 并发：FORCE_SERIAL=true 时 max_concurrency=1，否则为 2（不再按时段降并发）
6. 生成完整研报，保存到 reports/ 目录（Phase 3）

使用方法：
    python coordinator.py 002602
    python coordinator.py 世纪华通(002602)
    python coordinator.py --refresh-profile 002602   # 强制重写 Phase0 业务档案（覆盖磁盘）
    # 或环境变量 BUSINESS_PROFILE_FORCE_REFRESH=1
"""

import os
import sys
import asyncio
import logging
from datetime import datetime
from typing import Dict, Tuple, Optional, Any
from zoneinfo import ZoneInfo

# 路径设置
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)
sys.path.insert(0, _BASE_DIR)

# 导入日志配置（自动初始化）
from coordinator.logging_utils import setup_logging

# 获取本模块 logger（在 logging_utils 初始化之后）
_logger = logging.getLogger(__name__)

# ============================================================================
# 导入 Phase 0：公司研究员
# ============================================================================
try:
    from agents.company_researcher.agent import research_company
    _PHASE0_OK = True
except ImportError as e:
    _PHASE0_OK = False
    _logger.warning(f"[WARN] Phase 0 (company researcher) import failed: {e}")

# ============================================================================
# 导入 Phase 1 分析师
# ============================================================================
try:
    from agents.fundamental_analyst.agent import get_fundamental_data
    from agents.technical_analyst.agent import get_technical_data
    _PHASE1_OK = True
except ImportError as e:
    _PHASE1_OK = False
    _logger.warning(f"[WARN] Phase 1 agents import failed: {e}")

# ============================================================================
# 导入 Phase 2 研究员
# ============================================================================
try:
    from agents.bullish_researcher.agent import analyze_bullish
    _BULL_AVAILABLE = True
except ImportError:
    _BULL_AVAILABLE = False

try:
    from agents.bearish_researcher.agent import analyze_bearish
    _BEAR_AVAILABLE = True
except ImportError:
    _BEAR_AVAILABLE = False

try:
    from agents.risk_manager.agent import calculate_risk_metrics
    _RISK_AVAILABLE = True
except ImportError:
    _RISK_AVAILABLE = False

try:
    from agents.portfolio_manager.agent import make_portfolio_decision
    _PORT_AVAILABLE = True
except ImportError:
    _PORT_AVAILABLE = False

# ============================================================================
# 导入文件操作（从 file_ops.py）
# ============================================================================
from coordinator.file_ops import parse_stock_input, save_report, _resolve_display_name
from coordinator.quote_fallback import resolve_current_price
from coordinator.retry_policy import RetryContext, run_thread_with_retries

from agents.shared.business_profile_loader import resolve_business_profile_md


# ============================================================================
# MiniMax 高峰窗口（仅拦任务，不降并发）与并发调度（FORCE_SERIAL / 默认）
# ============================================================================
_BJ_TZ = ZoneInfo("Asia/Shanghai")


def _env_truthy(name: str) -> bool:
    v = os.environ.get(name, "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _resolve_business_profile_force_refresh(explicit: Optional[bool]) -> bool:
    """
    是否强制重新生成 Phase0 业务档案（覆盖磁盘）。
    - explicit 为 True/False 时以调用方为准（如 CLI --refresh-profile）；
    - explicit 为 None 时读环境变量 BUSINESS_PROFILE_FORCE_REFRESH。
    """
    if explicit is not None:
        return bool(explicit)
    return _env_truthy("BUSINESS_PROFILE_FORCE_REFRESH")


def is_beijing_weekday_peak_hours(now: Optional[datetime] = None) -> bool:
    """
    工作日（周一至周五）北京时间 15:00–17:30（含边界）。
    用于任务开始前拦截；与 max_concurrency 无关。
    - now 为 None：取当前北京时间；
    - now 为 naive：按北京时间 wall clock 解释。
    """
    tz = _BJ_TZ
    if now is None:
        n = datetime.now(tz)
    elif now.tzinfo is None:
        n = now.replace(tzinfo=tz)
    else:
        n = now.astimezone(tz)
    if n.weekday() >= 5:
        return False
    minutes = n.hour * 60 + n.minute
    start = 15 * 60
    end = 17 * 60 + 30
    return start <= minutes <= end


# 高峰期判断函数 is_beijing_weekday_peak_hours() 见上方（供主会话调用）


def get_effective_max_concurrency() -> int:
    """
    - FORCE_SERIAL=true -> 1（全串行）
    - 其他 -> 2（Phase1: 技术+情绪并行；Phase2: 多头+空头并行；新闻与情绪不并行以避免 Tavily 叠加）
    """
    if _env_truthy("FORCE_SERIAL"):
        return 1
    return 2


def log_scheduler_mode(max_concurrency: int) -> None:
    _logger.info(
        f"[Scheduler] max_concurrency={max_concurrency} | "
        f"FORCE_SERIAL={_env_truthy('FORCE_SERIAL')} | "
        f"beijing_peak_window={is_beijing_weekday_peak_hours()}"
    )


def _strip_phase1_internal_flags(phase1: Dict[str, Any]) -> None:
    """协调器内部用字段（如 Tavily 429 打标），不进入对外 JSON 与研报。"""
    for key in ("sentiment", "news"):
        sub = phase1.get(key)
        if isinstance(sub, dict):
            sub.pop("_tavily_429", None)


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
    用于 Phase0 LLM 填充步骤。
    自动重试：429 / 500 错误最多 3 次（指数退避）。
    """
    import urllib.request
    import urllib.error
    import json
    import asyncio

    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
        _logger.warning("[LLM] MINIMAX_API_KEY 未配置，跳过 LLM 填充")
        return ""

    # 可通过环境变量 ENABLE_PHASE0_LLM_FILL=0 关闭 Phase0 LLM 填充（默认开启）
    if os.environ.get("ENABLE_PHASE0_LLM_FILL", "1").strip().lower() in ("0", "false", "no"):
        _logger.info("[LLM] ENABLE_PHASE0_LLM_FILL=0，已跳过 Phase0 LLM 填充")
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

    for attempt in range(4):  # 初试 + 3 次重试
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


async def _fill_profile_with_llm(
    skeleton_md: str,
    stock_code: str,
    stock_name: str,
    basic_info: Dict[str, Any],
    profile_path: str,
) -> str:
    """
    Phase0 LLM 填充：读取骨架 + Tushare 数据 → LLM 搜索研究 → 填满业务档案 → 返回 Markdown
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

    _logger.info(f"[Phase0] 调用 MiniMax 深度研究 {stock_name}…")
    result = await _call_minimax_llm(system_prompt, user_prompt)

    if not result:
        _logger.warning("[Phase0] LLM 返回为空，保留骨架")
        return skeleton_md

    # 清理可能的 markdown 代码块包裹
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
# Phase 0：公司研究员 — 在所有分析师之前，先研究清楚公司业务本质
# ============================================================================
async def run_phase0(
    stock_code: str,
    stock_name: str = "",
    force_refresh: Optional[bool] = None,
) -> Dict:
    """
    Phase 0：先搞清楚公司做什么业务、怎么赚钱，生成 Business Profile。
    所有后续分析师（Phase 1/2）共享此档案。

    强制用最新 Tushare 数据重写档案：``force_refresh=True``，或环境变量
    ``BUSINESS_PROFILE_FORCE_REFRESH=1``，或命令行 ``--refresh-profile``（见 analyze_stock/main）。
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
        import asyncio
        profile_res = await asyncio.get_event_loop().run_in_executor(
            None,  # 使用默认线程池
            lambda: research_company(stock_code, stock_name, force_refresh=fr),
        )
        if profile_res.get("success"):
            results["success"] = True
            results["company_profile"] = profile_res.get("profile", profile_res.get("basic_info", {}))
            results["stock_name"] = profile_res.get("stock_name") or stock_name or ""
            results["profile_path"] = profile_res.get("profile_path", "")
            reused = profile_res.get("profile_reused_from_disk")
            skeleton_md = profile_res.get("profile_md", "")

            # ---- LLM 填充：骨架已生成但内容为空（或强制刷新）→ 调用 LLM 搜索填充 ----
            needs_llm_fill = (
                (fr or not reused) and skeleton_md
                and "待研究填写" in skeleton_md
            )
            if needs_llm_fill:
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
                    # 写回磁盘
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


# ============================================================================
# Phase 1：基本面优先；可选并行「技术+情绪」；新闻始终单独（避免 Tavily 与情绪并发）
# ============================================================================
async def run_phase1(stock_code: str, stock_name: str, max_concurrency: int = 1, phase0_results: Dict = None) -> Dict:
    """Phase 1：先基本面（失败则整段短路）；再按 max_concurrency 决定技术/情绪是否并行；新闻最后串行并带重试。"""
    results: Dict[str, Any] = {
        "fundamental": {"success": False},
        "technical":   {"success": False},
        "sentiment":   {"zt_count": 0, "dt_count": 0, "sentiment_temperature": 50},
        "news":        {"success": False},
    }

    if not _PHASE1_OK:
        _logger.warning("[WARN] Phase 1 agents not available")
        return results

    from agents.sentiment_analyst.agent import get_sentiment_data
    from agents.news_analyst.agent import get_news_data

    ctx = RetryContext()
    bp_md, _bp_ok = resolve_business_profile_md(stock_code, phase0_results)

    # ---- 基本面（带重试；仍失败则整单终止，不再跑后续 agent）----
    try:
        _logger.info(f"[Phase1] 基本面分析师 → {stock_name}")
        fund_res = await run_thread_with_retries(
            "fundamental", get_fundamental_data, (stock_code, bp_md), mode="fundamental", ctx=ctx
        )
        results["fundamental"] = fund_res if fund_res else {"success": False}
        if results["fundamental"].get("success"):
            bi = results["fundamental"].get("data", {}).get("basic_info", {})
            _logger.info(
                f"[Phase1]   OK | {bi.get('name','?')} | PE={bi.get('pe','?')} | ROE={bi.get('roe','?')}%"
            )
        else:
            _logger.error("[Phase1]   FAIL - 基本面数据获取失败（整单将终止）")
            return results
    except Exception as e:
        _logger.error(f"[Phase1] ERROR - 基本面分析师异常（整单将终止）: {e}")
        results["fundamental"] = {"success": False, "error": str(e)}
        return results

    async def _tech():
        return await run_thread_with_retries(
            "technical", get_technical_data, (stock_code, "daily", bp_md), mode="dict_success", ctx=ctx
        )

    async def _sent():
        return await run_thread_with_retries(
            "sentiment", get_sentiment_data, (stock_code, stock_name, 7, bp_md), mode="raise_only", ctx=ctx
        )

    # ---- 技术 + 情绪 ----
    try:
        if max_concurrency >= 2:
            _logger.info(f"[Phase1] 技术分析师 + 情绪分析师（并行）→ {stock_name}")
            tech_res, sent_res = await asyncio.gather(_tech(), _sent(), return_exceptions=True)
        else:
            _logger.info(f"[Phase1] 技术分析师 → {stock_name}")
            tech_res = await _tech()
            _logger.info(f"[Phase1] 情绪分析师 → {stock_name}")
            sent_res = await _sent()

        if isinstance(tech_res, Exception):
            _logger.error(f"[Phase1] ERROR - 技术分析师异常: {tech_res}")
            tech_res = {"success": False}
        if isinstance(sent_res, Exception):
            _logger.warning(f"[Phase1] WARN - 情绪分析师异常: {sent_res}")
            sent_res = None

        results["technical"] = tech_res if tech_res else {"success": False}
        if results["technical"].get("success"):
            td = results["technical"].get("data", {})
            _logger.info(f"[Phase1]   OK | 技术 Price={td.get('current_price','?')} | {td.get('ma排列','?')}")
        else:
            _logger.warning(f"[Phase1]   FAIL - 技术数据获取失败")

        if sent_res:
            results["sentiment"] = sent_res
            _logger.info(
                f"[Phase1]   OK | 情绪 温度={sent_res.get('sentiment_temperature','?')} | "
                f"涨停{sent_res.get('zt_count',0)}家/跌停{sent_res.get('dt_count',0)}家"
            )
        else:
            _logger.warning(f"[Phase1]   FAIL - 情绪数据获取失败")
    except Exception as e:
        _logger.warning(f"[Phase1] WARN - 技术/情绪分析师异常: {e}")

    # 情绪与技术均可能触发 429：新闻前冷却，避免连续锤 Tavily
    cooldown = float(os.environ.get("TAVILY_POST_429_COOLDOWN_SEC", "5"))
    if ctx.tavily_429_hits > 0:
        _logger.info(f"[Phase1] Tavily 429 冷却 {cooldown}s 后再跑新闻")
        await asyncio.sleep(cooldown)

    # ---- 新闻：串行 + 重试 ----
    try:
        _logger.info(f"[Phase1] 新闻分析师 → {stock_name}")
        # 与研报/存档目录一致：优先基本面 basic_info.name，避免仅传代码时落到 SZ300596_300596
        news_display_name = _resolve_display_name(stock_code, stock_name, results)
        news_res = await run_thread_with_retries(
            "news",
            get_news_data,
            (stock_code, news_display_name, 90, 30, 30, True, bp_md),
            mode="dict_success",
            ctx=ctx,
        )
        results["news"] = news_res if news_res else {"success": False}
        nc = results["news"].get("data", {}).get("news_count", results["news"].get("news_count", 0))
        if results["news"].get("success"):
            _logger.info(f"[Phase1]   OK | 新闻 {nc} 条")
        else:
            _logger.warning(f"[Phase1]   FAIL - 新闻数据获取失败")
    except Exception as e:
        _logger.warning(f"[Phase1] WARN - 新闻分析师异常: {e}")

    _strip_phase1_internal_flags(results)
    return results


# ============================================================================
# Phase 2: 辩论 + 风控 + 组合决策
# ============================================================================
async def run_phase2(stock_code: str, stock_name: str,
                      phase1_results: Dict, max_concurrency: int = 1,
                      phase0_results: Dict = None) -> Tuple[Dict, Dict, Dict, Dict]:
    """Phase 2：多头/空头在 max_concurrency>=2 时可并行；风控与组合经理始终串行。"""
    bull_data = {}
    bear_data = {}
    risk_data = {}
    port_data  = {}

    fund = phase1_results.get("fundamental", {})
    tech = phase1_results.get("technical", {})
    sent = phase1_results.get("sentiment", {})
    news = phase1_results.get("news", {})

    bp_md, _bp_ok = resolve_business_profile_md(stock_code, phase0_results)

    # 现价：Tushare 最近收盘(技术面) → Tushare 兜底 → 新浪 →（可选）终端；见 quote_fallback.py
    current_price, _price_src = resolve_current_price(tech, stock_code)
    if current_price:
        _logger.info(f"[Phase2] 现价 {_price_src} → {current_price}")
    else:
        _logger.warning("[Phase2] 无法解析现价，将跳过风控与组合经理（可设 ASK_CURRENT_PRICE_INTERACTIVE=true 在终端补价）")

    # ---- 多头 + 空头：max_concurrency>=2 时并行（带重试，仅重跑失败节点）----
    try:
        if max_concurrency >= 2 and _BULL_AVAILABLE and _BEAR_AVAILABLE:
            _logger.info(f"[Phase2] 多头研究员 + 空头研究员（并行）→ {stock_name}")
            bull_data, bear_data = await asyncio.gather(
                run_thread_with_retries(
                    "bullish",
                    analyze_bullish,
                    (stock_code, stock_name, fund, tech, sent, news, bp_md),
                    mode="raise_only",
                ),
                run_thread_with_retries(
                    "bearish",
                    analyze_bearish,
                    (stock_code, stock_name, fund, tech, sent, news, bp_md),
                    mode="raise_only",
                ),
                return_exceptions=True,
            )
            if isinstance(bull_data, Exception):
                _logger.warning(f"[Phase2] WARN - 多头分析师异常: {bull_data}")
                bull_data = {}
            if isinstance(bear_data, Exception):
                _logger.warning(f"[Phase2] WARN - 空头分析师异常: {bear_data}")
                bear_data = {}
            if bull_data:
                _logger.info(f"[Phase2]   OK | 多头评分={bull_data.get('bullish_score','?')}")
            if bear_data:
                _logger.info(f"[Phase2]   OK | 空头评分={bear_data.get('bearish_score','?')}")
        else:
            if _BULL_AVAILABLE:
                _logger.info(f"[Phase2] 多头研究员 → {stock_name}")
                try:
                    bull_data = await run_thread_with_retries(
                        "bullish",
                        analyze_bullish,
                        (stock_code, stock_name, fund, tech, sent, news, bp_md),
                        mode="raise_only",
                    )
                    if bull_data:
                        _logger.info(f"[Phase2]   OK | 多头评分={bull_data.get('bullish_score','?')}")
                except Exception as e:
                    _logger.warning(f"[Phase2] WARN - 多头分析师异常: {e}")
            if _BEAR_AVAILABLE:
                _logger.info(f"[Phase2] 空头研究员 → {stock_name}")
                try:
                    bear_data = await run_thread_with_retries(
                        "bearish",
                        analyze_bearish,
                        (stock_code, stock_name, fund, tech, sent, news, bp_md),
                        mode="raise_only",
                    )
                    if bear_data:
                        _logger.info(f"[Phase2]   OK | 空头评分={bear_data.get('bearish_score','?')}")
                except Exception as e:
                    _logger.warning(f"[Phase2] WARN - 空头分析师异常: {e}")
    except Exception as e:
        _logger.warning(f"[Phase2] WARN - 多头/空头分析师异常: {e}")

    # ---- 风控 + 组合经理（串行 + 重试）----
    if _RISK_AVAILABLE and current_price:
        try:
            _logger.info(f"[Phase2] 风险管理师 → {stock_name}")
            risk_data = await run_thread_with_retries(
                "risk",
                calculate_risk_metrics,
                (stock_code, stock_name, current_price, fund, tech, bull_data, bear_data, bp_md),
                mode="raise_only",
            )
            if risk_data:
                _logger.info(f"[Phase2]   OK | 风险等级={risk_data.get('risk_assessment',{}).get('overall_risk_level','?')}")
        except Exception as e:
            _logger.warning(f"[Phase2] WARN - 风控模块异常: {e}")

    if _PORT_AVAILABLE and current_price:
        try:
            _logger.info(f"[Phase2] 组合经理 → {stock_name}")
            port_data = await run_thread_with_retries(
                "portfolio",
                make_portfolio_decision,
                (
                    stock_code,
                    stock_name,
                    current_price,
                    fund,
                    tech,
                    sent,
                    news,
                    bull_data,
                    bear_data,
                    risk_data,
                    bp_md,
                ),
                mode="raise_only",
            )
            if port_data:
                dec = port_data.get("decision") or {}
                _logger.info(
                    f"[Phase2]   OK | 决策={dec.get('decision', '?')} | "
                    f"综合评分={dec.get('total_score', '?')}"
                )
        except Exception as e:
            _logger.warning(f"[Phase2] WARN - 组合经理异常: {e}")

    return bull_data, bear_data, risk_data, port_data


# ============================================================================
# 主流程
# ============================================================================
async def analyze_stock(
    stock_input: str,
    save: bool = True,
    refresh_business_profile: Optional[bool] = None,
) -> Dict:
    """完整分析流程：Phase 0 → Phase 1 → Phase 2 → Phase 3；基本面失败则跳过后续阶段。

    refresh_business_profile:
        - None：是否刷新 Phase0 档案由环境变量 ``BUSINESS_PROFILE_FORCE_REFRESH`` 决定；
        - True/False：显式指定是否 ``force_refresh``（覆盖环境变量）。
    """
    stock_code, stock_name = parse_stock_input(stock_input)

    max_concurrency = get_effective_max_concurrency()
    log_scheduler_mode(max_concurrency)

    _logger.info("=" * 40)
    _logger.info(f"[START] Multi-Agent Research: {stock_code} {stock_name}")
    _logger.info("=" * 40)

    # ---- Phase 0：公司研究员 ----
    _logger.info(f"[Phase0] 开始 - 公司业务研究 → {stock_name}")
    t_phase0 = datetime.now()
    phase0 = await run_phase0(stock_code, stock_name, force_refresh=refresh_business_profile)
    _logger.info(f"[Phase0] 完成，耗时 {(datetime.now()-t_phase0).total_seconds():.1f}s")

    # ---- Phase 1 ----
    _logger.info(f"[Phase1] 开始 - 基本面 + 技术分析 → {stock_name}")
    t0 = datetime.now()
    phase1 = await run_phase1(stock_code, stock_name, max_concurrency, phase0)
    _logger.info(f"[Phase1] 完成，耗时 {(datetime.now()-t0).total_seconds():.1f}s")

    if not phase1.get("fundamental", {}).get("success"):
        _logger.error("[ABORT] 基本面失败 — 跳过 Phase2/Phase3，不写研报")
        return {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "phase0": phase0,
            "phase1": phase1,
            "bull": {},
            "bear": {},
            "risk": {},
            "port": {},
            "report_path": "",
            "aborted": True,
            "abort_reason": "fundamental_failed",
        }

    # ---- Phase 2 ----
    _logger.info(f"[Phase2] 开始 - 辩论 + 风控 + 组合 → {stock_name}")
    t1 = datetime.now()
    bull, bear, risk, port = await run_phase2(stock_code, stock_name, phase1, max_concurrency, phase0)
    _logger.info(f"[Phase2] 完成，耗时 {(datetime.now()-t1).total_seconds():.1f}s")

    # ---- Phase 3 ----
    report_path = ""
    if save:
        _logger.info("[Phase3] 开始 - 生成研报...")
        t2 = datetime.now()
        md, report_path = save_report(stock_code, stock_name, phase1, bull, bear, risk, port, phase0)
        _logger.info(f"[Phase3] 完成，耗时 {(datetime.now()-t2).total_seconds():.1f}s")
        _logger.info(f"REPORT_PATH: {report_path}")

    return {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "phase0": phase0,
        "phase1": phase1,
        "bull": bull,
        "bear": bear,
        "risk": risk,
        "port": port,
        "report_path": report_path,
        "aborted": False,
    }


def main(stock_input: str, refresh_business_profile: Optional[bool] = None):
    """同步入口。refresh_business_profile 为 True 时等价于命令行 ``--refresh-profile``。"""
    try:
        result = asyncio.run(analyze_stock(stock_input, refresh_business_profile=refresh_business_profile))
        if result and result.get("aborted"):
            _logger.error(
                f"[DONE] 已终止: {result.get('abort_reason')} | {result['stock_name']}({result['stock_code']})"
            )
        elif result:
            _logger.info(f"[DONE] 分析完成: {result['stock_name']}({result['stock_code']})")
        return result
    except Exception as e:
        _logger.error(f"[ERROR] 分析异常: {e}")
        import traceback; traceback.print_exc()
        return None


if __name__ == "__main__":
    argv = sys.argv[1:]
    refresh_bp: Optional[bool] = None
    filtered: list = []
    for a in argv:
        if a in ("--refresh-profile", "--refresh-bp"):
            refresh_bp = True
        else:
            filtered.append(a)

    if not filtered:
        print("""
╔══════════════════════════════════════════════════════════╗
║     Multi-Agent Research Framework - Coordinator        ║
╠══════════════════════════════════════════════════════════╣
║  Usage: python coordinator.py [options] <stock>          ║
║                                                          ║
║  Options:                                                ║
║    --refresh-profile, --refresh-bp  强制重写 Phase0 业务  ║
║    档案（覆盖磁盘）；否则默认复用已有档案。                ║
║    亦可设环境变量 BUSINESS_PROFILE_FORCE_REFRESH=1       ║

║                                                          ║
║  Examples:                                               ║
║    python coordinator.py 002602                          ║
║    python coordinator.py --refresh-profile 002602        ║
║    python coordinator.py 世纪华通(002602)                 ║
╚══════════════════════════════════════════════════════════╝
        """)
        sys.exit(1)

    stock = " ".join(filtered)
    main(stock, refresh_business_profile=refresh_bp)
