import logging
from dataclasses import replace
from datetime import date

import pytest
import requests

from stock_agent.ingestion import market_data
from stock_agent.ingestion.market_data import (
    AlphaVantageError,
    DailyPrice,
    fetch_daily_prices,
    parse_market_response,
    validate_price_records,
)
from stock_agent.storage.duckdb import connect, save_prices

API_KEY = "SECRET123"
PRICE = DailyPrice("TEST", date(2026, 12, 17), 10.0, 12.0, 9.0, 11.0, 500)


def api_row(close="11.0"):
    return {
        "1. open": "10.0", "2. high": "12.0", "3. low": "9.0",
        "4. close": close, "5. volume": "500",
    }


@pytest.fixture
def fake_api(monkeypatch):
    """Make requests.get return the given status and body."""
    monkeypatch.setenv("ALPHA_VANTAGE_API_KEY", API_KEY)

    def install(body: bytes, status=200):
        response = requests.Response()
        response.status_code = status
        response.url = f"https://example.test/query?apikey={API_KEY}"
        response._content = body
        monkeypatch.setattr(market_data.requests, "get", lambda *a, **k: response)

    return install


def test_parse_converts_types_and_sorts_by_date():
    payload = {
        "Time Series (Daily)": {"2026-12-18": api_row(), "2026-12-17": api_row()}
    }
    prices = parse_market_response("TEST", payload)
    assert prices[0] == PRICE
    assert [p.trade_date.day for p in prices] == [17, 18]


def test_parse_rejects_bad_values():
    with pytest.raises(AlphaVantageError):
        parse_market_response(
            "TEST", {"Time Series (Daily)": {"2026-12-17": api_row(close="n/a")}}
        )


def test_valid_prices_pass():
    validate_price_records([PRICE])


@pytest.mark.parametrize(
    "changes",
    [{"low": 0.0}, {"high": 10.5}, {"low": 10.5}, {"close": float("nan")}, {"volume": -1}],
)
def test_impossible_prices_are_rejected(changes):
    with pytest.raises(AlphaVantageError):
        validate_price_records([replace(PRICE, **changes)])


def test_empty_batch_is_rejected():
    with pytest.raises(AlphaVantageError):
        validate_price_records([])


def test_missing_api_key_is_explained(monkeypatch):
    monkeypatch.delenv("ALPHA_VANTAGE_API_KEY", raising=False)
    with pytest.raises(AlphaVantageError, match="not set"):
        fetch_daily_prices("TEST")


@pytest.mark.parametrize(
    ("body", "status"),
    [
        (b"", 500),
        (b"not json", 200),
        (f'{{"Information": "Rate limit for key {API_KEY}"}}'.encode(), 200),
    ],
)
def test_errors_never_reveal_the_api_key(fake_api, caplog, body, status):
    fake_api(body, status)
    try:
        fetch_daily_prices("TEST")
    except AlphaVantageError:
        logger = logging.getLogger("test")
        logger.exception("failed")
    else:
        pytest.fail("expected AlphaVantageError")
    assert "AlphaVantageError" in caplog.text
    assert API_KEY not in caplog.text


def test_saving_again_updates_the_day_instead_of_duplicating():
    with connect(":memory:") as connection:
        save_prices(connection, [PRICE])
        save_prices(connection, [replace(PRICE, close=11.5)])
        rows = connection.execute("SELECT close FROM daily_prices").fetchall()
    assert rows == [(11.5,)]
