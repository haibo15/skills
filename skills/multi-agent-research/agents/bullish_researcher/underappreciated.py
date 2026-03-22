"""被忽视的利好：避免与 PE 叙事矛盾的第一条文案。"""

from typing import List, Optional


def build_underappreciated_positive(
    pe_bull_text: str,
    pe_main: Optional[float],
    rsi: Optional[float],
) -> List[str]:
    """
    第一条：PE 已合理/偏低时强调估值与预期差，而非「超卖反弹」；
    仅当 RSI 明确超卖且 PE 未显著偏低时，用技术反弹叙事。
    """
    first: str
    if pe_main is not None and pe_main < 35:
        first = "估值与盈利质量可比口径下，安全边际与修复空间仍可能被低估"
    elif rsi is not None and rsi < 35:
        first = "技术指标超卖，短期存在技术性反弹修复窗口"
    elif rsi is not None and rsi < 45:
        first = "技术面偏弱但未到极端，需与基本面拐点结合观察"
    else:
        first = "市场预期偏谨慎，积极因素可能尚未充分定价"

    return [
        first,
        pe_bull_text,
        "当前位置可能已部分反映负面预期，需跟踪业绩与催化剂验证",
    ]
