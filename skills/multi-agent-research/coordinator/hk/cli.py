"""港股 CLI 参数解析。"""

import logging
from typing import Optional, Tuple

_logger = logging.getLogger(__name__)


def parse_hk_cli(
    argv: list,
) -> Tuple[str, bool, Optional[str], bool, bool]:
    """解析命令行：``(stock, with_search, name_override, refresh_profile, profile_only)``。

    ``--refresh-profile`` / ``--refresh-bp``：强制重写 Phase0 业务档案并**仅刷新档案后退出**（与 A 股 coordinator 一致）。
    """
    refresh_profile = any(
        a in ("--refresh-profile", "--refresh-bp") for a in argv
    )
    profile_only = refresh_profile
    with_search = "--no-search" not in argv
    name_override: Optional[str] = None
    args = [a for a in argv if a not in ("--refresh-profile", "--refresh-bp")]
    i = 0
    while i < len(args):
        if args[i] == "--name":
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                name_override = args[i + 1].strip()
                del args[i : i + 2]
                continue
            _logger.warning("[HK CLI] --name 后缺少简称，已忽略")
            del args[i]
            continue
        i += 1
    filtered = [a for a in args if not a.startswith("--")]
    stock = " ".join(filtered)
    return stock, with_search, name_override, refresh_profile, profile_only
