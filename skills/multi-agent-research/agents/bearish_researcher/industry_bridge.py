"""行业风险：委托 industry_risks，并提供 ImportError 时的兜底。"""

try:
    from agents.bearish_researcher.industry_risks import get_industry_risk
except ImportError:

    def get_industry_risk(industry: str) -> dict:
        return {
            "risk": f"{industry}行业风险",
            "severity": "中",
            "probability": 50,
            "potential_impact": "-15%",
            "early_warning_signals": ["行业景气下行"],
        }


def get_industry_risk_item(industry: str) -> dict:
    return get_industry_risk(industry)
