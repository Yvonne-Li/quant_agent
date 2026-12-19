import pytest

from stock_agent.ingestion.fundamentals import EdgarError, parse_company_facts
from stock_agent.storage.duckdb import connect, save_facts


def row(start, end, val, filed="2026-12-09", form="10-Q", accn="filing-1"):
    return {
        "start": start, "end": end, "val": val,
        "filed": filed, "form": form, "accn": accn,
    }


def payload(**tags):
    return {"facts": {"us-gaap": {t: {"units": {"USD": r}} for t, r in tags.items()}}}


Q3 = ("2026-07-27", "2026-10-25")


def test_year_to_date_totals_are_excluded():
    facts = parse_company_facts(
        "NVDA", payload(Revenues=[row("2026-01-26", "2026-10-25", 300), row(*Q3, 100)])
    )
    assert [(f.period_type, f.value_usd) for f in facts] == [("quarter", 100)]


def test_full_year_is_annual():
    facts = parse_company_facts(
        "NVDA", payload(Revenues=[row("2025-01-27", "2026-01-25", 400, form="10-K")])
    )
    assert facts[0].period_type == "annual"


def test_latest_filing_wins_regardless_of_order():
    new = row(*Q3, 110, filed="2027-12-01", accn="restated")
    old = row(*Q3, 100)
    for rows in ([old, new], [new, old]):
        (fact,) = parse_company_facts("NVDA", payload(Revenues=rows))
        assert (fact.value_usd, fact.accession) == (110, "restated")


def test_tags_fill_gaps_but_first_tag_wins_overlap():
    contract_tag = "RevenueFromContractWithCustomerExcludingAssessedTax"
    facts = parse_company_facts("NVDA", payload(**{
        "Revenues": [row(*Q3, 100)],
        contract_tag: [row(*Q3, 90), row("2026-04-27", "2026-07-26", 80)],
    }))
    assert sorted(f.value_usd for f in facts) == [80, 100]


def test_missing_revenue_raises():
    with pytest.raises(EdgarError):
        parse_company_facts("NVDA", payload())


def test_saving_twice_does_not_duplicate():
    facts = parse_company_facts("NVDA", payload(Revenues=[row(*Q3, 100)]))
    with connect(":memory:") as connection:
        save_facts(connection, facts)
        save_facts(connection, facts)
        count = connection.execute("SELECT count(*) FROM financial_facts").fetchone()
    assert count == (1,)
