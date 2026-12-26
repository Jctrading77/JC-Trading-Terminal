"""Deterministic baseline momentum strategy. Not a profitability claim."""
def ema(values: list[float], period: int):
    if len(values) < period: return None
    alpha = 2 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]: result = alpha * value + (1 - alpha) * result
    return result

def rsi(values: list[float], period: int = 14):
    if len(values) <= period: return None
    gains, losses = [], []
    for before, after in zip(values[-period-1:-1], values[-period:]):
        change = after - before
        gains.append(max(change, 0)); losses.append(max(-change, 0))
    avg_gain, avg_loss = sum(gains)/period, sum(losses)/period
    if avg_loss == 0: return 100.0
    return 100 - (100 / (1 + avg_gain / avg_loss))

def generate_momentum_signal(candles: list[dict], coin: str = "BTC") -> dict:
    closes = [float(c["close"]) for c in candles]
    if len(closes) < 50:
        return {"coin":coin,"signal":"WAIT","confidence":None,"confidence_status":"not_calibrated","reason":"Insufficient candle history; need at least 50 candles.","indicators":{},"strategy":"momentum-v1","execution_allowed":False}
    e20, e50, current_rsi = ema(closes,20), ema(closes,50), rsi(closes)
    last = closes[-1]
    if last > e20 > e50 and 52 <= current_rsi <= 70:
        direction, reason = "LONG", "Price above EMA20 and EMA50, EMA20 above EMA50, RSI confirms positive momentum."
    elif last < e20 < e50 and 30 <= current_rsi <= 48:
        direction, reason = "SHORT", "Price below EMA20 and EMA50, EMA20 below EMA50, RSI confirms negative momentum."
    else:
        direction, reason = "WAIT", "Momentum conditions are not aligned."
    return {"coin":coin,"signal":direction,"confidence":None,"confidence_status":"not_calibrated","reason":reason,
            "indicators":{"last":last,"ema20":e20,"ema50":e50,"rsi14":current_rsi},
            "strategy":"momentum-v1","execution_allowed":False}
