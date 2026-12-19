"""Print what changed in a company's latest quarter.

Usage: python -m stock_agent.analyze NVDA
"""

import argparse

from stock_agent.analysis.financials import (
    MARGINS,
    Quarter,
    QuarterComparison,
    compare_latest_quarter,
    growth,
)
from stock_agent.config import DB_PATH, TICKER_TO_CIK
from stock_agent.ingestion.fundamentals import METRIC_TAGS
from stock_agent.storage.duckdb import connect, load_facts


def format_comparison(comparison: QuarterComparison) -> str:
    latest = comparison.latest
    bases = (comparison.previous, comparison.year_ago)
    lines = [
        f"{comparison.ticker}: quarter ended {latest.end}",
        f"{'':<18}{'Latest':>12}{'vs prev qtr':>14}{'vs year ago':>14}",
    ]

    for metric in METRIC_TAGS:
        figure = latest.figures.get(metric)
        if figure is None:
            lines.append(f"{metric:<18}{'n/a':>12}")
            continue
        value = f"${figure.value_usd / 1e9:.2f}B{'*' if figure.calculated else ''}"
        changes = "".join(f"{_growth_cell(latest, b, metric):>14}" for b in bases)
        lines.append(f"{metric:<18}{value:>12}{changes}")

    for name in MARGINS:
        margin = latest.margin(name)
        value = "n/a" if margin is None else f"{margin:.1%}"
        changes = "".join(f"{_margin_cell(latest, b, name):>14}" for b in bases)
        lines.append(f"{name:<18}{value:>12}{changes}")

    used = [q for q in (latest, *bases) if q is not None]
    if any(f.calculated for f in latest.figures.values()):
        lines.append("* calculated from other reported figures")
    sources = sorted(
        {s for q in used for f in q.figures.values() for s in f.sources}
    )
    lines.append(f"SEC filings: {', '.join(sources)}")
    return "\n".join(lines)


def _growth_cell(latest: Quarter, base: Quarter | None, metric: str) -> str:
    if base is None or metric not in base.figures:
        return "n/a"
    change = growth(latest.figures[metric].value_usd, base.figures[metric].value_usd)
    return "n/a" if change is None else f"{change:+.1%}"


def _margin_cell(latest: Quarter, base: Quarter | None, name: str) -> str:
    current = latest.margin(name)
    before = base.margin(name) if base else None
    if current is None or before is None:
        return "n/a"
    return f"{(current - before) * 100:+.1f} pts"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ticker", type=str.upper, choices=TICKER_TO_CIK)
    ticker = parser.parse_args().ticker

    with connect(DB_PATH) as connection:
        facts = load_facts(connection, ticker)
    if not facts:
        parser.exit(1, f"No data for {ticker}. Run: python -m stock_agent.main\n")
    print(format_comparison(compare_latest_quarter(facts)))


if __name__ == "__main__":
    main()
