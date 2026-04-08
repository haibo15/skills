"""港股 Phase0：业务档案（无 Tushare）。Phase2 已统一走 ``coordinator.phase2``。"""

import logging
import os
from datetime import datetime
from typing import Any, Dict

from coordinator.paths import REPORTS_BASE
from coordinator.hk.mcporter_client import run_mcporter_search
from coordinator.hk.stock_name import (
    hk_name_still_only_code,
    search_hk_security_short_name,
)
from report_generator.helpers import canonical_reports_folder_code

_logger = logging.getLogger(__name__)


def run_phase0(
    stock_code: str,
    stock_name: str,
    with_search: bool = True,
    *,
    tushare_name_trusted: bool = True,
    allow_web_name_guess: bool = True,
    refresh_profile: bool = False,
) -> Dict[str, Any]:
    """
    Phase0：公司档案（联网搜索 + 可选简称推断）。
    ``tushare_name_trusted`` 保留参数名：False 表示用户显式给了简称，不再被自动推断覆盖。

    业务档案落盘：``reports/<HKxxxxx>_<简称>/business_profile/<HKxxxxx>_<简称>.md``
    默认若该文件已存在则**直接复用**（省 token）；``refresh_profile=True`` 时强制重新联网并覆盖。
    """
    _logger.info(f"[HK Phase0] 港股档案 → {stock_name}")

    basic: Dict[str, Any] = {"name": stock_name, "success": True, "source": "resolver"}

    if not tushare_name_trusted:
        _logger.info("[HK Phase0] 使用显式证券简称")

    if (
        allow_web_name_guess
        and with_search
        and hk_name_still_only_code(stock_code, stock_name)
    ):
        guessed = search_hk_security_short_name(stock_code)
        if guessed:
            stock_name = guessed
            basic = {"name": stock_name, "success": True, "source": "web_search_name"}
            _logger.info(
                "[HK Phase0] 联网推断证券简称（若不准可改研报或使用 --name）: %s",
                stock_name,
            )

    key = canonical_reports_folder_code(stock_code)
    bp_dir = os.path.join(REPORTS_BASE, f"{key}_{stock_name}", "business_profile")
    profile_path = os.path.join(bp_dir, f"{key}_{stock_name}.md")

    if not refresh_profile and os.path.isfile(profile_path):
        try:
            with open(profile_path, "r", encoding="utf-8") as f:
                disk_md = f.read()
            if disk_md.strip():
                _logger.info("[HK Phase0] 复用已有业务档案: %s", profile_path)
                return {
                    "stock_code": stock_code,
                    "stock_name": stock_name,
                    "basic_info": basic,
                    "profile_md": disk_md,
                    "profile_path": profile_path,
                    "profile_complete": True,
                    "profile_from_disk": True,
                    "success": True,
                }
        except OSError as e:
            _logger.warning("[HK Phase0] 读取已有档案失败，将重新生成: %s", e)

    text = ""
    if with_search:
        query = f"{stock_name} 公司介绍 主营业务 盈利模式 风险 催化剂"
        text = run_mcporter_search(query, timeout=30)
    else:
        _logger.info("[HK Phase0] --no-search：档案正文不调用 mcporter")

    profile_md = f"""# 公司业务档案：{stock_name} ({stock_code})
> 数据来源：联网搜索 | 研究时间：{datetime.now().strftime('%Y-%m-%d')}

## 一、公司简介
{text[:2000] if text else '（未联网或暂无结果）'}

## 二、主营业务
（来自联网搜索，待结构化）

## 三、盈利模式
（来自联网搜索，待结构化）

## 四、风险与催化剂
（来自联网搜索，待结构化）

---

*本档案由港股研究模块自动生成，仅供参考。*
"""

    try:
        os.makedirs(bp_dir, exist_ok=True)
        with open(profile_path, "w", encoding="utf-8") as f:
            f.write(profile_md)
        _logger.info("[HK Phase0] 业务档案已写入: %s", profile_path)
    except OSError as e:
        _logger.warning("[HK Phase0] 写入业务档案失败: %s", e)
        profile_path = ""

    return {
        "stock_code": stock_code,
        "stock_name": stock_name,
        "basic_info": basic,
        "profile_md": profile_md,
        "profile_path": profile_path,
        "profile_complete": bool(text),
        "profile_from_disk": False,
        "success": True,
    }
