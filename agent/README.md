# JC AI Trading Agent 1.0 — Paper Trading MVP

Independent BTC paper-trading module for JC Trading Terminal.

## Safety boundary
- Paper trading only. No Hyperliquid exchange endpoint is called.
- Market data is read from Hyperliquid public /info endpoint.
- GPT-6.3 Astra is optional analysis only and is called only when requested. It cannot place, approve, or modify orders.
- The deterministic risk engine is the only component allowed to accept a paper order.
- Initial paper equity is €10, no leverage, maximum planned loss per trade is 0.5% of equity.
- One open position at a time. Simulated stop/target checks run when market data is refreshed.

## Run locally
1. Create a virtual environment: python -m venv .venv && source .venv/bin/activate
2. Install: pip install -r agent/requirements.txt
3. Copy agent/.env.example to .env and optionally add OPENAI_API_KEY.
4. Start: uvicorn app.main:app --app-dir agent --reload
5. API docs: http://127.0.0.1:8000/docs
6. Serve dashboard: python -m http.server 5500 --directory agent/dashboard, then open http://127.0.0.1:5500

## Endpoints
- GET /health
- GET /api/v1/market/BTC
- GET /api/v1/signals/BTC
- POST /api/v1/ai/explain/BTC (on-demand; consumes API usage)
- GET /api/v1/paper/account
- GET /api/v1/paper/positions
- POST /api/v1/paper/orders
- POST /api/v1/paper/positions/{position_id}/close

## Paper order example
{"side":"LONG","allocation_pct":50,"stop_loss_pct":1.0,"take_profit_pct":2.0}

Position sizing is calculated from risk budget / stop distance, capped at 100% of equity. v1 allows one open position, no leverage, and a maximum planned loss of 0.5% of equity. Stops are simulated using the mark price observed during a market refresh; they are not exchange-native orders and can miss gaps between refreshes.

## Next milestones
WebSocket market stream, mark-to-market, CVD/order-book confirmations, walk-forward backtests, fee/slippage simulation, authenticated deployment, then separately gated testnet adapter. Mainnet execution is out of scope for v1.0.
