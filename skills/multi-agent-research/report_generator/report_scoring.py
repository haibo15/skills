"""
综合分解析：与组合经理 ``calculate_composite_score`` 一致。
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple


def resolve_scoring(
    fund: Any,
    tech: Any,
    sent: Any,
    news: Any,
    bull: Any,
    bear: Any,
    port: Optional[Dict[str, Any]],
) -> Tuple[float, float, float, float, float, float, float, str]:
    """
    综合分 + 六维分。
    若 ``port`` 含 ``decision.total_score`` 则直接采用；否则现场计算。
    """
    if port and isinstance(port.get("decision"), dict) and port["decision"].get("total_score") is not None:
        dec = port["decision"]
        bd = dec.get("breakdown") or {}

        def pick(dim: str) -> float:
            return float((bd.get(dim) or {}).get("score", 50))

        return (
            float(dec["total_score"]),
            pick("fundamental"),
            pick("technical"),
            pick("sentiment"),
            pick("news"),
            pick("bullish"),
            pick("bearish"),
            "portfolio",
        )

    from agents.portfolio_manager.dimension_scores import collect_dimension_scores
    from agents.portfolio_manager.agent import calculate_composite_score

    sc = collect_dimension_scores(fund, tech, sent, news, bull, bear)
    comp = calculate_composite_score(**sc)
    bd = comp.get("breakdown") or {}

    def pick2(dim: str) -> float:
        return float((bd.get(dim) or {}).get("score", 50))

    return (
        float(comp["total_score"]),
        pick2("fundamental"),
        pick2("technical"),
        pick2("sentiment"),
        pick2("news"),
        pick2("bullish"),
        pick2("bearish"),
        "computed",
    )
