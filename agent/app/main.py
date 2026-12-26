from dotenv import load_dotenv
load_dotenv()

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .market_data import get_market_snapshot, get_candles
from .strategy import generate_momentum_signal
from .risk import validate_paper_order
from .paper import init_db, account, list_positions, open_position, close_position, monitor_positions, MAX_RISK_PCT
from .ai_analysis import explain_signal, ai_status
from .order_flow import init_order_flow_db, get_cvd_summary, get_cvd_series
from .order_flow_stream import run_trade_collector, collector_status

@asynccontextmanager
async def lifespan(app):
    init_db()
    init_order_flow_db()
    collector_task = asyncio.create_task(run_trade_collector())
    app.state.order_flow_task = collector_task
    try:
        yield
    finally:
        collector_task.cancel()
        try:
            await collector_task
        except asyncio.CancelledError:
            pass

app=FastAPI(title="JC AI Trading Agent 1.0",version="1.0.0",
 description="BTC analysis and paper trading only. No live execution adapter is included.",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[
    "http://localhost:5500","http://127.0.0.1:5500",
    "http://localhost:8000","http://127.0.0.1:8000"
],allow_methods=["GET","POST"],allow_headers=["Content-Type"])

class PaperOrder(BaseModel):
    side: str = Field(pattern="^(LONG|SHORT)$")
    allocation_pct: float = Field(gt=0,le=100)
    stop_loss_pct: float = Field(gt=0,le=10)
    take_profit_pct: float = Field(default=2.0,gt=0,le=30)

@app.get("/health")
async def health():
    return {"status":"ok","mode":"PAPER_ONLY","live_execution":False}

@app.get("/api/v1/market/{coin}")
async def market(coin: str):
    if coin.upper()!="BTC": raise HTTPException(400,"v1 supports BTC only")
    try:
        md=await get_market_snapshot("BTC")
        monitor_positions(md["mark_price"])
        return md
    except Exception as exc: raise HTTPException(502,f"Market data unavailable: {exc}") from exc

@app.get("/api/v1/signals/BTC")
async def signal():
    try:
        md=await get_market_snapshot("BTC")
        monitor_positions(md["mark_price"])
        candles=await get_candles("BTC","15m",72)
        base=generate_momentum_signal(candles,"BTC")
        return {"market":md,"signal":base,"execution_allowed":False,"mode":"PAPER_ONLY"}
    except Exception as exc: raise HTTPException(502,f"Signal analysis unavailable: {exc}") from exc

@app.get("/api/v1/ai/status")
async def ai_provider_status():
    return await ai_status()

@app.post("/api/v1/ai/explain/BTC")
async def ai_explain():
    try:
        md=await get_market_snapshot("BTC")
        candles=await get_candles("BTC","15m",72)
        base=generate_momentum_signal(candles,"BTC")
        return await explain_signal(md,base)
    except Exception as exc: raise HTTPException(502,f"AI analysis unavailable: {exc}") from exc

@app.get("/api/v1/order-flow/status")
async def order_flow_status():
    return collector_status()

@app.get("/api/v1/order-flow/{coin}/cvd")
async def order_flow_cvd(coin: str, window_minutes: int = 60):
    if coin.upper() != "BTC":
        raise HTTPException(400, "v1 order-flow supports BTC only")
    if window_minutes < 1 or window_minutes > 1440:
        raise HTTPException(400, "window_minutes must be between 1 and 1440")
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    since_ms = now_ms - window_minutes * 60 * 1000
    return {"collector": collector_status(), "window_minutes": window_minutes,
            "summary": get_cvd_summary(coin.upper(), since_ms=since_ms)}

@app.get("/api/v1/order-flow/{coin}/series")
async def order_flow_cvd_series(
    coin: str, window_minutes: int = 60, bucket_seconds: int = 60
):
    if coin.upper() != "BTC":
        raise HTTPException(400, "v1 order-flow supports BTC only")
    if window_minutes < 1 or window_minutes > 1440:
        raise HTTPException(400, "window_minutes must be between 1 and 1440")
    if bucket_seconds < 1 or bucket_seconds > 3600:
        raise HTTPException(400, "bucket_seconds must be between 1 and 3600")
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    since_ms = now_ms - window_minutes * 60 * 1000
    return {
        "collector": collector_status(),
        "window_minutes": window_minutes,
        "series": get_cvd_series(
            coin.upper(), since_ms=since_ms, bucket_seconds=bucket_seconds
        ),
    }

@app.get("/api/v1/paper/account")
async def paper_account(): return account()

@app.get("/api/v1/paper/positions")
async def paper_positions(): return list_positions()

@app.post("/api/v1/paper/orders")
async def create_paper_order(order: PaperOrder):
    try: md=await get_market_snapshot("BTC")
    except Exception as exc: raise HTTPException(502,f"Cannot price paper order: {exc}") from exc
    if md["mark_price"]<=0: raise HTTPException(502,"Invalid market price")
    acct=account()
    if acct["open_positions"]>0: raise HTTPException(409,"v1 allows only one open paper position at a time.")
    decision=validate_paper_order(acct["equity"],order.allocation_pct,order.stop_loss_pct,MAX_RISK_PCT)
    if not decision.accepted: raise HTTPException(400,decision.reason)
    try:
        pos=open_position("BTC",order.side,md["mark_price"],decision.allocation_eur,order.stop_loss_pct,order.take_profit_pct)
    except ValueError as exc: raise HTTPException(409,str(exc)) from exc
    return {"mode":"PAPER_ONLY","position":pos,
      "risk":{"allocation_eur":decision.allocation_eur,"risk_eur":decision.risk_eur,
      "max_risk_pct":MAX_RISK_PCT,"reason":decision.reason},"live_order_sent":False}

@app.post("/api/v1/paper/positions/{position_id}/close")
async def close_paper_position(position_id: str):
    try: md=await get_market_snapshot("BTC")
    except Exception as exc: raise HTTPException(502,f"Cannot price paper close: {exc}") from exc
    monitor_positions(md["mark_price"])
    pos=close_position(position_id,md["mark_price"])
    if pos is None: raise HTTPException(404,"Open paper position not found (it may already have hit its simulated stop/target).")
    return {"mode":"PAPER_ONLY","position":pos,"live_order_sent":False}
