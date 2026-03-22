"""
基本面分析师 - 工具函数模块
=============================
提供财务指标计算的底层工具函数，供 calculator.py 调用。

更新 (2026-03-20):
- 从 agent.py 拆分出来
- 职责：格式化、累计值转当季值、年化、变化率、趋势检测
"""

from typing import List, Optional


def format_ts_code(code: str) -> str:
    """将简化股票代码转换为Tushare格式"""
    code = code.strip().upper()
    if any(code.endswith(x) for x in ['.SH', '.SZ', '.HK', '.US']):
        return code
    if code.startswith('6') or code.startswith('9'):
        return code + '.SH'
    return code + '.SZ'  # 默认深交所


def _convert_cumulative_to_single(income_list: list) -> list:
    """
    将Tushare累计值转换为当季值

    Tushare季度数据(Q1/Q2/Q3)是累计值：
      Q1 = 1-3月累计
      Q2 = 1-6月累计 = Q1 + Q2当季
      Q3 = 1-9月累计 = Q1 + Q2 + Q3当季
      Q4 = 全年 = Q1 + Q2 + Q3 + Q4当季

    本函数将所有记录转换为当季值（用于正确的YoY/QoQ计算）
    返回: [{'end_date', 'end_type', 'revenue', 'n_income', 'basic_eps', 'year', 'period'}]

    Args:
        income_list: 按end_date升序排列的去重利润表记录
    """
    if not income_list:
        return []

    # 收集所有数据（按年份+end_type去重）
    by_period = {}  # {(year, end_type): row}
    for row in income_list:
        d = str(row.get('end_date', ''))
        if len(d) != 8:
            continue
        year = int(d[:4])
        end_type = str(row.get('end_type', ''))
        key = (year, end_type)
        if key not in by_period:
            by_period[key] = row

    # 按年份排序
    sorted_periods = sorted(by_period.keys(), key=lambda x: (x[0], int(x[1])))

    result = []
    for i, (year, end_type) in enumerate(sorted_periods):
        row = by_period[(year, end_type)]
        rev = row.get('revenue', 0) or 0
        ni = row.get('n_income', 0) or 0
        eps = row.get('basic_eps', 0) or 0

        if end_type == '1':
            # Q1: 当季 = 累计值
            single_rev = rev
            single_ni = ni
            single_eps = eps
        elif end_type == '2':
            # Q2: 当季 = Q2累计 - Q1累计
            prev = by_period.get((year, '1'))
            prev_rev = prev.get('revenue', 0) or 0 if prev else 0
            prev_ni = prev.get('n_income', 0) or 0 if prev else 0
            prev_eps = prev.get('basic_eps', 0) or 0 if prev else 0
            single_rev = rev - prev_rev
            single_ni = ni - prev_ni
            single_eps = eps - prev_eps
        elif end_type == '3':
            # Q3: 当季 = Q3累计 - Q2累计
            prev = by_period.get((year, '2'))
            prev_rev = prev.get('revenue', 0) or 0 if prev else 0
            prev_ni = prev.get('n_income', 0) or 0 if prev else 0
            prev_eps = prev.get('basic_eps', 0) or 0 if prev else 0
            single_rev = rev - prev_rev
            single_ni = ni - prev_ni
            single_eps = eps - prev_eps
        elif end_type == '4':
            # Q4年报: 当季 = 全年 - Q3累计
            prev = by_period.get((year, '3'))
            prev_rev = prev.get('revenue', 0) or 0 if prev else 0
            prev_ni = prev.get('n_income', 0) or 0 if prev else 0
            prev_eps = prev.get('basic_eps', 0) or 0 if prev else 0
            single_rev = rev - prev_rev
            single_ni = ni - prev_ni
            single_eps = eps - prev_eps
        else:
            single_rev = rev
            single_ni = ni
            single_eps = eps

        result.append({
            'end_date': row.get('end_date', ''),
            'end_type': end_type,
            'year': year,
            'revenue': single_rev,
            'n_income': single_ni,
            'basic_eps': single_eps,
        })

    return result


def _annualize_eps(eps: float, end_type: str) -> float:
    """把利润表「报告期累计」basic_eps 换算为简单全年预估 EPS（与 A 股披露口径一致）。

    Args:
        eps: 该报告期在 Tushare income 中的 basic_eps（通常为当期累计每股收益，非单季拆出值）
        end_type: 报告期类型 '1'=Q1累计, '2'=中报累计, '3'=三季报累计, '4'=年报(全年)
    """
    if end_type == '1':
        return eps * 4      # Q1 × 4
    elif end_type == '2':
        return eps * 2      # Q2(中报) × 2
    elif end_type == '3':
        return eps * 4 / 3  # Q3 × 4/3
    else:
        return eps           # 年报直接用


def _pct_change(current: float, base: float) -> Optional[float]:
    """计算变化率百分比，base=0或None时返回None"""
    if not base or base == 0:
        return None
    return round((current - base) / abs(base) * 100, 2)


def _detect_trend(series: List[float]) -> str:
    """根据数值序列判断趋势

    Args:
        series: 从新到旧的数值列表 [latest, ..., oldest]

    Returns:
        'accelerating': 增速持续提升
        'stable': 基本平稳
        'decelerating': 增速持续下滑
        'volatile': 波动剧烈（方向不一致）
        'insufficient_data': 数据不足
    """
    if len(series) < 3:
        return 'insufficient_data'

    # 计算相邻变化率
    changes = []
    for i in range(len(series) - 1):
        if series[i + 1] and series[i + 1] != 0:
            ch = (series[i] - series[i + 1]) / abs(series[i + 1])
            changes.append(ch)

    if not changes:
        return 'stable'

    # 判断方向一致性
    pos = sum(1 for c in changes if c > 0.03)      # 增长 > 3%
    neg = sum(1 for c in changes if c < -0.03)       # 下滑 > 3%

    avg = sum(changes) / len(changes)

    if neg >= len(changes) * 0.6:                   # 60%以上在下滑
        return 'decelerating'
    elif pos >= len(changes) * 0.6:                 # 60%以上在增长
        return 'accelerating'
    elif abs(avg) < 0.03:                            # 平均变化率 < 3%
        return 'stable'
    else:
        return 'volatile'


def _calc_qoq_series(value_list: list) -> list:
    """
    计算所有相邻季度的环比增速序列

    Args:
        value_list: 数值序列 [latest, ..., oldest]，按时间倒序

    Returns:
        QoQ增速列表 [latest_qoq, q2_qoq, ...]，每个元素是百分比数字或None
        例如: [0.0, 26.0, 17.4] 表示Q3vsQ2=0%, Q2vsQ1=26%, Q1vsQ4=-17.4%
    """
    results = []
    for i in range(len(value_list) - 1):
        curr = value_list[i]
        prev = value_list[i + 1]
        if curr is not None and prev is not None and prev != 0:
            pct = round((curr - prev) / abs(prev) * 100, 2)
            results.append(pct)
        else:
            results.append(None)
    return results


def _analyze_qoq_momentum(qoq_series: list) -> dict:
    """
    分析环比增速本身的变化趋势（增速的加速/放缓）

    Args:
        qoq_series: 环比增速列表 [latest, ...]

    Returns:
        dict: {
            'latest_qoq': float,       # 最新环比增速
            'avg_qoq': float,           # 平均环比增速
            'momentum': str,            # accelerating/stable/decelerating/volatile
            'description': str            # 描述文字
        }
    """
    valid = [x for x in qoq_series if x is not None]
    if len(valid) < 1:
        return {'momentum': 'insufficient_data', 'latest_qoq': None,
                'avg_qoq': None, 'description': '数据不足'}

    latest_qoq = valid[0]
    avg_qoq = round(sum(valid) / len(valid), 2)

    if len(valid) >= 2:
        # 比较最近增速 vs 前期平均增速，看增速是否在扩大
        recent = valid[:min(3, len(valid))]
        if len(recent) >= 2:
            earlier_avg = sum(recent[1:]) / len(recent[1:])
            delta = latest_qoq - earlier_avg

            if latest_qoq > 0 and delta > 2:
                momentum = 'accelerating'
                desc = f"环比增速{latest_qoq}%持续扩大，成长加速中"
            elif latest_qoq > 0 and delta > -2:
                momentum = 'stable_positive'
                desc = f"环比增速{latest_qoq}%保持稳定"
            elif latest_qoq > 0 and delta < -2:
                momentum = 'decelerating'
                desc = f"环比增速{latest_qoq}%但增速在放缓"
            elif latest_qoq < 0:
                momentum = 'negative'
                desc = f"环比下降{abs(latest_qoq)}%，警惕业绩下滑"
            else:
                momentum = 'volatile'
                desc = f"环比增速波动较大"
        else:
            momentum = 'stable_positive'
            desc = f"环比增速{latest_qoq}%"
    else:
        momentum = 'stable_positive'
        desc = f"环比增速{latest_qoq}%"

    return {
        'momentum': momentum,
        'latest_qoq': latest_qoq,
        'avg_qoq': avg_qoq,
        'description': desc,
        'qoq_series': qoq_series[:5]  # 保留最近5个QoQ增速
    }
