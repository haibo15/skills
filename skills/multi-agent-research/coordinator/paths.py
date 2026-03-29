"""Coordinator 与技能根目录相关的路径常量。"""

import os

# file: coordinator/paths.py → 技能根 multi-agent-research
COORD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_BASE = os.path.join(COORD_DIR, "reports")
