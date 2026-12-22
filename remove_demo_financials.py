"""Deletes ALL sample/demo financial rows. Run once:  python remove_demo_financials.py"""
from database import get_db
db = get_db()
n = db.execute("""DELETE FROM financials WHERE verification_status LIKE 'Demo%' OR verification_status LIKE 'Sample%'
                  OR source_name IS NULL OR source_name LIKE '%demo%' OR source_name LIKE '%sample%'""").rowcount
db.commit()
print("Sample financial rows removed:", n)
print("Real rows remaining:", db.execute("SELECT COUNT(*) FROM financials").fetchone()[0])
db.close()
