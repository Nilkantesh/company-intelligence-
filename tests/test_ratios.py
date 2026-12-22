from analytics.financial_ratios import calculate_ratios

def test_ratios():
    result = calculate_ratios({"revenue":100,"expenses":70,"pat":10,"total_assets":200,"equity":50,"borrowings":25})
    assert result["Net profit margin (%)"] == 10.0
    assert result["Debt to equity"] == 0.5
