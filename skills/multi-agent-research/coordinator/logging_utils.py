"""
Coordinator - 日志配置模块
=============================
提供文件日志 + 控制台日志配置（UTF-8/GBK兼容）。

更新 (2026-03-20):
- 从 coordinator.py 拆分出来
- 职责：setup_logging() + ConsoleHandler

更新 (2026-03-22):
- 文件日志按天轮转，仅保留最近 N 天（环境变量 ``LOG_RETENTION_DAYS``，默认 7）
"""

import logging
import os
import unicodedata
from logging.handlers import TimedRotatingFileHandler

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

    try:
        retention = max(1, int(os.environ.get("LOG_RETENTION_DAYS", "7")))
    except ValueError:
        retention = 7

    # 文件 handler：每日午夜切分，仅保留最近 retention 个备份（不含当日正在写的文件）
    fh = TimedRotatingFileHandler(
        log_path,
        when="midnight",
        interval=1,
        backupCount=retention,
        encoding="utf-8",
        delay=False,
        utc=False,
    )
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
