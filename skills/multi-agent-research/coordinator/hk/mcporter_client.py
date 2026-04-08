"""mcporter 子进程调用 minimax.web_search。"""

import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

_logger = logging.getLogger(__name__)


def get_mcporter_cmd() -> Optional[str]:
    """解析 mcporter 可执行路径：MCPORTER_CMD > PATH > Windows npm 全局目录。"""
    env = os.environ.get("MCPORTER_CMD", "").strip()
    if env:
        ep = Path(env)
        if ep.is_file():
            return str(ep)
        return env
    found = shutil.which("mcporter")
    if found:
        return found
    if sys.platform == "win32":
        npm_mcporter = Path.home() / "AppData" / "Roaming" / "npm" / "mcporter.cmd"
        if npm_mcporter.is_file():
            return str(npm_mcporter)
    return None


def _snippets_from_search_json(data: dict) -> list:
    """从 minimax.web_search 返回的 JSON 中抽取若干条文本（兼容不同字段名）。"""
    results = data.get("organic")
    if results is None:
        results = data.get("results") or data.get("items") or data.get("data")
    if isinstance(results, dict):
        results = results.get("organic") or results.get("items") or results.get("list") or []
    if not isinstance(results, list):
        results = []
    snippets = []
    for r in results[:8]:
        if not isinstance(r, dict):
            if isinstance(r, str) and r.strip():
                snippets.append(r.strip())
            continue
        title = r.get("title", "") or ""
        snippet = r.get("snippet", "") or r.get("content", "") or r.get("description", "")
        if title or snippet:
            snippets.append(f"{title}: {snippet}".strip() if title else (snippet or "").strip())
    return snippets


def run_mcporter_search(query: str, timeout: int = 20) -> str:
    """调用 MiniMax MCP 联网搜索，返回原始文本"""
    mcporter = get_mcporter_cmd()
    if not mcporter:
        _logger.warning(
            "[mcporter] 未找到 mcporter，请安装并加入 PATH 或设置环境变量 MCPORTER_CMD"
        )
        return ""
    try:
        proc = subprocess.run(
            [mcporter, "call", "minimax.web_search", "--query", query],
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
            env=os.environ.copy(),
        )
        raw = (proc.stdout or "").strip()
        err_tail = ((proc.stderr or "").strip())[:500]
        if proc.returncode != 0:
            _logger.warning(
                "[mcporter] minimax.web_search rc=%s stderr=%s",
                proc.returncode,
                err_tail or "(empty)",
            )
            return ""
        if not raw:
            _logger.warning("[mcporter] stdout 为空（rc=0） stderr=%s", err_tail or "(empty)")
            return ""
        if "usage limit" in raw.lower():
            _logger.warning("[mcporter] 返回疑似限流: %s", raw[:200])
            return ""
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            _logger.info("[mcporter] 非 JSON 输出，按纯文本使用（前 200 字）")
            return raw[:8000]

        snippets = _snippets_from_search_json(data if isinstance(data, dict) else {})
        if snippets:
            return "\n".join(snippets)
        # 部分版本返回单字段 summary / answer
        if isinstance(data, dict):
            fallback = (
                data.get("summary")
                or data.get("answer")
                or data.get("text")
                or data.get("content")
            )
            if isinstance(fallback, str) and fallback.strip():
                return fallback.strip()[:8000]
        _logger.warning(
            "[mcporter] JSON 无 organic/results 可解析 keys=%s",
            list(data.keys())[:20] if isinstance(data, dict) else type(data),
        )
        return ""
    except (OSError, subprocess.SubprocessError) as e:
        _logger.warning(f"[mcporter] search error: {e}")
        return ""
