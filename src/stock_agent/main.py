import logging
import sys
import time

import duckdb
import requests
from dotenv import load_dotenv

from stock_agent.config import DB_PATH, TICKER_TO_CIK
from stock_agent.ingestion.fundamentals import (
    EdgarError,
    fetch_company_facts,
    parse_company_facts,
)
from stock_agent.ingestion.market_data import (
    AlphaVantageError,
    fetch_daily_prices,
    parse_market_response,
    validate_price_records,
)
from stock_agent.storage.duckdb import connect, save_facts, save_prices

logger = logging.getLogger(__name__)

# Alpha Vantage's free plan rejects bursts of requests.
PRICE_REQUEST_DELAY_SECONDS = 1.5


def ingest_fundamentals(connection: duckdb.DuckDBPyConnection, ticker: str) -> None:
    facts = parse_company_facts(ticker, fetch_company_facts(TICKER_TO_CIK[ticker]))
    save_facts(connection, facts)
    latest = max(fact.period_end for fact in facts)
    logger.info("%s: saved %d facts, latest period %s", ticker, len(facts), latest)


def ingest_prices(connection: duckdb.DuckDBPyConnection, ticker: str) -> None:
    prices = parse_market_response(ticker, fetch_daily_prices(ticker))
    validate_price_records(prices)
    save_prices(connection, prices)
    latest = prices[-1].trade_date
    logger.info("%s: saved %d prices, latest day %s", ticker, len(prices), latest)


def main() -> int:
    """Ingest all data for every ticker; return a process exit code."""
    load_dotenv()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    failed = []
    with connect(DB_PATH) as connection:
        for position, ticker in enumerate(TICKER_TO_CIK):
            # One failure should not stop other tickers or the other data source.
            try:
                ingest_fundamentals(connection, ticker)
            except (requests.RequestException, EdgarError):
                logger.exception("%s: fundamentals failed", ticker)
                failed.append(f"{ticker} fundamentals")

            if position > 0:
                time.sleep(PRICE_REQUEST_DELAY_SECONDS)
            try:
                ingest_prices(connection, ticker)
            except AlphaVantageError:
                logger.exception("%s: prices failed", ticker)
                failed.append(f"{ticker} prices")

    if failed:
        logger.error("Failed: %s", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
