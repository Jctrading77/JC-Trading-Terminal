"""Local-first AI commentary. Advisory only; no order permissions."""
import os
import httpx

def _provider() -> str:
    return os.getenv("AI_PROVIDER", "ollama").strip().lower()

async def ai_status() -> dict:
    provider = _provider()
    if provider == "disabled":
        return {"available": False, "provider": provider, "reason": "AI commentary disabled."}
    if provider == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        model = os.getenv("OLLAMA_MODEL", "qwen3:4b")
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{base_url}/api/tags")
                response.raise_for_status()
                payload = response.json()
            installed = [item.get("name", "") for item in payload.get("models", [])]
            model_present = any(name == model or name.startswith(model + ":") for name in installed)
            return {
                "available": model_present,
                "provider": provider,
                "model": model,
                "model_installed": model_present,
                "reason": None if model_present else f"Model {model} is not installed. Run: ollama pull {model}",
            }
        except (httpx.HTTPError, ValueError):
            return {
                "available": False,
                "provider": provider,
                "model": model,
                "reason": "Ollama is not reachable. Open the Ollama app and check that its local service is running.",
            }
    if provider == "openai":
        return {
            "available": bool(os.getenv("OPENAI_API_KEY")),
            "provider": provider,
            "model": os.getenv("OPENAI_MODEL", ""),
            "reason": None if os.getenv("OPENAI_API_KEY") else "OPENAI_API_KEY is not configured.",
        }
    return {"available": False, "provider": provider, "reason": "Unsupported AI_PROVIDER. Use ollama, openai, or disabled."}

async def explain_signal(market: dict, signal: dict) -> dict:
    """Explain a deterministic signal. This function can never place or modify orders."""
    provider = _provider()
    if provider == "disabled":
        return await ai_status()

    prompt = (
        "You are a cautious BTC paper-trading analysis assistant. Reply in Portuguese (Portugal), under 140 words. "
        "Use only supplied fields; never invent metrics, units, historical context, or probabilities. "
        "Explain what confirms the signal, what weakens it, and which important data is missing. "
        "Funding rule: positive funding normally means longs pay shorts and may indicate crowded long positioning; "
        "positive funding alone does NOT prove a short squeeze. A short squeeze generally involves short covering/buying pressure "
        "and requires additional evidence such as liquidation or order-flow data. "
        "Open interest units must not be guessed; interpret changes only when a time series is supplied. "
        "Do not assign a confidence percentage. If confidence_status is not_calibrated, explicitly say confidence is not calibrated. "
        "Do not issue trade instructions or orders. Clearly state this is unvalidated paper-trading analysis.\\n"
        f"Market snapshot: {market}\\nSignal: {signal}"
    )

    if provider == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        model = os.getenv("OLLAMA_MODEL", "qwen3:4b")
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=5.0)) as client:
                response = await client.post(
                    f"{base_url}/api/chat",
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "stream": False,
                        "options": {"temperature": 0.2},
                    },
                )
                response.raise_for_status()
                payload = response.json()
            commentary = payload.get("message", {}).get("content")
            if not commentary:
                return {"available": False, "provider": provider, "model": model, "reason": "Ollama returned an empty response."}
            return {"available": True, "provider": provider, "model": model, "commentary": commentary, "execution_allowed": False}
        except (httpx.HTTPError, ValueError) as exc:
            return {
                "available": False,
                "provider": provider,
                "model": model,
                "reason": f"Could not reach local Ollama: {type(exc).__name__}. Check that Ollama is running and the model is installed.",
            }

    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return {"available": False, "provider": provider, "reason": "OPENAI_API_KEY is not configured."}
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=api_key)
        model = os.getenv("OPENAI_MODEL", "gpt-6.3-astra")
        response = await client.responses.create(
            model=model,
            reasoning={"effort": "medium"},
            input=[{"role": "user", "content": prompt}],
        )
        return {"available": True, "provider": provider, "model": model, "commentary": response.output_text, "execution_allowed": False}

    return {"available": False, "provider": provider, "reason": "Unsupported AI_PROVIDER. Use ollama, openai, or disabled."}
