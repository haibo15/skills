"""
技术分析师 (Technical Analyst)
===============================
获取指定股票的K线数据，计算技术指标，给出技术分析结论。

使用方法：
    sessions_spawn(
        runtime="subagent",
        task="使用技术分析师角色分析 腾讯控股(0700.HK)，股票代码 0700.HK",
        env={"TUSHARE_TOKEN": "你的token"}
    )
"""

import os
import sys
import json
import tushare as ts
import numpy as np
from datetime import datetime, timedelta

from agents.shared.business_profile_loader import truncate_profile_md

TUSHARE_TOKEN = os.environ.get("TUSHARE_TOKEN", "")


def format_ts_code(code: str) -> str:
    """将简化股票代码转换为Tushare格式"""
    code = code.strip().upper()
    if any(code.endswith(x) for x in ['.SH', '.SZ', '.HK', '.US']):
        return code
    if code.startswith('6') or code.startswith('9'):
        return code + '.SH'
    return code + '.SZ'  # 默认深交所


def calculate_ma(prices: list, period: int) -> float:
    """计算简单移动平均"""
    if len(prices) < period:
        return None
    return round(np.mean(prices[-period:]), 2)


def calculate_macd(prices: list, fast=12, slow=26, signal=9):
    """
    计算 MACD 指标
    Returns: (DIF, DEA, MACD_histogram)
    """
    if len(prices) < slow:
        return None, None, None
    
    prices_series = pd_series(prices)
    ema_fast = prices_series.ewm(span=fast, adjust=False).mean()
    ema_slow = prices_series.ewm(span=slow, adjust=False).mean()
    
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=signal, adjust=False).mean()
    macd_hist = (dif - dea) * 2
    
    return round(float(dif.iloc[-1]), 4), round(float(dea.iloc[-1]), 4), round(float(macd_hist.iloc[-1]), 4)


def calculate_rsi(prices: list, period: int = 14) -> float:
    """计算 RSI 指标"""
    if len(prices) < period + 1:
        return None
    
    prices_series = pd_series(prices)
    delta = prices_series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    return round(float(rsi.iloc[-1]), 2)


def calculate_kdj(highs: list, lows: list, closes: list, period: int = 9):
    """
    计算 KDJ 随机指标
    Returns: (K, D, J)
    """
    if len(closes) < period:
        return None, None, None
    
    high_series = pd_series(highs)
    low_series = pd_series(lows)
    close_series = pd_series(closes)
    
    lowest_low = low_series.rolling(window=period).min()
    highest_high = high_series.rolling(window=period).max()
    
    rsv = (close_series - lowest_low) / (highest_high - lowest_low) * 100
    K = rsv.ewm(com=2, adjust=False).mean()
    D = K.ewm(com=2, adjust=False).mean()
    J = 3 * K - 2 * D
    
    return round(float(K.iloc[-1]), 2), round(float(D.iloc[-1]), 2), round(float(J.iloc[-1]), 2)


def calculate_boll(prices: list, period: int = 20, std_dev: int = 2):
    """
    计算布林带
    Returns: (upper, middle, lower)
    """
    if len(prices) < period:
        return None, None, None
    
    prices_series = pd_series(prices)
    middle = prices_series.rolling(window=period).mean()
    std = prices_series.rolling(window=period).std()
    
    upper = middle + std_dev * std
    lower = middle - std_dev * std
    
    return round(float(upper.iloc[-1]), 2), round(float(middle.iloc[-1]), 2), round(float(lower.iloc[-1]), 2)


def pd_series(data: list):
    """转换为 pandas Series"""
    import pandas as pd
    return pd.Series(data)


def get_technical_data(stock_code: str, period: str = "daily", business_profile_md: str = ""):
    """
    获取技术分析数据
    
    Args:
        stock_code: 股票代码
        period: daily / weekly / monthly
        business_profile_md: Phase0 公司业务档案（供展示/LLM，不参与指标计算）
    """
    if not TUSHARE_TOKEN:
        return {"error": "TUSHARE_TOKEN 未设置"}
    
    ts.set_token(TUSHARE_TOKEN)
    pro = ts.pro_api()
    
    # 转换股票代码格式
    ts_code = format_ts_code(stock_code)
    
    # 确定时间范围
    end_date = datetime.now().strftime("%Y%m%d")
    if period == "daily":
        start_date = (datetime.now() - timedelta(days=250)).strftime("%Y%m%d")
        trade_cal = pro.trade_cal(exchange="SSE", start_date=start_date, end_date=end_date)
    elif period == "weekly":
        start_date = (datetime.now() - timedelta(days=250 * 5)).strftime("%Y%m%d")
    else:
        start_date = (datetime.now() - timedelta(days=250 * 12)).strftime("%Y%m%d")
    
    result = {
        "stock_code": ts_code,
        "period": period,
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    try:
        # 获取K线数据
        if ts_code.endswith(".HK"):
            # 港股
            df = pro.hk_daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        else:
            # A股
            df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        
        if df is None or len(df) == 0:
            result["error"] = "无K线数据"
            return result
        
        # 按日期排序
        df = df.sort_values("trade_date")
        
        # 提取数据
        closes = df["close"].tolist()
        volumes = df["vol"].tolist()
        highs = df["high"].tolist()
        lows = df["low"].tolist()
        dates = df["trade_date"].tolist()
        
        # 与 Tushare 日线最后一根 K 的收盘价一致 = 最近一个交易日的官方收盘（非盘中实时）
        current_price = closes[-1]
        current_date = dates[-1]
        
        # 计算均线
        ma5 = calculate_ma(closes, 5)
        ma10 = calculate_ma(closes, 10)
        ma20 = calculate_ma(closes, 20)
        ma60 = calculate_ma(closes, 60)
        ma120 = calculate_ma(closes, 120)
        ma250 = calculate_ma(closes, 250) if len(closes) >= 250 else None
        
        # 计算 MACD
        dif, dea, macd_hist = calculate_macd(closes)
        
        # 计算 RSI
        rsi6 = calculate_rsi(closes, 6)
        rsi14 = calculate_rsi(closes, 14)
        
        # 计算 KDJ
        k, d, j = calculate_kdj(highs, lows, closes)
        
        # 计算布林带
        boll_upper, boll_middle, boll_lower = calculate_boll(closes)
        
        # 量价分析
        avg_volume_20 = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
        current_volume_ratio = round(volumes[-1] / avg_volume_20, 2) if avg_volume_20 > 0 else 1.0
        
        # MA 排列判断
        ma排列 = "多头排列" if (ma5 > ma10 > ma20 > ma60) else \
                 "空头排列" if (ma5 < ma10 < ma20 < ma60) else \
                 "混乱排列"
        
        # MACD 信号判断
        if dif and dea:
            if dif > dea and macd_hist > 0:
                macd_signal = "金叉（强势）"
            elif dif > dea:
                macd_signal = "金叉（弱势）"
            elif dif < dea and macd_hist < 0:
                macd_signal = "死叉（弱势）"
            else:
                macd_signal = "死叉（强势）"
        else:
            macd_signal = "数据不足"
        
        # RSI 信号判断
        if rsi14:
            if rsi14 > 75:
                rsi_signal = f"{rsi14}（超买，注意风险）"
            elif rsi14 < 30:
                rsi_signal = f"{rsi14}（超卖，可能反弹）"
            else:
                rsi_signal = f"{rsi14}（正常区间）"
        else:
            rsi_signal = "数据不足"
        
        # 布林带位置
        if boll_upper and current_price:
            boll_position = (current_price - boll_lower) / (boll_upper - boll_lower) if boll_upper != boll_lower else 0.5
            if boll_position > 0.9:
                boll_signal = "上轨压力，警惕回调"
            elif boll_position < 0.1:
                boll_signal = "下轨支撑，关注反弹"
            else:
                boll_signal = f"布林中轨附近（{int(boll_position*100)}%位置）"
        else:
            boll_signal = "数据不足"
        
        # 计算支撑位和压力位（简单方法：近20日高低点）
        recent_highs = sorted(highs[-20:], reverse=True)[:3]
        recent_lows = sorted(lows[-20:])[:3]
        
        result["data"] = {
            "current_price": current_price,
            "current_date": current_date,
            "period": period,
            "ma": {
                "ma5": ma5,
                "ma10": ma10,
                "ma20": ma20,
                "ma60": ma60,
                "ma120": ma120,
                "ma250": ma250
            },
            "ma排列": ma排列,
            "macd": {
                "DIF": dif,
                "DEA": dea,
                "histogram": macd_hist,
                "signal": macd_signal
            },
            "rsi": {
                "rsi6": rsi6,
                "rsi14": rsi14,
                "signal": rsi_signal
            },
            "kdj": {
                "K": k,
                "D": d,
                "J": j,
                "signal": f"K={k}, D={d}, J={j}" if k else "数据不足"
            },
            "boll": {
                "upper": boll_upper,
                "middle": boll_middle,
                "lower": boll_lower,
                "signal": boll_signal
            },
            "volume": {
                "avg_volume_20": round(avg_volume_20, 0),
                "current_volume": volumes[-1],
                "volume_ratio": current_volume_ratio,
                "analysis": "放量" if current_volume_ratio > 1.3 else "缩量" if current_volume_ratio < 0.7 else "正常"
            },
            "key_levels": {
                "recent_highs_3": recent_highs,
                "recent_lows_3": recent_lows
            }
        }
        
        result["success"] = True
        if business_profile_md and business_profile_md.strip():
            result["business_profile_context"] = truncate_profile_md(business_profile_md)
        
    except Exception as e:
        result["error"] = str(e)
        result["success"] = False
    
    return result


def main(stock_code: str, period: str = "daily"):
    """
    主函数
    """
    print(f"📈 技术分析师启动，分析股票: {stock_code} ({period})")
    print("=" * 50)
    
    data = get_technical_data(stock_code, period)
    
    if not data.get("success", False):
        print(f"❌ 数据获取失败: {data.get('error', '未知错误')}")
        return
    
    td = data["data"]
    
    print(f"当前价格: {td['current_price']} (日期: {td['current_date']})")
    print("-" * 50)
    
    print("📊 均线系统：")
    ma = td["ma"]
    print(f"  MA5={ma['ma5']}, MA10={ma['ma10']}, MA20={ma['ma20']}")
    print(f"  MA60={ma['ma60']}, MA120={ma['ma120']}, MA250={ma['ma250']}")
    print(f"  均线排列: {td['ma排列']}")
    print("-" * 50)
    
    macd = td["macd"]
    print(f"MACD: DIF={macd['DIF']}, DEA={macd['DEA']}, Hist={macd['histogram']}")
    print(f"  信号: {macd['signal']}")
    print("-" * 50)
    
    rsi = td["rsi"]
    print(f"RSI: RSI6={rsi['rsi6']}, RSI14={rsi['rsi14']}")
    print(f"  信号: {rsi['signal']}")
    print("-" * 50)
    
    kdj = td["kdj"]
    print(f"KDJ: {kdj['signal']}")
    print("-" * 50)
    
    boll = td["boll"]
    print(f"BOLL: 上轨={boll['upper']}, 中轨={boll['middle']}, 下轨={boll['lower']}")
    print(f"  信号: {boll['signal']}")
    print("-" * 50)
    
    vol = td["volume"]
    print(f"成交量: 20日均值={vol['avg_volume_20']}, 当日={vol['current_volume']}")
    print(f"  量比={vol['volume_ratio']}, {vol['analysis']}")
    print("-" * 50)
    
    levels = td["key_levels"]
    print(f"近期高点: {levels['recent_highs_3']}")
    print(f"近期低点: {levels['recent_lows_3']}")
    print("=" * 50)
    
    return data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python technical_analyst.py <stock_code> [period]")
        print("示例: python technical_analyst.py 600519 daily")
        sys.exit(1)
    
    stock_code = sys.argv[1]
    period = sys.argv[2] if len(sys.argv) > 2 else "daily"
    
    main(stock_code, period)
