from pathlib import Path

# SEC identifies companies by CIK, not ticker.
TICKER_TO_CIK = {
    "NVDA": 1045810,
    "AAPL": 320193,
    "MSFT": 789019,
    "GOOGL": 1652044,
    "AMD": 2488,
}

DB_PATH = Path("data/stock_agent.duckdb")
