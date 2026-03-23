"""催化剂：优先从新闻/公告标题与行业生成，模板兜底。"""

from typing import Any, Dict, List, Optional


def build_catalysts(
    news_payload: Dict[str, Any],
    industry: Optional[str],
    technical_data: Optional[Dict],
    business_profile_md: Optional[str] = None,
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []

    if business_profile_md and str(business_profile_md).strip():
        out.append(
            {
                "event": "公司业务档案（Phase0）已加载：优先验证档案「潜在利好催化」与公告/新闻是否一致",
                "probability": 58,
                "potential_impact": "+5~25%（依主业弹性）",
                "confidence": "中",
                "source": "business_profile",
            }
        )

    pos_kw = news_payload.get("positive_keywords") or []
    ph = int(news_payload.get("positive_hits") or 0)
    nh = int(news_payload.get("negative_hits") or 0)

    if ph > 0 and pos_kw:
        top = "、".join(pos_kw[:4])
        out.append(
            {
                "event": f"公告/新闻标题含「{top}」等利好线索（约{ph}条）",
                "probability": min(75, 45 + ph * 5),
                "potential_impact": "+8~20%",
                "confidence": "中" if ph < 3 else "中高",
                "source": "news_titles",
            }
        )
    elif ph > 0:
        out.append(
            {
                "event": f"公告/新闻标题出现约{ph}条偏利好表述，需阅读原文核实",
                "probability": 50,
                "potential_impact": "+5~15%",
                "confidence": "中",
                "source": "news_titles",
            }
        )

    if industry:
        out.append(
            {
                "event": f"{industry}赛道景气度或政策预期修复",
                "probability": 48,
                "potential_impact": "+10~18%",
                "confidence": "中",
                "source": "industry",
            }
        )

    # 技术面
    ma_ok = False
    if technical_data and technical_data.get("success"):
        ma = technical_data.get("data", {}).get("ma排列")
        if ma == "多头排列":
            ma_ok = True
    out.append(
        {
            "event": "均线多头排列下的趋势延续与回调买点",
            "probability": 62 if ma_ok else 52,
            "potential_impact": "+8~15%",
            "confidence": "高" if ma_ok else "中",
            "source": "technical",
        }
    )

    out.append(
        {
            "event": "年报/季报业绩验证与指引",
            "probability": 55,
            "potential_impact": "+5~15%",
            "confidence": "中",
            "source": "template",
        }
    )

    if nh >= 2:
        out.append(
            {
                "event": "利空标题澄清或负面因素消化后的预期差",
                "probability": 40,
                "potential_impact": "+5~12%",
                "confidence": "低",
                "source": "contrarian",
            }
        )

    # 去重 event 字符串（保留顺序）
    seen = set()
    unique: List[Dict[str, Any]] = []
    for c in out:
        ev = str(c.get("event", ""))
        if ev and ev not in seen:
            seen.add(ev)
            unique.append(c)

    return unique[:8]
