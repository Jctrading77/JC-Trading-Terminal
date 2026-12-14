# JC Trading Terminal

Trading terminal project.

## JC Trading Terminal 3.0 — test branch

- Development branch: `jc-terminal-3.0-dev`
- Preview purpose: isolated testing; do not merge into `main` until validated.
- Entry point: `index.html`
- Hosting: Vercel Git integration, using the repository root (`./`) and the `Other` preset.
- This branch contains the Liquidity Depth panel and the informational Quantum Risk Monitor.

The market-data panels still require functional validation in a browser, including mobile Safari. Displayed market values must be checked against the live data provider before relying on them.

## JC AI Analyst — GroqCloud

- Quantum Intelligence includes the JC AI Analyst interface.
- Server-side proxy: `api/ai-analysis.js`; the Groq API key is never exposed to the browser.
- Cloud access uses GroqCloud Free Plan and the fixed `openai/gpt-oss-120b` model.
- Free Plan limits apply; no paid upgrade or payment method is required to begin. Requests stop when rate limits are reached.
- Setup, security limits and the optional future Mac/FreeLLMAPI phase: [`docs/groq-setup.md`](docs/groq-setup.md).
- Add `GROQ_API_KEY` only as an encrypted Vercel Preview environment variable. Never commit secrets.
