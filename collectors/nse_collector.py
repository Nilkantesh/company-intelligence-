
"""
EQUITYVEDH - NSE Company Intelligence Collector

Source: Official NSE India RSS announcements.
Stores actual NSE announcement records.
Does not generate demo announcements.
"""

import sys
import re
import html
import urllib.request
import xml.etree.ElementTree as ET

from pathlib import Path
from email.utils import parsedate_to_datetime
from datetime import timezone

# Make project root available for imports.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from database import get_db


NSE_RSS_URL = (
    "https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


def normalize(value):
    """Normalize text for conservative company-name matching."""
    return " ".join(
        re.findall(r"[a-z0-9]+", (value or "").lower())
    )


def clean_text(value):
    """Decode HTML entities and remove unwanted formatting."""
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def extract_headline(title, description):
    """Extract a useful announcement headline from RSS content."""

    title = clean_text(title)
    description = clean_text(description)

    # Prefer the actual title quoted in press releases.
    quoted = re.search(
        r'titled\s*["“](.+?)["”]',
        description,
        re.IGNORECASE
    )

    if quoted:
        return quoted.group(1).strip()[:500]

    # Extract the NSE subject where available.
    subject = re.search(
        r"\|SUBJECT:\s*(.+)$",
        description,
        re.IGNORECASE
    )

    if subject:
        subject_text = subject.group(1).strip()

        if subject_text:
            return subject_text[:500]

    # Otherwise use the description instead of a company-only title.
    if description and normalize(description) != normalize(title):
        return description[:500]

    return title or "NSE Corporate Announcement"


def categorize(text):
    """Categorise an NSE announcement using its description and headline."""

    text = clean_text(text).lower()

    rules = [
        (
            "Exchange Query / Regulatory Clarification",
            [
                "clarification",
                "spurt in volume",
                "significant increase in volume",
                "exchange has sought",
                "reply to exchange",
            ]
        ),
        (
            "Financial Results",
            [
                "financial results",
                "quarterly results",
                "audited results",
                "unaudited results",
                "standalone results",
                "consolidated results",
            ]
        ),
        (
            "Orders / Contracts",
            [
                "work order",
                "order worth",
                "order of rs",
                "contract",
                "project win",
                "wins ₹",
                "wins rs",
                "purchase order",
            ]
        ),
        (
            "Business Expansion",
            [
                "expansion",
                "new plant",
                "new facility",
                "capacity addition",
                "capital expenditure",
                "investment in new",
            ]
        ),
        (
            "Import / Export",
            [
                "import",
                "export",
                "shipment",
                "overseas supply",
            ]
        ),
        (
            "Corporate Actions",
            [
                "dividend",
                "bonus",
                "stock split",
                "share split",
                "buyback",
                "rights issue",
            ]
        ),
        (
            "Management Changes",
            [
                "resignation",
                "appointment",
                "managing director",
                "chief executive officer",
                "ceo",
            ]
        ),
        (
            "Mergers / Acquisitions",
            [
                "acquisition",
                "merger",
                "amalgamation",
            ]
        ),
        (
            "Investor Updates",
            [
                "investor meet",
                "analyst meet",
                "investor presentation",
            ]
        ),
        (
            "Shareholder / Corporate Update",
            [
                "shareholders",
                "newspaper publication",
                "re-lodgement",
                "annual general meeting",
            ]
        ),
    ]

    for category, keywords in rules:
        if any(keyword in text for keyword in keywords):
            return category

    return "Corporate Announcement"


def fetch_announcements():
    """Fetch actual announcements from the official NSE RSS feed."""

    request = urllib.request.Request(
        NSE_RSS_URL,
        headers=HEADERS
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            xml_data = response.read()

        root = ET.fromstring(xml_data)
        announcements = []

        for item in root.findall(".//item"):

            title = clean_text(
                item.findtext("title", default="")
            )

            description = clean_text(
                item.findtext("description", default="")
            )

            link = item.findtext(
                "link",
                default=""
            ).strip()

            pub_date = item.findtext(
                "pubDate",
                default=""
            ).strip()

            if not link:
                continue

            published_at = None

            if pub_date:
                try:
                    published_at = parsedate_to_datetime(
                        pub_date
                    ).astimezone(timezone.utc).isoformat()

                except (TypeError, ValueError, OverflowError):
                    published_at = pub_date

            headline = extract_headline(
                title,
                description
            )

            announcements.append({
                "headline": headline,
                "description": description,
                "published_at": published_at,
                "source_name": "NSE India",
                "source_url": link,
                "verification_status": "NSE RSS source",
            })

        return announcements

    except Exception as error:
        raise RuntimeError(
            f"Unable to fetch NSE announcements: {error}"
        ) from error


def match_company(text, companies):
    """Match a full company name; avoid uncertain matches."""

    normalized_text = " " + normalize(text) + " "
    matches = []

    for company in companies:

        name = normalize(company["name"])

        if len(name) < 4:
            continue

        if " " + name + " " in normalized_text:
            matches.append(company)

    if not matches:
        return None

    longest_length = max(
        len(normalize(company["name"]))
        for company in matches
    )

    best = [
        company for company in matches
        if len(normalize(company["name"])) == longest_length
    ]

    return best[0] if len(best) == 1 else None


def save_announcements(records):
    """Insert new NSE records and update existing records."""

    db = get_db()

    companies = db.execute(
        "SELECT id, name, symbol FROM companies"
    ).fetchall()

    inserted = 0
    updated = 0
    unmatched = 0

    try:
        for record in records:

            search_text = (
                record["headline"] + " " +
                record["description"]
            )

            company = match_company(
                search_text,
                companies
            )

            if company is None:
                unmatched += 1
                continue

            category = categorize(search_text)

            existing = db.execute(
                """
                SELECT id
                FROM announcements
                WHERE source_url = ?
                """,
                (record["source_url"],)
            ).fetchone()

            if existing:

                db.execute(
                    """
                    UPDATE announcements
                    SET company_id = ?,
                        headline = ?,
                        category = ?,
                        summary = ?,
                        published_at = ?,
                        verification_status = ?
                    WHERE id = ?
                    """,
                    (
                        company["id"],
                        record["headline"],
                        category,
                        record["description"],
                        record["published_at"],
                        record["verification_status"],
                        existing["id"],
                    )
                )

                updated += 1
                continue

            db.execute(
                """
                INSERT INTO announcements (
                    company_id,
                    headline,
                    category,
                    summary,
                    published_at,
                    source_name,
                    source_url,
                    verification_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company["id"],
                    record["headline"],
                    category,
                    record["description"],
                    record["published_at"],
                    record["source_name"],
                    record["source_url"],
                    record["verification_status"],
                )
            )

            inserted += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    return inserted, updated, unmatched


if __name__ == "__main__":

    print("Connecting to NSE RSS feed...")

    records = fetch_announcements()

    print(
        f"\nNSE announcements fetched: {len(records)}"
    )

    inserted, updated, unmatched = save_announcements(
        records
    )

    print("\nDatabase import results")
    print("-----------------------")
    print("New announcements saved:", inserted)
    print("Existing announcements updated:", updated)
    print("Unmatched announcements:", unmatched)
    print("Source: NSE India RSS")
