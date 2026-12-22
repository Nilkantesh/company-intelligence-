# EQUITYVEDH — Indian Stock Market Research & Company Intelligence

A Flask starter application based on the supplied EQUITYVEDH specification.

## Included in this build

- Professional responsive dark financial dashboard
- Company search and company profile pages
- Financial snapshot and Plotly chart
- Calculated sample financial ratios
- Company intelligence feed with verification labels and source fields
- User registration/login with password hashing
- Per-user watchlist
- In-app notification history
- AI analysis integration placeholder
- Separate collector/scheduler integration points
- SQLite database for immediate local run

## Important: data and production limitations

This is a working **MVP foundation**, not a fully connected live NSE/BSE data terminal. Sample financial values and sample announcements are explicitly labelled. Live indices, live prices, official exchange filings, news, trade/shipment data, automated PDF/XBRL extraction, email/Telegram delivery and LLM analysis require provider access, credentials, source-specific parsers and deployment configuration.

Do not present sample values as real investment data. Exchange access, redistribution and scraping are subject to the relevant provider/exchange terms, licensing and rate limits.

## Run locally (Windows)

1. Install Python 3.11 or newer.
2. Extract the ZIP.
3. Open a terminal inside the `equityvedh` folder.
4. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Copy `.env.example` to `.env` and change `SECRET_KEY`.
7. Start the app:

```bash
python app.py
```

8. Open `http://127.0.0.1:5000`.

## Deploy

This project includes a `Procfile` for platforms that support Python web services.

- Set the start command to `gunicorn app:app` if the platform does not detect the Procfile.
- Set `SECRET_KEY` to a strong random value.
- Attach persistent storage or a managed database. The default SQLite file may be ephemeral on some free hosting plans.
- Configure HTTPS and backups.
- For a multi-user production deployment, configure managed MySQL and migrate the current SQLite schema/queries to a MySQL adapter before launch.
- Do not commit `.env` or API credentials.

## Next integration phases

1. **Database productionization:** MySQL adapter, migrations, indexes and backup strategy.
2. **Official filings:** approved NSE/BSE or licensed provider ingestion; XBRL/XML/PDF extraction and validation.
3. **Market data:** licensed real-time/delayed/end-of-day market data with timestamps.
4. **Intelligence:** official company announcements and licensed news feed, event deduplication and source verification.
5. **Automation:** background worker and scheduler (15–30 minute target only where source terms and rate limits permit).
6. **Notifications:** email/Telegram provider configuration, retry queue, preferences and delivery logs.
7. **AI analysis:** connect an LLM API; ground outputs in stored source documents and label interpretation clearly.
8. **Testing and security:** CSRF protection, rate limiting, audit logs, role-based admin, automated tests and security review.

## Current database tables

`companies`, `users`, `financials`, `announcements`, `watchlist`, `notifications`, `collection_logs`.

The complete requested specification lists additional domain tables. Add them with versioned migrations as the corresponding ingestion modules are implemented.
