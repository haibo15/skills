"""技能根目录与批跑相关路径常量。"""

import os
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent
SKILL_ROOT = _PKG_DIR.parent
SKILL_ROOT_STR = os.fspath(SKILL_ROOT)
# 与旧版一致：技能目录的父目录（如 skills/）
BASE_DIR = os.path.dirname(SKILL_ROOT_STR)

REPORTS_DIR = os.path.join(SKILL_ROOT_STR, "reports")
SPLIT_MANIFESTS = {
    "沪市主板": os.path.join(REPORTS_DIR, "batch_manifest_" + "沪市主板" + ".json"),
    "深市主板": os.path.join(REPORTS_DIR, "batch_manifest_" + "深市主板" + ".json"),
    "科创板": os.path.join(REPORTS_DIR, "batch_manifest_" + "科创板" + ".json"),
    "创业板": os.path.join(REPORTS_DIR, "batch_manifest_" + "创业板" + ".json"),
    "北交所": os.path.join(REPORTS_DIR, "batch_manifest_" + "北交所" + ".json"),
}

MAX_CONSECUTIVE_ERRORS = 5
DEFAULT_WINDOW_START = "22:00"
DEFAULT_WINDOW_END = "09:00"
STOCK_LIST_CACHE = os.path.join(SKILL_ROOT_STR, "stock_list_cache.json")

COMPLETION_REPORT_PATH = os.path.join(
    os.environ.get("BATCH_COMPLETION_DIR", os.path.join(BASE_DIR, "..", "output")),
    "batch_completion_report.json",
)
