"""
公司业务档案（Business Profile）解析 — 供 Phase1/Phase2 各分析师共享。

优先使用 coordinator 传入的 phase0 结果；否则从磁盘读取
``reports/<代码>_<简称>/business_profile/`` 下档案。
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from agents.company_researcher.business_profile_md import load_business_profile

DEFAULT_MAX_LEN = 12000


def truncate_profile_md(text: str, max_len: int = DEFAULT_MAX_LEN) -> str:
    """避免单次 prompt 过长。"""
    if not text:
        return ""
    t = text.strip()
    if len(t) <= max_len:
        return t
    return t[:max_len] + "\n\n…（业务档案已截断，完整内容见 phase0 / 共享目录）"


def resolve_business_profile_md(
    stock_code: str,
    phase0: Optional[Dict[str, Any]] = None,
) -> Tuple[str, bool]:
    """
    返回 (markdown 正文, 是否可用)。

    - phase0.success 且含非空 profile_md 时优先使用；
    - 否则尝试 load_business_profile(stock_code, stock_name)（与保存时的命名规则一致）。
    """
    if phase0 and phase0.get("success"):
        md = phase0.get("profile_md")
        if isinstance(md, str) and md.strip():
            return truncate_profile_md(md), True
    stock_name = ""
    if phase0 and isinstance(phase0.get("stock_name"), str):
        stock_name = phase0["stock_name"].strip()
    loaded = load_business_profile(stock_code, stock_name)
    if loaded and loaded.strip():
        return truncate_profile_md(loaded), True
    return "", False
