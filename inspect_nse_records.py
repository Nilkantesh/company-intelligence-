from database import get_db

db = get_db()

rows = db.execute("""
    SELECT
        c.name AS company,
        c.symbol,
        a.headline,
        a.category,
        a.summary,
        a.published_at,
        a.source_url,
        a.verification_status
    FROM announcements a
    JOIN companies c ON c.id = a.company_id
    WHERE a.source_name = 'NSE India'
    ORDER BY a.published_at DESC
    LIMIT 5
""").fetchall()

for row in rows:
    print("\n------------------------------")
    for key in row.keys():
        print(f"{key}: {row[key]}")

db.close()