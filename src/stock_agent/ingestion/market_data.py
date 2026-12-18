import requests
import os
from dotenv import load_dotenv
load_dotenv()

BASE_URL = "https://www.alphavantage.co/query"

class AlphaVantageError(RuntimeError):
    pass


def fetch_daily_prices(ticker: str) -> dict:
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": ticker,
        "apikey": api_key,
    }
    r = requests.get(BASE_URL, params=params, timeout=30)
    data = r.json()
    for key in ("Error Message","Note","Information"):
        if key in data:
            raise AlphaVantageError(f"{ticker}: {data[key]}")
    if "Time Series (Daily)" not in data:
        raise AlphaVantageError(f"{ticker}: unexpected payload {list(data)}")
    return data

if __name__ == "__main__":
    data = fetch_daily_prices("NIP")
    print(data)

# def parst_market_response
# def validate_price_records
