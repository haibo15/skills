"""
公司研究员 (Company Researcher) — 主入口
=========================================

职责：
1. Python：获取 Tushare 结构化数据（基本信息 + 财务指标）
2. LLM（coordinator 调用方）：读取这些数据 + 搜索 → 生成完整业务档案

【关键设计】
company_researcher 被调用时：
  - 先由 Python 获取 Tushare 数据（基本面、行业、主营）
  - 返回原始数据给调用方
  - 调用方（coordinator 的 LLM）读取数据 + 做搜索 → 撰写业务档案

使用方法（由 coordinator 调用）：
    sessions_spawn(
        runtime="subagent",
        task=SKILL.md 中的提示词,
        env={"TUSHARE_TOKEN": "..."}
    )

独立运行（测试用）：
    python agent.py 002602 世纪华通
"""

import os
import sys
from typing import Dict, Any

_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_AGENT_DIR, '..', '..'))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from report_generator.time_utils import now_shanghai

from .data_fetcher import get_company_data, _normalize_ts_code
from .business_profile_md import (
    build_business_profile_md,
    find_existing_profile_path,
    save_business_profile,
)


def research_company(stock_code: str, stock_name: str = "", force_refresh: bool = False) -> Dict[str, Any]:
    """
    获取公司基础数据（Tushare），生成骨架档案。

    【重要】这只是数据层：
    - 获取公司基本信息（Tushare）
    - 生成带骨架的 Markdown 档案（含主营构成表格）
    - 业务分析部分（做什么、怎么赚钱、催化风险）由调用方 LLM 填充

    **档案落盘与缓存：**
    - 路径：`reports/<代码>_<简称>/business_profile/{代码}_{公司名}.md`（与该公司研报目录一致）。
    - `force_refresh=False`（默认）：若已存在任一匹配档案，**直接读取复用，不覆盖**（保留人工/LLM 已填写内容）。
    - `force_refresh=True`：始终用最新 Tushare 数据重新生成骨架并**覆盖写入**。

    Returns:
        {
            "stock_code": ...,
            "stock_name": ...,
            "ts_code": ...,
            "basic_info": {...},
            "main_index": {...},
            "profile_md": "...（骨架档案）",
            "profile_path": "...（已保存路径）",
            "success": bool,
            "error": str,
        }
    """
    ts = now_shanghai().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[COMPANY] 公司研究员启动，股票: {stock_code} ({stock_name})")

    result: Dict[str, Any] = {
        "stock_code": stock_code,
        "research_time": ts,
        "success": False,
    }

    normalized = _normalize_ts_code(stock_code)

    # 获取 Tushare 数据
    data = get_company_data(stock_code)
    if not data.get("success"):
        result["error"] = data.get("error", "获取数据失败")
        print(f"[COMPANY] ERROR: {result['error']}")
        return result

    stock_name = data.get("stock_name", stock_name) or stock_code
    basic_info = data.get("basic_info", {})
    main_index = data.get("main_index", {})

    result["stock_name"] = stock_name
    result["ts_code"] = data.get("ts_code", "")
    result["basic_info"] = basic_info
    result["main_index"] = main_index

    # 已有档案且未强制刷新：复用磁盘内容，避免每次全链路跑都覆盖骨架、冲掉人工补充
    if not force_refresh:
        existing = find_existing_profile_path(stock_code, stock_name)
        if existing:
            with open(existing, "r", encoding="utf-8") as f:
                result["profile_md"] = f.read()
            result["profile_path"] = existing
            result["profile_reused_from_disk"] = True
            result["success"] = True
            print(f"[COMPANY] 已有档案，已复用（未覆盖）: {existing}")
            return result

    # 生成骨架 Markdown（含数据，业务分析部分留给调用方 LLM）
    profile_md = build_business_profile_md(
        stock_code=stock_code,
        stock_name=stock_name,
        basic_info=basic_info,
        main_index=main_index,
        research_time=ts,
        business_confidence=70,
    )

    # 保存骨架档案（LLM 读取后填充业务分析部分）
    saved_path = save_business_profile(profile_md, stock_code, stock_name)
    result["profile_md"] = profile_md
    result["profile_path"] = saved_path
    result["profile_reused_from_disk"] = False
    result["success"] = True

    print(f"[COMPANY] 骨架档案已生成: {saved_path}")
    print(f"[COMPANY] 档案路径: {saved_path}")

    return result


def main(stock_code: str, stock_name: str = "", force_refresh: bool = False):
    """直接运行：python agent.py <stock_code> [stock_name]"""
    print(f"{'=' * 60}")
    print(f"[COMPANY] 公司研究员，研究股票: {stock_code} ({stock_name})")
    print(f"{'=' * 60}")

    data = research_company(stock_code, stock_name, force_refresh)

    if not data.get("success"):
        print(f"[ERROR] 研究失败: {data.get('error', '未知错误')}")
        return data

    print(f"\n{'=' * 60}")
    print(f"完成: {data.get('stock_name', stock_code)}")
    print(f"档案路径: {data.get('profile_path', 'N/A')}")
    print(f"{'=' * 60}")
    print("\n--- 骨架档案预览 ---\n")
    print(data.get("profile_md", ""))
    print("\n--- END ---\n")

    # 打印关键数据供调用方参考
    bi = data.get("basic_info", {})
    mi = data.get("main_index", {})
    print("【供 LLM 研究参考的基础数据】")
    print(f"  股票名称：{data.get('stock_name')}")
    print(f"  行业：{bi.get('industry', 'N/A')}")
    print(f"  上市板块：{bi.get('market', 'N/A')}")
    print(f"  主营数据：{'有' if mi.get('has_data') else '无'}（{mi.get('reason', '')}）")

    return data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python agent.py <stock_code> [stock_name]")
        print("示例: python agent.py 002602 世纪华通")
        sys.exit(1)

    stock_code = sys.argv[1]
    stock_name = sys.argv[2] if len(sys.argv) > 2 else ""
    force = "--refresh" in sys.argv or "-r" in sys.argv

    main(stock_code, stock_name, force)
