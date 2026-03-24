"""
Phase 0: 公司研究员
===================
生成公司业务档案骨架。
【2026-03-24】LLM 联网填充已移除；高质量档案由主会话通过 mcporter 手动注入。

流程：
    Step 1: research_company() → Tushare 基础数据 + 骨架 Markdown 写入磁盘
    Step 2: 主会话 mcporter call minimax.web_search → 联网搜索真实数据
    Step 3: 手工将搜索结果写入档案文件
    Step 4: Phase1/2 读取高质量档案
"""

import os
import sys
import asyncio
import logging
from typing import Dict, Any, Optional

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

    【2026-03-24】骨架生成后由主会话手动联网注入高质量数据：
        mcporter call minimax.web_search query="<公司名> 2025年 业绩 ..."
        手工写入档案文件 → reports/<code>_<name>/business_profile/<code>_<name>.md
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
            results["profile_md"] = profile_res.get("profile_md", "")

            reused = profile_res.get("profile_reused_from_disk")
            if reused:
                _logger.info(f"[Phase0]   OK | 档案已复用: {results['profile_path']}")
            else:
                _logger.info(f"[Phase0]   OK | 档案已写入: {results['profile_path']}")

            _logger.info(
                "[Phase0] 骨架已生成。后续主会话执行以下步骤注入高质量数据：\n"
                "  Step1: mcporter call minimax.web_search query=\"<公司名> ...\"\n"
                "  Step2: 手工将搜索结果写入档案文件\n"
                "  Step3: python coordinator.py <code>  →  Phase1/2 读取高质量档案"
            )
        else:
            _logger.warning(f"[Phase0]   FAIL - {profile_res.get('error', '未知错误')}")
    except Exception as e:
        _logger.warning(f"[Phase0] WARN - 公司研究员异常: {e}")

    return results
