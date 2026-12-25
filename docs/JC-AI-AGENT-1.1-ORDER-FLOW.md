# JC AI Agent 1.1 — Order Flow milestone

## Added
- Read-only Hyperliquid L2 order-book snapshot via `l2Book`.
- Recent public trades via `recentTrades`.
- Top-N bid/ask quote-depth totals, normalized book imbalance, best bid/ask and spread in basis points.
- Recent aggressor-side buy/sell volume and signed base/quote delta.
- API endpoint: `GET /api/v1/orderflow/BTC`.

## Important interpretation boundary
The HTTP `recentTrades` response is a bounded recent sample. Its signed delta is **not** a persistent cumulative volume delta (CVD). The API explicitly reports `cumulative_cvd_available: false`. A true rolling CVD requires a continuously collected trade stream, durable timestamp/trade-ID deduplication, and persistence across restarts. Similarly, an L2 snapshot is not a historical liquidity heatmap; that requires storing successive snapshots or consuming a WebSocket stream.

All endpoints in this milestone are public read-only market-data calls. No exchange order endpoint, wallet, signing key, or live execution path is added. Paper trading remains unchanged.
