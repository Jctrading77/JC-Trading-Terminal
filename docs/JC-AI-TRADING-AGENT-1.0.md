# JC AI Trading Agent 1.0 — Architecture Decision Record

Initial market: BTC perpetual market data on Hyperliquid  
AI model: OpenAI gpt-6.3-astra via Responses API  
Operating mode: Hybrid, paper-only  
Starting paper equity: EUR 10  
Leverage: Disabled

## Architecture
1. Market Data Adapter — read-only Hyperliquid public Info API.
2. Strategy Engine — deterministic BTC 15m EMA20/EMA50 + RSI baseline.
3. AI Analysis — optional Astra commentary; no tools or order permissions.
4. Risk Engine — hard-coded maximum planned loss of 0.5% of paper equity.
5. Paper Execution — SQLite-backed simulated positions and P&L.

## Non-negotiable safety properties
- No exchange order endpoint or private key integration in v1.
- The AI model cannot create, approve, or close positions.
- All paper orders pass deterministic risk validation.
- No leverage; maximum allocation is capped at paper equity.
- API key is server-side only and must never be committed.
- Dashboard states PAPER ONLY and LIVE OFF.

## Known v1 limitations
- Candle-based momentum only; no CVD/order-book confirmation in signal logic yet.
- Astra commentary is optional and is not required for deterministic signals.
- Paper positions open at current mark price; no realistic order-book slippage or fee model yet.
- Unrealized P&L and automatic stop/target monitoring are not yet implemented.
- No authentication; keep the API bound to localhost during local testing.

## Acceptance checklist
- Health endpoint returns PAPER_ONLY and live_execution=false.
- BTC snapshot is fetched from the public Info API.
- Momentum endpoint returns WAIT when history is insufficient.
- Risk engine caps planned loss at 0.5% of equity.
- Paper order and close persist to SQLite.
- Dashboard never exposes secrets and never sends live orders.
- Tests pass before deployment.

Next iteration: WebSocket streaming, mark-to-market, fee/slippage simulation, CVD/order-book confirmation, backtesting, authenticated deployment. Testnet requires separate review; mainnet trading is out of scope for v1.
