"""Turn stored facts into quarterly comparisons.

Plain arithmetic lives here so the LLM never has to calculate anything.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from stock_agent.ingestion.fundamentals import FinancialFact

ONE_DAY = timedelta(days=1)

MARGINS = {
    "gross_margin": "gross_profit",
    "operating_margin": "operating_income",
    "net_margin": "net_income",
}


@dataclass(frozen=True)
class Figure:
    value_usd: int
    sources: tuple[str, ...]  # SEC filing IDs
    calculated: bool = False  # True when the company did not report it directly


@dataclass
class Quarter:
    start: date
    end: date
    figures: dict[str, Figure] = field(default_factory=dict)

    def margin(self, name: str) -> float | None:
        revenue = self.figures.get("revenue")
        profit = self.figures.get(MARGINS[name])
        if revenue is None or profit is None or revenue.value_usd <= 0:
            return None
        return profit.value_usd / revenue.value_usd


@dataclass(frozen=True)
class QuarterComparison:
    ticker: str
    latest: Quarter
    previous: Quarter | None
    year_ago: Quarter | None


def growth(current: int, base: int) -> float | None:
    """Fractional change, or None when the base makes a percentage misleading."""
    if base <= 0:
        return None
    return current / base - 1


def build_quarters(facts: list[FinancialFact]) -> list[Quarter]:
    """Return one company's quarters, oldest first, filling in what it left out."""
    if len({fact.ticker for fact in facts}) > 1:
        raise ValueError("facts must belong to a single ticker")

    by_metric: dict[str, list[FinancialFact]] = defaultdict(list)
    for fact in facts:
        by_metric[fact.metric].append(fact)

    quarters: dict[tuple[date, date], Quarter] = {}

    def add(start: date, end: date, metric: str, figure: Figure) -> None:
        quarter = quarters.setdefault((start, end), Quarter(start, end))
        quarter.figures[metric] = figure

    for metric, metric_facts in by_metric.items():
        reported = [f for f in metric_facts if f.period_type == "quarter"]
        for fact in reported:
            add(
                fact.period_start,
                fact.period_end,
                metric,
                Figure(fact.value_usd, (fact.accession,)),
            )
        for annual in metric_facts:
            if annual.period_type == "annual":
                fourth = _fourth_quarter(annual, reported)
                if fourth is not None:
                    start, figure = fourth
                    add(start, annual.period_end, metric, figure)

    for quarter in quarters.values():
        _fill_gross_profit(quarter)
    return sorted(quarters.values(), key=lambda q: (q.end, q.start))


def _fourth_quarter(
    annual: FinancialFact, reported: list[FinancialFact]
) -> tuple[date, Figure] | None:
    """Calculate Q4 as the year minus Q1-Q3, or None if it can't be done safely.

    Can be wrong if the annual total was restated but its quarters were not.
    """
    if any(fact.period_end == annual.period_end for fact in reported):
        return None

    # Q1-Q3 must run back to back from the first day of the fiscal year.
    by_start = {fact.period_start: fact for fact in reported}
    next_start = annual.period_start
    first_three = []
    for _ in range(3):
        fact = by_start.get(next_start)
        if fact is None:
            return None
        first_three.append(fact)
        next_start = fact.period_end + ONE_DAY

    return next_start, Figure(
        value_usd=annual.value_usd - sum(fact.value_usd for fact in first_three),
        sources=tuple(
            dict.fromkeys(fact.accession for fact in (annual, *first_three))
        ),
        calculated=True,
    )


def _fill_gross_profit(quarter: Quarter) -> None:
    revenue = quarter.figures.get("revenue")
    cost = quarter.figures.get("cost_of_revenue")
    if "gross_profit" in quarter.figures or revenue is None or cost is None:
        return
    quarter.figures["gross_profit"] = Figure(
        value_usd=revenue.value_usd - cost.value_usd,
        sources=tuple(dict.fromkeys(revenue.sources + cost.sources)),
        calculated=True,
    )


def compare_latest_quarter(facts: list[FinancialFact]) -> QuarterComparison:
    """Pair the latest quarter with the one before it and the one a year earlier."""
    quarters = [q for q in build_quarters(facts) if "revenue" in q.figures]
    if not quarters:
        raise ValueError("no quarterly revenue available")

    latest = quarters[-1]
    # Match on dates, not list position, so a missing quarter yields None
    # instead of a silently wrong comparison.
    previous = next((q for q in quarters if q.end == latest.start - ONE_DAY), None)
    year_ago = next(
        (q for q in quarters if 350 <= (latest.end - q.end).days <= 380), None
    )
    return QuarterComparison(facts[0].ticker, latest, previous, year_ago)
