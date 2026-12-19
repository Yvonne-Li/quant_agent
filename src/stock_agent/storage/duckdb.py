from dataclasses import astuple
from pathlib import Path

import duckdb

from stock_agent.ingestion.fundamentals import FinancialFact

SCHEMA = """
CREATE TABLE IF NOT EXISTS financial_facts (
    ticker       VARCHAR NOT NULL,
    metric       VARCHAR NOT NULL,
    period_type  VARCHAR NOT NULL,
    period_start DATE    NOT NULL,
    period_end   DATE    NOT NULL,
    value_usd    BIGINT  NOT NULL,
    form         VARCHAR NOT NULL,
    filed        DATE    NOT NULL,
    accession    VARCHAR NOT NULL,
    PRIMARY KEY (ticker, metric, period_start, period_end)
)
"""


def connect(path: Path | str) -> duckdb.DuckDBPyConnection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(path))
    connection.execute(SCHEMA)
    return connection


def save_facts(
    connection: duckdb.DuckDBPyConnection, facts: list[FinancialFact]
) -> None:
    """Upsert facts, so re-running the pipeline never creates duplicates."""
    if not facts:
        return
    connection.executemany(
        "INSERT OR REPLACE INTO financial_facts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [astuple(fact) for fact in facts],
    )


def load_facts(
    connection: duckdb.DuckDBPyConnection, ticker: str
) -> list[FinancialFact]:
    rows = connection.execute(
        """
        SELECT ticker, metric, period_type, period_start, period_end,
               value_usd, form, filed, accession
        FROM financial_facts
        WHERE ticker = ?
        ORDER BY metric, period_end, period_start
        """,
        [ticker],
    ).fetchall()
    return [FinancialFact(*row) for row in rows]
