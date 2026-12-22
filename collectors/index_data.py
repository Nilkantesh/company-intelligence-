"""Delayed NIFTY 50 / SENSEX / NIFTY BANK values (free, via Yahoo Finance through yfinance) -> market_indices table."""
import os, time, threading
from datetime import datetime
from database import get_db

INDICES = {"NIFTY 50": "^NSEI", "SENSEX": "^BSESN", "NIFTY BANK": "^NSEBANK"}
NOT_CONNECTED = "Data provider not connected"

def _ensure(db):
    db.execute("""CREATE TABLE IF NOT EXISTS market_indices(
        name TEXT PRIMARY KEY, value REAL, change_pct REAL, updated_at TEXT, source TEXT)""")

def refresh(verbose=True):
    import yfinance as yf
    db = get_db(); _ensure(db); ok = 0
    for name, sym in INDICES.items():
        try:
            h = yf.Ticker(sym).history(period="5d")["Close"].dropna()
            last, prev = float(h.iloc[-1]), float(h.iloc[-2])
            db.execute("INSERT OR REPLACE INTO market_indices VALUES(?,?,?,?,?)",
                (name, last, (last - prev) / prev * 100, datetime.now().strftime("%d-%b-%Y %H:%M"), "Yahoo Finance (delayed)"))
            ok += 1
        except Exception as e:
            if verbose: print("index fetch failed", name, str(e)[:120])
    db.execute("INSERT INTO collection_logs(source,status,message) VALUES('Indices',?,?)",
               ("ok" if ok else "error", f"{ok}/3 indices updated"))
    db.commit(); db.close()
    if verbose: print(f"Indices updated: {ok}/3")
    return ok

def get_indices():
    """List for the dashboard. Falls back to 'not connected' for any index without data."""
    db = get_db(); _ensure(db)
    rows = {r["name"]: r for r in db.execute("SELECT * FROM market_indices")}
    db.close(); out = []
    for name in INDICES:
        r = rows.get(name)
        if r:
            out.append({"name": name, "value": f"{r['value']:,.2f}", "change": f"{r['change_pct']:+.2f}%",
                        "updated_at": r["updated_at"], "source": r["source"]})
        else:
            out.append({"name": name, "value": NOT_CONNECTED, "change": None})
    return out

def start_background(minutes=None):
    minutes = int(minutes or os.getenv("INDEX_INTERVAL_MIN", 10))
    def loop():
        while True:
            try: refresh(False)
            except Exception as e: print("index collector error", e)
            time.sleep(minutes * 60)
    threading.Thread(target=loop, daemon=True, name="index-collector").start()

if __name__ == "__main__":
    refresh()
