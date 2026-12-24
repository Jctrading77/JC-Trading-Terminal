"""Optional Astra commentary. Advisory only; no order permissions."""
import os
from openai import AsyncOpenAI

async def explain_signal(market: dict, signal: dict) -> dict:
    api_key=os.getenv("OPENAI_API_KEY")
    if not api_key: return {"available":False,"commentary":None,"reason":"OPENAI_API_KEY not configured."}
    client=AsyncOpenAI(api_key=api_key)
    model=os.getenv("OPENAI_MODEL","gpt-6.3-astra")
    prompt=("You are a cautious market-analysis assistant. Explain this BTC paper-trading signal. "
      "Do not invent data, predict certainty, or issue orders. State what confirms it, what weakens it, "
      "and what data is missing. Keep under 120 words.\n"
      f"Market snapshot: {market}\nSignal: {signal}")
    response=await client.responses.create(model=model,reasoning={"effort":"medium"},input=[{"role":"user","content":prompt}])
    return {"available":True,"model":model,"commentary":response.output_text}
