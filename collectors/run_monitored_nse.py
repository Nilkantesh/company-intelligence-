import sys
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db
from collectors.nse_collector import (
    fetch_announcements,
    save_announcements,
    match_company
)


def mark_failed(error):
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()

    try:
        db.execute("""
            UPDATE company_monitoring
            SET last_checked_at = ?,
                status = 'failed',
                error_message = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE enabled = 1
        """, (now, str(error)[:1000]))

        db.execute("""
            INSERT INTO collection_logs (source, status, message)
            VALUES (?, ?, ?)
        """, ("NSE India RSS", "failed", str(error)[:1000]))

        db.commit()
    finally:
        db.close()


def run_collection():
    db = get_db()

    companies = db.execute("""
        SELECT c.id, c.name, c.symbol
        FROM companies c
        JOIN company_monitoring m ON m.company_id = c.id
        WHERE m.enabled = 1
        ORDER BY c.name
    """).fetchall()

    db.close()

    if not companies:
        raise RuntimeError("No companies are enabled for monitoring.")

    print("Companies being monitored:", len(companies))
    print("Fetching NSE RSS announcements...")

    records = fetch_announcements()

    print("Announcements fetched:", len(records))

    matched_records = []
    unmatched = 0

    for record in records:
        search_text = (
            record["headline"] + " " +
            record["description"]
        )

        company = match_company(search_text, companies)

        if company is None:
            unmatched += 1
            continue

        matched_records.append(record)

    inserted, updated, save_unmatched = save_announcements(
        matched_records
    )

    now = datetime.now(timezone.utc).isoformat()

    db = get_db()

    try:
        for company in companies:
            stats = db.execute("""
                SELECT
                    COUNT(*) AS total,
                    MAX(published_at) AS latest
                FROM announcements
                WHERE company_id = ?
            """, (company["id"],)).fetchone()

            count = stats["total"]

            status = (
                "records_available"
                if count > 0
                else "checked_no_records"
            )

            db.execute("""
                UPDATE company_monitoring
                SET last_checked_at = ?,
                    last_success_at = ?,
                    latest_announcement_at = ?,
                    announcement_count = ?,
                    status = ?,
                    error_message = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE company_id = ?
            """, (
                now,
                now,
                stats["latest"],
                count,
                status,
                company["id"]
            ))

        message = (
            f"RSS fetched: {len(records)}; "
            f"matched: {len(matched_records)}; "
            f"inserted: {inserted}; "
            f"updated: {updated}; "
            f"unmatched: {unmatched + save_unmatched}"
        )

        db.execute("""
            INSERT INTO collection_logs (source, status, message)
            VALUES (?, ?, ?)
        """, ("NSE India RSS", "success", message))

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    print("\nNSE monitoring completed.")
    print("Companies checked:", len(companies))
    print("New announcements saved:", inserted)
    print("Existing announcements updated:", updated)
    print("Unmatched RSS announcements:", unmatched + save_unmatched)


if __name__ == "__main__":
    try:
        run_collection()
    except Exception as error:
        mark_failed(error)
        print("\nCOLLECTION FAILED:", error)
        raise SystemExit(1)
