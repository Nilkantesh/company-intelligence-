"""Segment / growth-driver storage used by the post generator."""
import json
from database import get_db

DDL = """
CREATE TABLE IF NOT EXISTS company_segments (
 id INTEGER PRIMARY KEY AUTOINCREMENT, company_id INTEGER NOT NULL, segment TEXT NOT NULL,
 description TEXT, revenue_pct REAL, stage TEXT DEFAULT 'existing', emoji TEXT,
 fiscal_year TEXT, source_url TEXT, UNIQUE(company_id, segment),
 FOREIGN KEY(company_id) REFERENCES companies(id));
CREATE TABLE IF NOT EXISTS company_drivers (
 id INTEGER PRIMARY KEY AUTOINCREMENT, company_id INTEGER NOT NULL, driver TEXT NOT NULL,
 source_url TEXT, UNIQUE(company_id, driver), FOREIGN KEY(company_id) REFERENCES companies(id));
"""

def ensure_tables(db):
    db.executescript(DDL); db.commit()

def import_json(path="data/segments.json"):
    """JSON: [{"symbol":"X","segments":[{segment,description,revenue_pct,stage,emoji,fiscal_year,source_url}],"drivers":["..."]}]"""
    db = get_db(); ensure_tables(db); n = 0
    for e in json.load(open(path, encoding="utf-8")):
        r = db.execute("SELECT id FROM companies WHERE symbol=?", (e["symbol"].upper(),)).fetchone()
        if not r: print("skip, unknown symbol:", e["symbol"]); continue
        cid = r["id"]
        for s in e.get("segments", []):
            db.execute("""INSERT OR REPLACE INTO company_segments
              (company_id,segment,description,revenue_pct,stage,emoji,fiscal_year,source_url) VALUES(?,?,?,?,?,?,?,?)""",
              (cid, s["segment"], s.get("description"), s.get("revenue_pct"), s.get("stage", "existing"),
               s.get("emoji"), s.get("fiscal_year"), s.get("source_url"))); n += 1
        for d in e.get("drivers", []):
            db.execute("INSERT OR IGNORE INTO company_drivers(company_id,driver) VALUES(?,?)", (cid, d))
    db.commit(); db.close(); print("segments imported:", n)

def load(db, cid):
    ensure_tables(db)
    segs = [dict(r) for r in db.execute("SELECT * FROM company_segments WHERE company_id=? ORDER BY revenue_pct DESC", (cid,))]
    drv = [r["driver"] for r in db.execute("SELECT driver FROM company_drivers WHERE company_id=?", (cid,))]
    return segs, drv

if __name__ == "__main__":
    import_json()
