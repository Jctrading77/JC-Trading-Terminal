# JC AI Trading Agent 1.0 — Paper Trading MVP

Independent BTC paper-trading module for JC Trading Terminal.

## Safety boundary
- Paper trading only. No Hyperliquid exchange endpoint is called.
- Market data is read from Hyperliquid public /info endpoint.
- GPT-6.3 Astra is optional analysis only. It cannot place, approve, or modify orders.
- The deterministic risk engine is the only component allowed to accept a paper order.
- Initial paper equity is €10, no leverage, maximum planned loss per trade is 0.5% of equity.

## Run locally
1. Create a virtual environment: python -m venv .venv && source .venv/bin/activate
2. Install: pip install -r agent/requirements.txt
3. Copy agent/.env.example to .env and optionally add OPENAI_API_KEY.
4. Start: uvicorn app.main:app --app-dir agent --reload
5. API docs: http://127.0.0.1:8000/docs

## Endpoints
- GET /health
- GET /api/v1/market/BTC
- GET /api/v1/signals/BTC
- GET /api/v1/paper/account
- GET /api/v1/paper/positions
- POST /api/v1/paper/orders
- POST /api/v1/paper/positions/{position_id}/close

## Paper order example
{"side":"LONG","allocation_pct":50,"stop_loss_pct":1.0,"take_profit_pct":2.0}

Position sizing is calculated from risk budget / stop distance, capped at 100% of equity. No leverage is modelled.

## Next milestones
WebSocket market stream, mark-to-market, CVD/order-book confirmations, walk-forward backtests, fee/slippage simulation, authenticated deployment, then separately gated testnet adapter. Mainnet execution is out of scope for v1.0.
