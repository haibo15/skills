"""
Coordinator - 日志配置模块
=============================
提供文件日志 + 控制台日志配置（UTF-8/GBK兼容）。

更新 (2026-03-20):
- 从 coordinator.py 拆分出来
- 职责：setup_logging() + ConsoleHandler
"""

import logging
import os
import unicodedata

# 路径（相对于本模块位置）
_COORD_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_COORD_DIR)


class ConsoleHandler(logging.Handler):
    """自定义控制台 Handler：去掉 emoji 避免 GBK 崩溃"""
    def emit(self, record):
        try:
            msg = self.format(record)
            # 去掉 emoji (Symbol Other category)
            clean = "".join(c for c in msg if unicodedata.category(c)[0] != "So")
            print(clean, flush=True)
        except Exception:
            pass


def setup_logging():
    """配置文件日志 + 控制台日志（UTF-8兼容）"""
    log_dir = os.path.join(_BASE_DIR, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "multi-agent-research.log")

    # 文件 handler（UTF-8）
    fh = logging.FileHandler(log_path, encoding='utf-8', mode='a')
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))

    # 控制台 handler（GBK兼容）
    ch = ConsoleHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(message)s"))

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    # 避免重复添加 handler
    if not root.handlers:
        root.addHandler(fh)
        root.addHandler(ch)


# 模块加载时自动初始化日志
setup_logging()
