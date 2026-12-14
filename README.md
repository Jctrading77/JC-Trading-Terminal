# JC Trading Terminal

Trading terminal project.

## JC Trading Terminal 3.0 — test branch

- Development branch: `jc-terminal-3.0-dev`
- Preview purpose: isolated testing; do not merge into `main` until validated.
- Entry point: `index.html`
- Hosting: Vercel Git integration, using the repository root (`./`) and the `Other` preset.
- This branch contains the Liquidity Depth panel and the informational Quantum Risk Monitor.

The market-data panels still require functional validation in a browser, including mobile Safari. Displayed market values must be checked against the live data provider before relying on them.

## JC AI Analyst — Vercel AI Gateway

- Quantum Intelligence includes the JC AI Analyst interface.
- Server-side proxy: `api/ai-analysis.js`; credentials are never exposed to the browser.
- Cloud access uses Vercel AI Gateway and a server-side OIDC token.
- The initial model is fixed to `openai/gpt-oss-120b`, eligible for Vercel's free-credit tier; usage is limited by the available free credits and model rate limits.
- Setup, safety limits and the optional future Mac/FreeLLMAPI phase: [`docs/ai-gateway-setup.md`](docs/ai-gateway-setup.md).
- Do not purchase or auto-reload credits. When free credits are exhausted, requests should stop rather than switch to paid models.
