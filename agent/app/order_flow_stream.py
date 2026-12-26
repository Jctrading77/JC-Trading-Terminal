"""Hyperliquid WebSocket trade collector for locally accumulated CVD.

This collector stores only trades observed after it starts. It does not backfill
historical trades and has no exchange order-placement functionality.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from typing import Any

import websockets

from .order_flow import record_trade

logger = logging.getLogger(__name__)
WS_URL = os.getenv("HYPERLIQUID_WS_URL", "wss://api.hyperliquid.xyz/ws")
COINS = tuple(
    coin.strip().upper()
    for coin in os.getenv("ORDER_FLOW_COINS", "BTC").split(",")
    if coin.strip()
)
_RECONNECT_SECONDS = 5.0

_STATUS: dict[str, Any] = {
    "running": False,
    "connected": False,
    "subscribed_coins": list(COINS),
    "received_trades": 0,
    "stored_trades": 0,
    "last_trade_time_ms": None,
    "last_error": None,
    "started_at_ms": None,
    "coverage": "local_capture_only",
}


def collector_status() -> dict[str, Any]:
    """Return a copy of the in-process collector status."""
    return {**_STATUS, "subscribed_coins": list(_STATUS["subscribed_coins"])}


async def _consume_messages(ws: Any) -> None:
    async for raw_message in ws:
        try:
            message = json.loads(raw_message)
        except (TypeError, json.JSONDecodeError):
            logger.warning("Ignoring malformed Hyperliquid WebSocket message")
            continue

        if message.get("channel") != "trades":
            continue

        trades = message.get("data", [])
        if not isinstance(trades, list):
            continue

        for trade in trades:
            if not isinstance(trade, dict):
                continue
            _STATUS["received_trades"] += 1
            try:
                inserted = record_trade(trade)
            except (ValueError, KeyError, TypeError) as exc:
                logger.warning("Ignoring invalid trade payload: %s", exc)
                continue
            if inserted:
                _STATUS["stored_trades"] += 1
                _STATUS["last_trade_time_ms"] = int(trade["time"])


async def run_trade_collector() -> None:
    """Connect, subscribe to trade feeds and reconnect after disconnects."""
    if not COINS:
        _STATUS["last_error"] = "No coins configured in ORDER_FLOW_COINS"
        return

    _STATUS["running"] = True
    _STATUS["started_at_ms"] = int(time.time() * 1000)
    _STATUS["last_error"] = None

    try:
        while True:
            try:
                async with websockets.connect(
                    WS_URL, ping_interval=20, ping_timeout=20, close_timeout=5
                ) as ws:
                    for coin in COINS:
                        await ws.send(json.dumps({
                            "method": "subscribe",
                            "subscription": {"type": "trades", "coin": coin},
                        }))
                    _STATUS["connected"] = True
                    _STATUS["last_error"] = None
                    await _consume_messages(ws)
                    raise ConnectionError("Hyperliquid WebSocket stream ended")
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                _STATUS["connected"] = False
                _STATUS["last_error"] = str(exc)[:300]
                logger.warning(
                    "Hyperliquid trade stream disconnected; reconnecting in %.0fs: %s",
                    _RECONNECT_SECONDS, exc,
                )
                await asyncio.sleep(_RECONNECT_SECONDS)
    finally:
        _STATUS["connected"] = False
        _STATUS["running"] = False
