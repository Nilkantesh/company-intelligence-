import sqlite3

conn = sqlite3.connect("equityvedh.db")

query = """
SELECT
    co.symbol,
    co.name,
    COUNT(*) AS announcement_count
FROM announcements a
JOIN companies co ON co.id = a.company_id
GROUP BY co.symbol, co.name
ORDER BY co.name
"""

rows = conn.execute(query).fetchall()

print("\nCOMPANIES WITH NSE ANNOUNCEMENTS:", len(rows))
print("TOTAL ANNOUNCEMENTS:", sum(row[2] for row in rows))
print("\nCOMPANY DETAILS")
print("-" * 75)

for symbol, name, count in rows:
    print(f"{symbol:18} | {name:40} | {count} announcements")

conn.close()
