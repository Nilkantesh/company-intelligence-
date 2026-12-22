from database import get_db

db = get_db()

cur = db.execute("""
    DELETE FROM announcements
    WHERE source_name = ?
    AND verification_status LIKE ?
""", ("EQUITYVEDH demo", "Sample%"))

db.commit()

print("Demo announcements removed:", cur.rowcount)

remaining = db.execute(
    "SELECT COUNT(*) FROM announcements"
).fetchone()[0]

print("Remaining announcements:", remaining)

db.close()