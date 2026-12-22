"""Free live NSE announcements via NSE's public RSS feed -> announcements table (deduped by source_url)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import os, re, time, threading, requests, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from database import get_db

RSS = os.getenv("NSE_RSS_URL", "https://nsearchives.nseindia.in/content/RSS/Online_announcements.xml")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "Accept": "application/rss+xml,application/xml,*/*"}

def classify(t):
    t = t.lower()
    for k, v in (("order", "Orders / Contracts"), ("result", "Financial Results"), ("dividend", "Dividend"),
                 ("acquisition", "Acquisition"), ("board meeting", "Board Meeting"), ("credit rating", "Credit Rating")):
        if k in t: return v
    return "Corporate Announcement"

def fmt(d):
    try: return parsedate_to_datetime(d).strftime("%d-%b-%Y %H:%M:%S")
    except Exception: return d or ""

def fetch():
    r = requests.get(RSS, headers=UA, timeout=30); r.raise_for_status()
    return [{c.tag: (c.text or "").strip() for c in it} for it in ET.fromstring(r.content).iter("item")]

def collect_once(verbose=True):
    db = get_db(); syms = {r["symbol"]: r["id"] for r in db.execute("SELECT id,symbol FROM companies")}
    names = {re.sub(r"\W+", "", r["name"].lower()): r["id"] for r in db.execute("SELECT id,name FROM companies")}
    added = seen = 0
    try:
        for it in fetch():
            link = it.get("link", ""); title = it.get("title", ""); desc = it.get("description", "")
            m = re.search(r"/corporate/([A-Z0-9&\-]+?)_\d", link)
            cid = syms.get(m.group(1)) if m else None
            if not cid:
                key = re.sub(r"\W+", "", title.lower())
                cid = next((i for n, i in names.items() if n and n in key), None)
            if not cid: continue
            seen += 1
            if link and db.execute("SELECT 1 FROM announcements WHERE source_url=?", (link,)).fetchone(): continue
            db.execute("""INSERT INTO announcements(company_id,headline,category,summary,published_at,source_name,source_url,verification_status)
                VALUES(?,?,?,?,?,?,?,?)""", (cid, (desc or title)[:250], classify(title + " " + desc), desc or title,
                fmt(it.get("pubDate")), "NSE India", link, "NSE RSS source"))
            db.execute("UPDATE company_monitoring SET last_checked_at=CURRENT_TIMESTAMP,last_success_at=CURRENT_TIMESTAMP,status='ok' WHERE company_id=?", (cid,))
            added += 1
        msg = f"matched {seen}, new {added}"; status = "ok"
    except Exception as e:
        msg, status = str(e)[:300], "error"
    db.execute("INSERT INTO collection_logs(source,status,message) VALUES('NSE RSS',?,?)", (status, msg)); db.commit(); db.close()
    if verbose: print("NSE RSS:", status, msg)
    return added

def start_background(minutes=None):
    minutes = int(minutes or os.getenv("COLLECT_INTERVAL_MIN", 20))
    def loop():
        while True:
            try: collect_once(False)
            except Exception as e: print("collector error", e)
            time.sleep(minutes * 60)
    threading.Thread(target=loop, daemon=True, name="nse-collector").start()

if __name__ == "__main__":
    import sys
    if "--probe" in sys.argv:
        for it in fetch()[:3]: print(it, "\n")
    else: collect_once()
