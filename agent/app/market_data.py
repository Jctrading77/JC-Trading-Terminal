"""Read-only public market data adapter for Hyperliquid."""
from __future__ import annotations
import time
import httpx

INFO_URL = "https://api.hyperliquid.xyz/info"

async def _post(payload: dict):
    async with httpx.AsyncClient(timeout=12.0) as client:
        response = await client.post(INFO_URL, json=payload)
        response.raise_for_status()
        return response.json()

async def get_market_snapshot(coin: str = "BTC") -> dict:
    meta, contexts = await _post({"type": "metaAndAssetCtxs"})
    universe = meta.get("universe", [])
    index = next((i for i, item in enumerate(universe) if item.get("name") == coin), None)
    if index is None:
        raise ValueError(f"Unknown Hyperliquid perpetual: {coin}")
    ctx = contexts[index]
    return {
        "coin": coin, "mark_price": float(ctx.get("markPx") or 0),
        "oracle_price": float(ctx.get("oraclePx") or 0),
        "funding_rate": float(ctx.get("funding") or 0),
        "open_interest": float(ctx.get("openInterest") or 0),
        "day_notional_volume": float(ctx.get("dayNtlVlm") or 0),
        "previous_day_price": float(ctx.get("prevDayPx") or 0),
        "timestamp_ms": int(time.time() * 1000),
        "source": "Hyperliquid public info API",
    }

async def get_order_book(coin: str = "BTC") -> dict:
    """Return a public L2 snapshot (up to 20 levels per side)."""
    return await _post({"type": "l2Book", "coin": coin})

async def get_recent_trades(coin: str = "BTC") -> list[dict]:
    """Return the recent public trade sample; not a historical trade stream."""
    data = await _post({"type": "recentTrades", "coin": coin})
    if not isinstance(data, list):
        raise ValueError("Unexpected recentTrades response")
    return data

async def get_candles(coin: str = "BTC", interval: str = "15m", lookback_hours: int = 72) -> list[dict]:
    end = int(time.time() * 1000)
    start = end - lookback_hours * 60 * 60 * 1000
    data = await _post({"type":"candleSnapshot","req":{"coin":coin,"interval":interval,"startTime":start,"endTime":end}})
    return [{"time":int(r["t"]),"open":float(r["o"]),"high":float(r["h"]),"low":float(r["l"]),"close":float(r["c"]),"volume":float(r["v"])} for r in data]
