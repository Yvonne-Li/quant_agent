import logging
import sys

import requests
from dotenv import load_dotenv

from stock_agent.config import DB_PATH, TICKER_TO_CIK
from stock_agent.ingestion.fundamentals import (
    EdgarError,
    fetch_company_facts,
    parse_company_facts,
)
from stock_agent.storage.duckdb import connect, save_facts

logger = logging.getLogger(__name__)


def main() -> int:
    """Ingest fundamentals for every ticker; return a process exit code."""
    load_dotenv()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    failed = []
    with connect(DB_PATH) as connection:
        for ticker, cik in TICKER_TO_CIK.items():
            # One bad ticker should not stop the others.
            try:
                facts = parse_company_facts(ticker, fetch_company_facts(cik))
            except (requests.RequestException, EdgarError):
                logger.exception("%s: ingestion failed", ticker)
                failed.append(ticker)
                continue
            save_facts(connection, facts)
            latest = max(fact.period_end for fact in facts)
            logger.info("%s: saved %d facts, latest period %s", ticker, len(facts), latest)

    if failed:
        logger.error("Failed tickers: %s", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
