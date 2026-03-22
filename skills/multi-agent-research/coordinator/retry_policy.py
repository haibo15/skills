"""
协调器重试策略
================
- 可重试：网络超时、连接错误、HTTP 429、5xx 等
- 指数退避：默认 1s、2s（共 3 次尝试 = 初次的 + 2 次重试）
- Tavily 429：记录上下文，供主流程在后续 Tavily 相关步骤前增加冷却，并避免无脑连打
"""

from __future__ import annotations

import asyncio
import logging
import os
import urllib.error
from typing import Any, Callable, Dict, Optional, Tuple

_logger = logging.getLogger(__name__)

# 1 次初次 + 2 次重试
MAX_ATTEMPTS = 1 + 2


def backoff_seconds(attempt_index: int) -> float:
    """attempt_index: 0 表示第 1 次失败后等待，再试第 2 次。"""
    base = float(os.environ.get("AGENT_RETRY_BACKOFF_BASE_SEC", "1.0"))
    return base * (2 ** attempt_index)


def is_retryable_exception(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, ConnectionError)):
        return True
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code == 429 or exc.code >= 500
    if isinstance(exc, urllib.error.URLError):
        return True
    s = str(exc).lower()
    needles = (
        "timeout",
        "timed out",
        "connection",
        "429",
        "rate limit",
        "temporarily unavailable",
        "reset by peer",
        "network is unreachable",
    )
    return any(n in s for n in needles)


def is_http_429(exc: BaseException) -> bool:
    if isinstance(exc, urllib.error.HTTPError) and exc.code == 429:
        return True
    s = str(exc).lower()
    return "429" in s or "rate limit" in s


def is_retryable_fundamental_result(r: Dict[str, Any]) -> bool:
    """基本面返回 success=False 时，仅对疑似瞬时错误重试。"""
    if r.get("success"):
        return False
    err = str(r.get("error", "")).lower()
    return any(
        x in err
        for x in (
            "timeout",
            "timed",
            "connection",
            "429",
            "network",
            "remote",
            "unreachable",
            "reset",
        )
    )


def is_retryable_dict_success_failure(r: Dict[str, Any]) -> bool:
    """技术/新闻等 success=False 时，仅对疑似网络类错误重试（非业务无数据）。"""
    if r.get("success"):
        return False
    err = (str(r.get("error", "")) + str(r.get("message", ""))).lower()
    if "无k线" in err:
        return False
    if "无数据" in err and "网络" not in err:
        return False
    return any(
        x in err
        for x in (
            "timeout",
            "timed",
            "connection",
            "429",
            "network",
            "urllib",
            "remote",
            "http",
        )
    )


class RetryContext:
    """跨步骤记录 Tavily 压力，供协调器降并发/加冷却。"""

    def __init__(self) -> None:
        self.tavily_429_hits: int = 0

    def record_tavily_429(self) -> None:
        self.tavily_429_hits += 1
        _logger.warning(
            "[RetryContext] Tavily 限流(429) 计数=%s — 建议后续 Tavily 调用串行并冷却",
            self.tavily_429_hits,
        )


def _apply_tavily_dict_flag(ctx: Optional[RetryContext], res: Any) -> Any:
    """
    下层 agent 若在返回的 dict 上设置 ``_tavily_429=True``（软失败仍返回结果），
    在此记入 RetryContext，供 Phase1 新闻前冷却。
    """
    if ctx and isinstance(res, dict) and res.get("_tavily_429"):
        ctx.record_tavily_429()
    return res


async def run_thread_with_retries(
    label: str,
    fn: Callable[..., Any],
    args: Tuple[Any, ...],
    *,
    mode: str = "raise_only",
    ctx: Optional[RetryContext] = None,
) -> Any:
    """
    mode:
      - fundamental: dict 且 success=False 时按基本面规则重试
      - dict_success: dict 且 success=False 时按通用网络规则重试
      - raise_only: 仅对可重试异常重试
    """
    last_exc: Optional[BaseException] = None
    last_result: Any = None

    for attempt in range(MAX_ATTEMPTS):
        try:
            res = await asyncio.to_thread(fn, *args)
            last_result = res

            if mode == "fundamental" and isinstance(res, dict):
                if res.get("success"):
                    return _apply_tavily_dict_flag(ctx, res)
                if not is_retryable_fundamental_result(res):
                    return _apply_tavily_dict_flag(ctx, res)
                if attempt < MAX_ATTEMPTS - 1:
                    _logger.warning(
                        "[Retry] %s 基本面 soft-fail attempt %s/%s: %s",
                        label,
                        attempt + 1,
                        MAX_ATTEMPTS,
                        res.get("error", res),
                    )
                    await asyncio.sleep(backoff_seconds(attempt))
                    continue
                return _apply_tavily_dict_flag(ctx, res)

            if mode == "dict_success" and isinstance(res, dict):
                if res.get("success"):
                    return _apply_tavily_dict_flag(ctx, res)
                if not is_retryable_dict_success_failure(res):
                    return _apply_tavily_dict_flag(ctx, res)
                if attempt < MAX_ATTEMPTS - 1:
                    _logger.warning(
                        "[Retry] %s soft-fail attempt %s/%s: %s",
                        label,
                        attempt + 1,
                        MAX_ATTEMPTS,
                        res.get("error", res),
                    )
                    await asyncio.sleep(backoff_seconds(attempt))
                    continue
                return _apply_tavily_dict_flag(ctx, res)

            return _apply_tavily_dict_flag(ctx, res)

        except Exception as e:
            last_exc = e
            if ctx and is_http_429(e):
                ctx.record_tavily_429()
            if attempt < MAX_ATTEMPTS - 1 and is_retryable_exception(e):
                _logger.warning(
                    "[Retry] %s exception attempt %s/%s: %s",
                    label,
                    attempt + 1,
                    MAX_ATTEMPTS,
                    e,
                )
                await asyncio.sleep(backoff_seconds(attempt))
                continue
            raise

    if last_exc:
        raise last_exc
    return _apply_tavily_dict_flag(ctx, last_result)
