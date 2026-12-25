"""SQLite-backed paper account. No exchange order functions exist in this module."""
import os, sqlite3, time, uuid
from pathlib import Path

DB_PATH = os.getenv("PAPER_DB_PATH", "./agent/agent_paper.db")
INITIAL_EQUITY = float(os.getenv("PAPER_INITIAL_EQUITY_EUR", "10"))
MAX_RISK_PCT = float(os.getenv("PAPER_MAX_RISK_PCT", "0.5"))

def _connect():
    parent = Path(DB_PATH).parent
    if str(parent) not in ("", "."): parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS positions (
        id TEXT PRIMARY KEY, coin TEXT NOT NULL, side TEXT NOT NULL, entry_price REAL NOT NULL,
        allocation_eur REAL NOT NULL, stop_loss_pct REAL NOT NULL, take_profit_pct REAL NOT NULL,
        status TEXT NOT NULL, opened_at INTEGER NOT NULL, closed_at INTEGER, exit_price REAL, pnl_eur REAL)""")

def list_positions():
    with _connect() as db: rows = db.execute("SELECT * FROM positions ORDER BY opened_at DESC").fetchall()
    return [dict(r) for r in rows]

def account():
    rows = list_positions()
    realized = sum(float(r["pnl_eur"] or 0) for r in rows if r["status"]=="CLOSED")
    opened = [r for r in rows if r["status"]=="OPEN"]
    used = sum(float(r["allocation_eur"]) for r in opened)
    return {"currency":"EUR","initial_equity":INITIAL_EQUITY,"realized_pnl":round(realized,4),
            "unrealized_pnl":0.0,"equity":round(INITIAL_EQUITY+realized,4),
            "allocated_eur":round(used,4),"available_eur":round(max(0,INITIAL_EQUITY+realized-used),4),
            "open_positions":len(opened),"mode":"PAPER_ONLY","leverage":0}

def open_position(coin, side, entry_price, allocation_eur, stop_loss_pct, take_profit_pct):
    if any(p["status"]=="OPEN" for p in list_positions()):
        raise ValueError("Only one open paper position is allowed in v1.")
    pid, now = str(uuid.uuid4()), int(time.time()*1000)
    with _connect() as db:
        db.execute("INSERT INTO positions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
          (pid,coin,side,entry_price,allocation_eur,stop_loss_pct,take_profit_pct,"OPEN",now,None,None,None))
    return next(p for p in list_positions() if p["id"]==pid)

def close_position(position_id, exit_price):
    with _connect() as db:
        row=db.execute("SELECT * FROM positions WHERE id=? AND status='OPEN'",(position_id,)).fetchone()
        if row is None: return None
        direction=1 if row["side"]=="LONG" else -1
        pnl=row["allocation_eur"]*((exit_price/row["entry_price"]-1)*direction)
        db.execute("UPDATE positions SET status='CLOSED',closed_at=?,exit_price=?,pnl_eur=? WHERE id=?",
                   (int(time.time()*1000),exit_price,pnl,position_id))
    return next(p for p in list_positions() if p["id"]==position_id)

def monitor_positions(mark_price: float):
    """Simulate stop-loss / take-profit checks whenever market data is refreshed."""
    closed=[]
    for p in list_positions():
        if p["status"]!="OPEN" or p["coin"]!="BTC" or p["entry_price"]<=0: continue
        if p["side"]=="LONG":
            stop=p["entry_price"]*(1-p["stop_loss_pct"]/100)
            target=p["entry_price"]*(1+p["take_profit_pct"]/100)
            reason="STOP_LOSS" if mark_price<=stop else ("TAKE_PROFIT" if mark_price>=target else None)
        else:
            stop=p["entry_price"]*(1+p["stop_loss_pct"]/100)
            target=p["entry_price"]*(1-p["take_profit_pct"]/100)
            reason="STOP_LOSS" if mark_price>=stop else ("TAKE_PROFIT" if mark_price<=target else None)
        if reason:
            result=close_position(p["id"],mark_price)
            if result: result["close_reason"]=reason; closed.append(result)
    return closed
