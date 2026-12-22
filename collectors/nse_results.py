"""Real quarterly results from NSE's corporate financial-results feed -> financials table.
Usage (run from project folder):
  python -m collectors.nse_results --probe RELIANCE   # print raw NSE data, saves nothing
  python -m collectors.nse_results --symbol RELIANCE  # fetch + save one company
  python -m collectors.nse_results                    # companies that have announcements
  python -m collectors.nse_results --all --missing    # every company, skipping ones already done (resumable)
  python -m collectors.nse_results --limit 20         # first 20 only (good for testing)
"""
import sys, time, json, requests
from datetime import datetime
from database import get_db

HOME = "https://www.nseindia.com"
API = HOME + "/api/corporates-financial-results"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
     "Accept": "application/json,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9",
     "Referer": HOME + "/companies-listing/corporate-filings-financial-results"}

def session():
    s = requests.Session(); s.headers.update(H); s.get(HOME, timeout=25)
    s.get(H["Referer"], timeout=25); return s

def fetch(s, symbol, period="Quarterly"):
    r = s.get(API, params={"index": "equities", "symbol": symbol, "period": period}, timeout=25)
    r.raise_for_status(); d = r.json()
    return d if isinstance(d, list) else d.get("data", [])

def num(x):
    try: return float(str(x).replace(",", "").strip())
    except Exception: return None

def pick(row, *keys):
    for k in keys:
        if row.get(k) not in (None, "", "-"): return row[k]

def crore(v):  # keep NSE's unit (Rs lakh) so it matches the page label
    return num(v)

def label(to_date):
    d = datetime.strptime(to_date[:11], "%d-%b-%Y")
    q = {6: 1, 9: 2, 12: 3, 3: 4}.get(d.month)
    fy = d.year + 1 if d.month > 3 else d.year
    return (f"Q{q} FY{str(fy)[2:]}" if q else d.strftime("%b %Y")), d.strftime("%Y-%m-%d")

def save(db, cid, rows):
    n = 0
    for r in rows:
        try: period, end = label(pick(r, "toDate", "to_date"))
        except Exception: continue
        basis = "Consolidated" if str(pick(r, "consolidated") or "").lower().startswith("cons") else "Standalone"
        inc = crore(pick(r, "income", "totalIncome"))
        db.execute("""INSERT OR REPLACE INTO financials(company_id,period,period_end,basis,revenue,total_income,expenses,pat,eps,
            source_name,source_url,verification_status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (cid, period, end, basis, inc, inc, crore(pick(r, "expenditure", "expenses")),
             crore(pick(r, "proLossAftTax", "profitLossForPeriod", "reProLossAftTax")),
             num(pick(r, "reDilEPS", "reBasicEPS", "eps")), "NSE India", pick(r, "xbrl", "xbrlLink") or HOME,
             "NSE filing (Rs lakh)")); n += 1
    if n: db.execute("DELETE FROM financials WHERE company_id=? AND verification_status LIKE 'Demo%'", (cid,))
    return n

def main():
    a = sys.argv[1:]
    s = session()
    if "--probe" in a:
        rows = fetch(s, a[a.index("--probe") + 1]); print(len(rows), "rows"); print(json.dumps(rows[:2], indent=1)[:2500]); return
    db = get_db()
    if "--symbol" in a:
        cos = db.execute("SELECT id,symbol FROM companies WHERE symbol=?", (a[a.index("--symbol") + 1].upper(),)).fetchall()
    else:
        cos = db.execute("SELECT DISTINCT c.id,c.symbol FROM companies c JOIN announcements a ON a.company_id=c.id ORDER BY c.symbol").fetchall()
    if "--all" in a:
        cos = db.execute("SELECT id,symbol FROM companies ORDER BY symbol").fetchall()
    if "--missing" in a:  # resume: only companies without real NSE rows yet
        have = {r[0] for r in db.execute("SELECT DISTINCT company_id FROM financials WHERE source_name='NSE India'")}
        cos = [c for c in cos if c["id"] not in have]
    if "--limit" in a: cos = cos[:int(a[a.index("--limit") + 1])]
    done = fail = 0
    for c in cos:
        try:
            n = save(db, c["id"], fetch(s, c["symbol"])); db.commit(); done += bool(n)
            print(f'{c["symbol"]:14} saved {n} periods')
        except Exception as e:
            fail += 1; print(f'{c["symbol"]:14} failed: {str(e)[:80]}')
            if "403" in str(e) or "401" in str(e): time.sleep(5); s = session()
        time.sleep(1.5)
    db.execute("INSERT INTO collection_logs(source,status,message) VALUES('NSE results',?,?)",
               ("ok" if done else "error", f"{done} companies updated, {fail} failed")); db.commit()
    print(f"Done: {done} companies updated, {fail} failed")

if __name__ == "__main__":
    main()
