from database import get_db

db = get_db()

db.execute("""
CREATE TABLE IF NOT EXISTS company_monitoring (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL UNIQUE,
    enabled INTEGER DEFAULT 1,
    source_name TEXT DEFAULT 'NSE India RSS',
    last_checked_at TEXT,
    last_success_at TEXT,
    latest_announcement_at TEXT,
    announcement_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending',
    error_message TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES companies(id)
)
""")

db.execute("""
INSERT OR IGNORE INTO company_monitoring
    (company_id, announcement_count, status)
SELECT
    c.id,
    COUNT(a.id),
    'pending'
FROM companies c
JOIN announcements a ON a.company_id = c.id
GROUP BY c.id
""")

db.commit()

total = db.execute(
    "SELECT COUNT(*) FROM company_monitoring WHERE enabled = 1"
).fetchone()[0]

print("Company monitoring setup completed.")
print("Companies added for monitoring:", total)

db.close()
