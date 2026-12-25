"""Read-only order-flow metrics from Hyperliquid public snapshots.

Trade delta is calculated only over the returned recent-trades sample. It is
not a persistent cumulative volume delta (CVD); that requires a stored stream.
"""
from __future__ import annotations


def _levels_notional(levels: list[dict], depth: int) -> float:
    return sum(float(row["px"]) * float(row["sz"]) for row in levels[:depth])


def calculate_order_flow(book: dict, trades: list[dict], depth: int = 10) -> dict:
    if depth < 1:
        raise ValueError("depth must be at least 1")

    sides = book.get("levels") or [[], []]
    if len(sides) != 2:
        raise ValueError("Order book must contain bid and ask sides")
    bids, asks = sides
    bid_depth = _levels_notional(bids, depth)
    ask_depth = _levels_notional(asks, depth)
    total_depth = bid_depth + ask_depth
    imbalance = (bid_depth - ask_depth) / total_depth if total_depth else 0.0

    best_bid = float(bids[0]["px"]) if bids else None
    best_ask = float(asks[0]["px"]) if asks else None
    mid = (best_bid + best_ask) / 2 if best_bid is not None and best_ask is not None else None
    spread_bps = ((best_ask - best_bid) / mid * 10_000) if mid else None

    buy_base = sell_base = buy_quote = sell_quote = 0.0
    valid_trades = 0
    for trade in trades:
        side = trade.get("side")
        if side not in ("B", "A"):
            continue
        px, sz = float(trade["px"]), float(trade["sz"])
        if px <= 0 or sz < 0:
            continue
        valid_trades += 1
        if side == "B":
            buy_base += sz
            buy_quote += px * sz
        else:
            sell_base += sz
            sell_quote += px * sz

    return {
        "book_time_ms": book.get("time"),
        "depth_levels": depth,
        "bid_depth_quote": bid_depth,
        "ask_depth_quote": ask_depth,
        "book_imbalance": imbalance,
        "best_bid": best_bid,
        "best_ask": best_ask,
        "spread_bps": spread_bps,
        "recent_trade_count": valid_trades,
        "recent_buy_volume_base": buy_base,
        "recent_sell_volume_base": sell_base,
        "recent_delta_base": buy_base - sell_base,
        "recent_delta_quote": buy_quote - sell_quote,
        "delta_scope": "returned_recent_trades_sample_only",
        "cumulative_cvd_available": False,
    }
