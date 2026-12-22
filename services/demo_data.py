
from database import get_db

COMPANIES = [
    ("Reliance Industries", "RELIANCE", "500325", "Energy / Retail", "Diversified"),
    ("Tata Consultancy Services", "TCS", "532540", "Information Technology", "IT Services"),
    ("Infosys", "INFY", "500209", "Information Technology", "IT Services"),
    ("Larsen & Toubro", "LT", "500510", "Industrials", "Engineering"),
    ("HDFC Bank", "HDFCBANK", "500180", "Financial Services", "Banking"),
    ("Tata Motors", "TATAMOTORS", "500570", "Automotive", "Automobiles"),
    ("ITC", "ITC", "500875", "FMCG", "Consumer Goods"),
    ("Hindustan Unilever", "HINDUNILVR", "500696", "FMCG", "Consumer Goods")
]

def seed_demo_data(url):
    """Add starter company profiles only. Never create fake news or financial data."""
    db = get_db(url)

    for item in COMPANIES:
        db.execute(
            """
            INSERT OR IGNORE INTO companies
            (name, symbol, bse_code, sector, industry, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (*item, "Starter company record.")
        )

    db.commit()
    db.close()
