
"""Import NSE-listed equity companies into EQUITYVEDH."""

import csv
import io
import urllib.request

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_db
SOURCES = {
    "NSE Main Board": (
        "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
    ),
    "NSE SME": (
        "https://nsearchives.nseindia.com/emerge/corporates/content/SME_EQUITY_L.csv"
    ),
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    ),
    "Accept": "text/csv,text/plain,*/*",
}


def download_csv(url):
    request = urllib.request.Request(url, headers=HEADERS)

    with urllib.request.urlopen(request, timeout=30) as response:
        content = response.read()

    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames:
        raise ValueError("CSV has no column headers")

    return reader


def get_column(row, *names):
    normalized = {
        str(key).strip().upper(): value
        for key, value in row.items()
        if key is not None
    }

    for name in names:
        value = normalized.get(name.upper())
        if value and str(value).strip():
            return str(value).strip()

    return ""


def import_companies():
    db = get_db()
    total = 0
    failures = []

    try:
        for source_name, url in SOURCES.items():
            try:
                reader = download_csv(url)
                imported = 0

                for row in reader:
                    symbol = get_column(row, "SYMBOL").upper()
                    name = get_column(
                        row, "NAME OF COMPANY", "COMPANY NAME", "NAME"
                    )
                    series = get_column(row, "SERIES").upper()

                    if not symbol or not name:
                        continue

                    # Import equity trading series only.
                    if series and series not in ("EQ", "BE"):
                        continue

                    db.execute(
                        """
                        INSERT INTO companies
                            (name, symbol, description)
                        VALUES (?, ?, ?)
                        ON CONFLICT(symbol) DO UPDATE SET
                            name = excluded.name
                        """,
                        (
                            name,
                            symbol,
                            f"Listed equity; source: {source_name}",
                        ),
                    )

                    imported += 1

                db.commit()
                total += imported
                print(f"{source_name}: processed {imported} companies")

            except Exception as error:
                db.rollback()
                failures.append(f"{source_name}: {error}")
                print(f"{source_name} download failed: {error}")

        count = db.execute(
            "SELECT COUNT(*) FROM companies"
        ).fetchone()[0]

        print("\nImport finished.")
        print("Company records in database:", count)
        print("Rows processed from NSE:", total)

        if failures:
            print("\nSome sources could not be imported:")
            for failure in failures:
                print("-", failure)

        if total == 0:
            raise RuntimeError(
                "No NSE company records imported. Check source access."
            )

    finally:
        db.close()


if __name__ == "__main__":
    import_companies()
