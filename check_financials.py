from database import get_db
d = get_db()
print("Total financial rows:", d.execute("SELECT COUNT(*) FROM financials").fetchone()[0])
print("Companies with real NSE data:", d.execute("SELECT COUNT(DISTINCT company_id) FROM financials WHERE source_name='NSE India'").fetchone()[0])
print("Sample rows left:", d.execute("SELECT COUNT(*) FROM financials WHERE verification_status LIKE 'Demo%' OR verification_status LIKE 'Sample%'").fetchone()[0])
r = d.execute("SELECT status,message,created_at FROM collection_logs WHERE source='NSE results' ORDER BY id DESC LIMIT 1").fetchone()
print("Last results run:", tuple(r) if r else "never ran or never finished")
x = d.execute("SELECT c.symbol,f.period,f.revenue,f.pat FROM financials f JOIN companies c ON c.id=f.company_id WHERE f.source_name='NSE India' ORDER BY f.id DESC LIMIT 3").fetchall()
print("Latest saved rows:", [tuple(i) for i in x])
