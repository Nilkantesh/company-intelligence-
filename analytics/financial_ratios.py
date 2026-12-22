def safe_div(a, b):
    return round(a / b, 2) if a is not None and b not in (None, 0) else None

def calculate_ratios(row):
    revenue, expenses = row.get("revenue"), row.get("expenses")
    pat, assets = row.get("pat"), row.get("total_assets")
    equity, debt = row.get("equity"), row.get("borrowings")
    return {
        "Net profit margin (%)": round(pat / revenue * 100, 2) if pat is not None and revenue else None,
        "Debt to equity": safe_div(debt, equity),
        "ROA (%)": round(pat / assets * 100, 2) if pat is not None and assets else None,
        "Operating expense ratio (%)": round(expenses / revenue * 100, 2) if expenses is not None and revenue else None
    }
