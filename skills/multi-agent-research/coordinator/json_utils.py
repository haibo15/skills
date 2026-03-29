"""安全 JSON 读取（供 coordinator 各模块复用）。"""

import json


def load_json_safe(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
