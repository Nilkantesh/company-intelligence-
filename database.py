import sqlite3, os
from urllib.parse import urlparse

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, symbol TEXT UNIQUE NOT NULL,
 bse_code TEXT, sector TEXT, industry TEXT, description TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS financials (
 id INTEGER PRIMARY KEY AUTOINCREMENT, company_id INTEGER NOT NULL, period TEXT NOT NULL,
 period_end TEXT NOT NULL, basis TEXT DEFAULT 'Consolidated', revenue REAL, total_income REAL,
 expenses REAL, ebitda REAL, pat REAL, eps REAL, total_assets REAL, total_liabilities REAL,
 equity REAL, borrowings REAL, cash REAL, operating_cash_flow REAL, investing_cash_flow REAL,
 financing_cash_flow REAL, source_name TEXT, source_url TEXT, verification_status TEXT DEFAULT 'Demo data',
 UNIQUE(company_id, period, basis), FOREIGN KEY(company_id) REFERENCES companies(id)
);
CREATE TABLE IF NOT EXISTS announcements (
 id INTEGER PRIMARY KEY AUTOINCREMENT, company_id INTEGER NOT NULL, headline TEXT NOT NULL,
 category TEXT, summary TEXT, published_at TEXT, source_name TEXT, source_url TEXT,
 verification_status TEXT DEFAULT 'Unverified', FOREIGN KEY(company_id) REFERENCES companies(id)
);
CREATE TABLE IF NOT EXISTS watchlist (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, company_id INTEGER NOT NULL,
 UNIQUE(user_id, company_id), FOREIGN KEY(user_id) REFERENCES users(id), FOREIGN KEY(company_id) REFERENCES companies(id)
);
CREATE TABLE IF NOT EXISTS notifications (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, company_id INTEGER,
 title TEXT NOT NULL, body TEXT, is_read INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS collection_logs (
 id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, status TEXT, message TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

def _path(url):
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "", 1)
    return "equityvedh.db"

def get_db(url="sqlite:///equityvedh.db"):
    conn = sqlite3.connect(_path(url))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db(url):
    conn = get_db(url)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
