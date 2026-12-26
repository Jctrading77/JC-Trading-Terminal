"""Local, read-only order-flow aggregation for Hyperliquid trades.

CVD is accumulated only from trades captured by this application. It is not
backfilled from recentTrades and therefore starts at the first stored trade.
"""
import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = os.getenv("ORDER_FLOW_DB_PATH", "./agent/order_flow.db")


def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or DEFAULT_DB_PATH)
    if str(path.parent) not in ("", "."):
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_order_flow_db(db_path: str | Path | None = None) -> None:
    """Create the local trade ledger. Safe to call repeatedly."""
    with _connect(db_path) as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS order_flow_trades (
                coin TEXT NOT NULL,
                trade_id TEXT NOT NULL,
                side TEXT NOT NULL CHECK(side IN ('B', 'A')),
                price REAL NOT NULL CHECK(price > 0),
                size REAL NOT NULL CHECK(size > 0),
                time_ms INTEGER NOT NULL,
                signed_size REAL NOT NULL,
                signed_notional REAL NOT NULL,
                PRIMARY KEY (coin, trade_id)
            )
            """
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_order_flow_time "
            "ON order_flow_trades (coin, time_ms)"
        )


def normalize_trade(trade: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize one Hyperliquid recentTrades/WebSocket trade."""
    try:
        coin = str(trade["coin"]).upper()
        side = str(trade["side"]).upper()
        price = float(trade["px"])
        size = float(trade["sz"])
        timestamp_ms = int(trade["time"])
        trade_id = str(trade["tid"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid Hyperliquid trade: {exc}") from exc

    if not coin or side not in {"B", "A"}:
        raise ValueError("Trade must include a coin and side B (buy) or A (sell)")
    if price <= 0 or size <= 0 or timestamp_ms <= 0 or not trade_id:
        raise ValueError("Trade price, size, timestamp and id must be positive/non-empty")

    sign = 1.0 if side == "B" else -1.0
    return {
        "coin": coin,
        "trade_id": trade_id,
        "side": side,
        "price": price,
        "size": size,
        "time_ms": timestamp_ms,
        "signed_size": sign * size,
        "signed_notional": sign * price * size,
    }


def record_trade(
    trade: dict[str, Any], db_path: str | Path | None = None
) -> bool:
    """Persist one trade; return False when its coin/tid was already stored."""
    normalized = normalize_trade(trade)
    init_order_flow_db(db_path)
    with _connect(db_path) as db:
        cursor = db.execute(
            """
            INSERT OR IGNORE INTO order_flow_trades
            (coin, trade_id, side, price, size, time_ms, signed_size, signed_notional)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                normalized["coin"], normalized["trade_id"], normalized["side"],
                normalized["price"], normalized["size"], normalized["time_ms"],
                normalized["signed_size"], normalized["signed_notional"],
            ),
        )
        return cursor.rowcount == 1


def get_cvd_summary(
    coin: str = "BTC",
    since_ms: int | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return locally accumulated CVD; optional since_ms starts a rolling window."""
    init_order_flow_db(db_path)
    query = (
        "SELECT COUNT(*) AS trade_count, "
        "COALESCE(SUM(CASE WHEN side='B' THEN size ELSE 0 END), 0) AS buy_volume, "
        "COALESCE(SUM(CASE WHEN side='A' THEN size ELSE 0 END), 0) AS sell_volume, "
        "COALESCE(SUM(signed_size), 0) AS cvd_btc, "
        "COALESCE(SUM(signed_notional), 0) AS cvd_usd, "
        "MAX(time_ms) AS last_trade_time_ms "
        "FROM order_flow_trades WHERE coin=?"
    )
    params: list[Any] = [coin.upper()]
    if since_ms is not None:
        query += " AND time_ms >= ?"
        params.append(int(since_ms))

    with _connect(db_path) as db:
        row = db.execute(query, params).fetchone()

    buy_volume = float(row["buy_volume"])
    sell_volume = float(row["sell_volume"])
    return {
        "coin": coin.upper(),
        "trade_count": int(row["trade_count"]),
        "buy_volume_btc": buy_volume,
        "sell_volume_btc": sell_volume,
        "delta_btc": float(row["cvd_btc"]),
        "cvd_btc": float(row["cvd_btc"]),
        "cvd_usd": float(row["cvd_usd"]),
        "last_trade_time_ms": row["last_trade_time_ms"],
        "window_start_ms": int(since_ms) if since_ms is not None else None,
        "coverage": "local_capture_only",
        "note": "CVD starts with the first trade stored locally; no historical backfill.",
    }


def get_cvd_series(
    coin: str = "BTC",
    since_ms: int,
    bucket_seconds: int = 60,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return time-bucketed local trade delta and cumulative CVD."""
    if bucket_seconds < 1:
        raise ValueError("bucket_seconds must be positive")
    bucket_ms = int(bucket_seconds) * 1000
    with _connect(db_path) as db:
        rows = db.execute(
            """
            SELECT (time_ms / ?) * ? AS bucket_ms,
                   SUM(signed_size) AS delta_btc,
                   COUNT(*) AS trade_count
            FROM order_flow_trades
            WHERE coin = ? AND time_ms >= ?
            GROUP BY bucket_ms
            ORDER BY bucket_ms ASC
            """,
            (bucket_ms, bucket_ms, coin.upper(), int(since_ms)),
        ).fetchall()

    cumulative = 0.0
    points = []
    for row in rows:
        delta = float(row["delta_btc"] or 0.0)
        cumulative += delta
        points.append({
            "timestamp_ms": int(row["bucket_ms"]),
            "delta_btc": delta,
            "cvd_btc": cumulative,
            "trade_count": int(row["trade_count"]),
        })
    return {
        "coin": coin.upper(),
        "bucket_seconds": int(bucket_seconds),
        "coverage": "local_capture_only",
        "points": points,
        "note": "Series starts with locally captured trades; no historical backfill.",
    }
