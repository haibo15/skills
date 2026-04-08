"""
研报「新闻面」LLM 摘要：综合决策表一行结论 + §4 正文归纳。

**不是独立程序**：无 CLI、无需单独执行；由 ``build_report_vars_dict``（Phase3 生成 Markdown）
在进程内 ``import`` 本模块并调用 ``llm_summarize_news_for_report``。你在 OpenClaw 里发布
「跑协调器 / 完整分析某股」时，只要走到 Phase3，会自动尝试 LLM 摘要。

**与 OpenClaw 对话模型的关系**：协调器子进程里的 Python **无法**直接使用宿主对话里的模型；
与 Phase0 档案写作一致，本模块通过环境变量 ``MINIMAX_API_KEY`` 调 MiniMax Chat API。
未配置或调用失败时，自动回退到程序化摘要（条数 + 截断）。可用 ``SKIP_REPORT_NEWS_LLM=1`` 关闭。
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, Optional, Tuple

_logger = logging.getLogger(__name__)

_MAX_MATERIAL_CHARS = 12000
_TABLE_LINE_MAX = 120


def _env_skip_llm() -> bool:
    v = (os.environ.get("SKIP_REPORT_NEWS_LLM") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _call_minimax_chat(
    messages: list,
    model: str = "MiniMax-M2.5",
    temperature: float = 0.25,
    timeout: int = 75,
) -> Tuple[str, bool]:
    import urllib.request
    import urllib.error

    api_key = os.environ.get("MINIMAX_API_KEY", "")
    if not api_key:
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
        body = e.read().decode("utf-8", errors="replace")[:300]
        _logger.warning("[llm_news_summary] HTTP %s: %s", e.code, body)
        return "", True
    except Exception as e:
        _logger.warning("[llm_news_summary] %s: %s", type(e).__name__, e)
        return "", True


def _build_news_material(news: Any) -> str:
    """从 phase1 新闻 payload 拼出供 LLM 阅读的素材（优先结构化渠道文本）。"""
    if not isinstance(news, dict):
        return ""
    parts: list[str] = []
    nst = news.get("news_summary_text") or ""
    if isinstance(nst, str) and nst.strip():
        low = nst.strip().lower()
        if low not in ("recent news is neutral.", "recent news is neutral") and "港股新闻通道暂无有效摘要" not in nst:
            parts.append("【摘录汇总】\n" + nst.strip()[:6000])

    ff = news.get("formatted_for_llm") or {}
    if isinstance(ff, dict):
        a = (ff.get("announcements_text") or "").strip()
        n = (ff.get("news_text") or "").strip()
        x = (ff.get("xueqiu_news_text") or "").strip()
        if a:
            parts.append("【公告】\n" + a[:5000])
        if n:
            parts.append("【网络新闻】\n" + n[:4000])
        if x:
            parts.append("【雪球资讯】\n" + x[:4000])

    blob = "\n\n".join(parts)
    if len(blob) > _MAX_MATERIAL_CHARS:
        blob = blob[:_MAX_MATERIAL_CHARS] + "\n…（素材过长已截断）"
    return blob.strip()


def _parse_json_response(raw: str) -> Optional[Dict[str, Any]]:
    if not raw or not raw.strip():
        return None
    s = raw.strip()
    # 去 markdown 代码块
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z]*\s*", "", s)
        s = re.sub(r"\s*```$", "", s).strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{[\s\S]*\}", s)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    return None


def llm_summarize_news_for_report(
    stock_name: str,
    stock_code: str,
    news: Any,
    ntotal: Any,
    npos: Any,
    nneu: Any,
    nneg: Any,
    news_score: Any,
    key_events_display: str,
) -> Tuple[Optional[str], Optional[str]]:
    """
    调用大模型生成（table 一行 + §4 归纳段落）。
    返回 (table_line, section_summary)；任一步失败返回 (None, None) 以便调用方回退。
    """
    if _env_skip_llm():
        return None, None

    material = _build_news_material(news)
    if len(material) < 40:
        _logger.info("[llm_news_summary] 素材过短，跳过 LLM")
        return None, None

    def _i(x: Any) -> int:
        try:
            return int(float(x))
        except (TypeError, ValueError):
            return 0

    try:
        ns = round(float(news_score), 1)
    except (TypeError, ValueError):
        ns = 50.0

    nt, np, nn, ng = _i(ntotal), _i(npos), _i(nneu), _i(nneg)
    ke = (key_events_display or "").strip() or "（无单独关键事件列表）"

    system = (
        "你是资深A股/港股投研助理。只输出合法 JSON，不要 markdown 代码块，不要前言后语。"
    )
    user = f"""根据下列新闻与公告素材，归纳该股近期资讯面，输出严格 JSON：
{{
  "table_line": "一行核心结论，不超过{_TABLE_LINE_MAX}字；需体现近30天条数结构（正/中/负）与整体倾向；勿堆标题",
  "section_summary": "2-4个自然段（纯文本，段间用空行）；归纳主题、利好与风险、定价与需跟踪点；禁止逐条罗列标题或复制原文长句"
}}

股票：{stock_name}（{stock_code}）
近30天统计：约{nt}条（正面{np} / 中性{nn} / 负面{ng}），新闻面维度评分约{ns}/100。
关键事件（若有）：
{ke}

--- 原始素材 ---
{material}
--- 结束 ---"""

    content, failed = _call_minimax_chat(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.25,
        timeout=75,
    )
    if failed or not content:
        return None, None

    obj = _parse_json_response(content)
    if not obj:
        _logger.warning("[llm_news_summary] JSON 解析失败，回退程序化摘要")
        return None, None

    table_line = obj.get("table_line")
    section_summary = obj.get("section_summary")
    if not isinstance(table_line, str) or not table_line.strip():
        return None, None
    if not isinstance(section_summary, str):
        section_summary = ""
    tl = table_line.strip()
    if len(tl) > _TABLE_LINE_MAX + 20:
        tl = tl[:_TABLE_LINE_MAX] + "…"
    ss = section_summary.strip()
    return tl, ss if ss else None
