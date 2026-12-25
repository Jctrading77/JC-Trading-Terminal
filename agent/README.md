# JC AI Trading Agent 1.1 — Local-first Paper Trading

Independent BTC analysis and paper-trading module for JC Trading Terminal.

## Safety boundary
- Paper trading only. No Hyperliquid exchange order endpoint is called.
- Market data is read from Hyperliquid public /info endpoint.
- Local Ollama is the default AI provider; prompts and market snapshots are sent only to the local Ollama service on 127.0.0.1.
- Optional OpenAI commentary is available only when explicitly selected with AI_PROVIDER=openai and an API key is configured; API usage may incur charges.
- AI commentary is advisory only. It cannot place, approve, or modify orders.
- The deterministic risk engine is the only component allowed to accept a paper order.
- Initial paper equity is €10, no leverage, maximum planned loss per trade is 0.5% of equity.
- One open position at a time. Simulated stop/target checks run when market data is refreshed.

## Local setup — macOS Apple Silicon
1. Install Ollama from https://ollama.com/download/mac and open the app.
2. In Terminal, download the model: `ollama pull qwen3:4b`.
3. Create and activate a Python environment:
   `python3 -m venv .venv && source .venv/bin/activate`
4. Install dependencies: `pip install -r agent/requirements.txt`.
5. Copy configuration: `cp agent/.env.example .env`.
6. Start the API from the repository root:
   `uvicorn app.main:app --app-dir agent --host 127.0.0.1 --port 8000`.
7. In another Terminal window, serve the dashboard:
   `python3 -m http.server 5500 --bind 127.0.0.1 --directory agent/dashboard`.
8. Open http://127.0.0.1:5500. API docs: http://127.0.0.1:8000/docs.

## AI configuration
- Free/local default: `AI_PROVIDER=ollama`, `OLLAMA_MODEL=qwen3:4b`.
- Optional paid API: set `AI_PROVIDER=openai` and configure `OPENAI_API_KEY`.
- Disable commentary: `AI_PROVIDER=disabled`.
- Local status: `GET /api/v1/ai/status`.
- On-demand explanation: `POST /api/v1/ai/explain/BTC`.

Ollama must be running locally. The app binds to localhost by default; do not expose this unauthenticated MVP to a public network.

## Endpoints
- GET /health
- GET /api/v1/market/BTC
- GET /api/v1/signals/BTC
- GET /api/v1/orderflow/BTC — read-only L2 depth, spread, book imbalance and recent aggressor trade delta
- GET /api/v1/ai/status
- POST /api/v1/ai/explain/BTC (on-demand)
- GET /api/v1/paper/account
- GET /api/v1/paper/positions
- POST /api/v1/paper/orders
- POST /api/v1/paper/positions/{position_id}/close

## Order-flow interpretation
The HTTP `recentTrades` endpoint returns a bounded recent sample. Its signed trade delta is not a persistent cumulative volume delta (CVD). The API explicitly labels this as sample-only and sets `cumulative_cvd_available=false`. True rolling CVD and a liquidity heatmap require continuous WebSocket collection, trade-ID/timestamp deduplication and persistence. See `docs/JC-AI-AGENT-1.1-ORDER-FLOW.md`.

## Paper order example
`{"side":"LONG","allocation_pct":50,"stop_loss_pct":1.0,"take_profit_pct":2.0}`

Position sizing is calculated from risk budget / stop distance, capped at 100% of equity. v1 allows one open paper position, no leverage, and a maximum planned loss of 0.5% of equity. Stops are simulated using the mark price observed during a market refresh; they are not exchange-native orders and can miss gaps between refreshes.

## Next milestones
WebSocket market stream, persistent CVD and L2 history, mark-to-market, walk-forward backtests, fee/slippage simulation, authenticated deployment, then separately gated testnet adapter. Mainnet execution is out of scope.
