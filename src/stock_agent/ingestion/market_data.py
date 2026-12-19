"""Daily stock prices from Alpha Vantage."""

import math
import os
from dataclasses import dataclass
from datetime import date

import requests

BASE_URL = "https://www.alphavantage.co/query"
SERIES_KEY = "Time Series (Daily)"


class AlphaVantageError(RuntimeError):
    pass


@dataclass(frozen=True)
class DailyPrice:
    """One trading day. Prices are as traded, NOT adjusted for stock splits."""

    ticker: str
    trade_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    source: str = "alpha_vantage"


def fetch_daily_prices(ticker: str) -> dict:
    """Fetch the latest 100 trading days, the most the free plan allows."""
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        raise AlphaVantageError("ALPHA_VANTAGE_API_KEY is not set; add it to .env")

    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": ticker,
        "apikey": api_key,
    }
    try:
        response = requests.get(BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        # The original message contains the URL, and the URL contains the API key.
        # "from None" also keeps it out of the logged traceback.
        status = getattr(error.response, "status_code", "no response")
        raise AlphaVantageError(
            f"{ticker}: request failed ({type(error).__name__}, {status})"
        ) from None

    # Alpha Vantage reports errors and rate limits with a 200 status.
    for key in ("Error Message", "Note", "Information"):
        if key in data:
            message = str(data[key]).replace(api_key, "***")
            raise AlphaVantageError(f"{ticker}: {message}")
    if SERIES_KEY not in data:
        raise AlphaVantageError(f"{ticker}: unexpected payload {list(data)}")
    return data


def parse_market_response(ticker: str, payload: dict) -> list[DailyPrice]:
    """Convert the API's text values into typed prices, oldest first."""
    try:
        prices = [
            DailyPrice(
                ticker=ticker,
                trade_date=date.fromisoformat(day),
                open=float(row["1. open"]),
                high=float(row["2. high"]),
                low=float(row["3. low"]),
                close=float(row["4. close"]),
                volume=int(row["5. volume"]),
            )
            for day, row in payload[SERIES_KEY].items()
        ]
    except (KeyError, ValueError) as error:
        raise AlphaVantageError(f"{ticker}: could not parse prices: {error}") from error
    return sorted(prices, key=lambda price: price.trade_date)


def validate_price_records(prices: list[DailyPrice]) -> None:
    """Reject the whole batch if any row is impossible."""
    if not prices:
        raise AlphaVantageError("no prices returned")
    for p in prices:
        # NaN slips through ordinary comparisons, so check for it explicitly.
        if not all(math.isfinite(v) for v in (p.open, p.high, p.low, p.close)):
            raise AlphaVantageError(f"{p.ticker} {p.trade_date}: non-numeric price")
        if not (0 < p.low <= min(p.open, p.close) <= max(p.open, p.close) <= p.high):
            raise AlphaVantageError(f"{p.ticker} {p.trade_date}: inconsistent prices")
        if p.volume < 0:
            raise AlphaVantageError(f"{p.ticker} {p.trade_date}: negative volume")
