"""Company fundamentals from the SEC EDGAR company-facts API."""

import os
from dataclasses import dataclass
from datetime import date

import requests

BASE_URL = "https://data.sec.gov/api/xbrl/companyfacts"

# Companies use different XBRL tags for the same concept, and change them over
# time. For a given period, the first tag listed that has a value wins.
METRIC_TAGS = {
    "revenue": [
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
    ],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss"],
}

FORMS = {"10-Q", "10-Q/A", "10-K", "10-K/A"}


class EdgarError(RuntimeError):
    pass


@dataclass(frozen=True)
class FinancialFact:
    ticker: str
    metric: str
    period_type: str  # "quarter" or "annual"
    period_start: date
    period_end: date
    value_usd: int
    form: str
    filed: date
    accession: str  # SEC filing ID, so every number can be cited


def fetch_company_facts(cik: int) -> dict:
    user_agent = os.getenv("SEC_USER_AGENT") or "stock-agent/0.1"
    response = requests.get(
        f"{BASE_URL}/CIK{cik:010d}.json",
        headers={"User-Agent": user_agent},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def classify_period(start: date, end: date) -> str | None:
    """Separate quarters and full years from year-to-date totals.

    EDGAR's own fy/fp fields describe the filing, not the period, so a 10-Q
    labels its three-month and nine-month figures identically.
    """
    days = (end - start).days + 1
    if 80 <= days <= 100:
        return "quarter"
    if 350 <= days <= 380:
        return "annual"
    return None


def parse_company_facts(ticker: str, payload: dict) -> list[FinancialFact]:
    """Return one fact per metric and period, using the latest filed value."""
    us_gaap = payload.get("facts", {}).get("us-gaap", {})
    results: list[FinancialFact] = []

    for metric, tags in METRIC_TAGS.items():
        by_period: dict[tuple[date, date], FinancialFact] = {}
        for tag in tags:
            for_tag: dict[tuple[date, date], FinancialFact] = {}
            for row in us_gaap.get(tag, {}).get("units", {}).get("USD", []):
                if row["form"] not in FORMS or "start" not in row:
                    continue
                start = date.fromisoformat(row["start"])
                end = date.fromisoformat(row["end"])
                period_type = classify_period(start, end)
                if period_type is None:
                    continue
                fact = FinancialFact(
                    ticker=ticker,
                    metric=metric,
                    period_type=period_type,
                    period_start=start,
                    period_end=end,
                    value_usd=row["val"],
                    form=row["form"],
                    filed=date.fromisoformat(row["filed"]),
                    accession=row["accn"],
                )
                previous = for_tag.get((start, end))
                if previous is None or fact.filed >= previous.filed:
                    for_tag[(start, end)] = fact
            for period, fact in for_tag.items():
                by_period.setdefault(period, fact)
        results.extend(by_period.values())

    if not any(fact.metric == "revenue" for fact in results):
        raise EdgarError(f"{ticker}: no revenue facts found")
    return results
