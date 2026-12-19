from datetime import date

import pytest

from stock_agent.analysis.financials import (
    build_quarters,
    compare_latest_quarter,
    growth,
)
from stock_agent.analyze import format_comparison
from stock_agent.ingestion.fundamentals import FinancialFact
from stock_agent.storage.duckdb import connect, load_facts, save_facts

Q1 = (date(2025, 1, 1), date(2025, 3, 31))
Q2 = (date(2025, 4, 1), date(2025, 6, 30))
Q3 = (date(2025, 7, 1), date(2025, 9, 30))
Q4 = (date(2025, 10, 1), date(2025, 12, 31))
NEXT_Q1 = (date(2026, 1, 1), date(2026, 3, 31))
YEAR = (Q1[0], Q4[1])


def fact(period, value, metric="revenue", accession="filing"):
    return FinancialFact(
        ticker="TEST",
        metric=metric,
        period_type="annual" if period == YEAR else "quarter",
        period_start=period[0],
        period_end=period[1],
        value_usd=value,
        form="10-K" if period == YEAR else "10-Q",
        filed=period[1],
        accession=accession,
    )


def test_fourth_quarter_is_year_minus_first_three():
    last = build_quarters([
        fact(Q1, 10, accession="a"), fact(Q2, 20, accession="b"),
        fact(Q3, 30, accession="c"), fact(YEAR, 100, accession="k"),
    ])[-1]
    revenue = last.figures["revenue"]
    assert (last.start, last.end) == Q4
    assert (revenue.value_usd, revenue.calculated) == (40, True)
    assert set(revenue.sources) == {"a", "b", "c", "k"}


def test_fourth_quarter_is_not_guessed_when_a_quarter_is_missing():
    quarters = build_quarters([fact(Q1, 10), fact(Q3, 30), fact(YEAR, 100)])
    assert [q.end for q in quarters] == [Q1[1], Q3[1]]


def test_reported_fourth_quarter_is_kept():
    last = build_quarters(
        [fact(Q1, 10), fact(Q2, 20), fact(Q3, 30), fact(Q4, 41), fact(YEAR, 100)]
    )[-1]
    assert (last.figures["revenue"].value_usd, last.figures["revenue"].calculated) == (
        41, False,
    )


def test_gross_profit_is_calculated_only_when_missing():
    revenue, cost = fact(Q1, 100), fact(Q1, 40, "cost_of_revenue")
    (filled,) = build_quarters([revenue, cost])
    assert filled.figures["gross_profit"].value_usd == 60
    assert filled.margin("gross_margin") == pytest.approx(0.6)

    (reported,) = build_quarters([revenue, cost, fact(Q1, 59, "gross_profit")])
    assert reported.figures["gross_profit"].value_usd == 59


def test_comparison_picks_previous_and_year_ago_quarters():
    result = compare_latest_quarter(
        [fact(Q1, 10), fact(Q2, 20), fact(Q3, 30), fact(Q4, 40), fact(NEXT_Q1, 50)]
    )
    assert result.latest.end == NEXT_Q1[1]
    assert result.previous.end == Q4[1]
    assert result.year_ago.end == Q1[1]


def test_missing_previous_quarter_is_not_replaced_by_an_older_one():
    facts = [fact(Q1, 10), fact(Q3, 30), fact(NEXT_Q1, 50)]
    result = compare_latest_quarter(facts)
    assert result.previous is None
    assert "n/a" in format_comparison(result)


def test_growth():
    assert growth(150, 100) == pytest.approx(0.5)
    assert growth(10, -5) is None
    assert growth(10, 0) is None


def test_mixed_tickers_are_rejected():
    other = FinancialFact("OTHER", "revenue", "quarter", *Q1, 1, "10-Q", Q1[1], "x")
    with pytest.raises(ValueError):
        build_quarters([fact(Q1, 10), other])


def test_facts_survive_a_database_round_trip():
    with connect(":memory:") as connection:
        save_facts(connection, [fact(Q1, 10)])
        assert load_facts(connection, "TEST") == [fact(Q1, 10)]
        assert load_facts(connection, "NONE") == []
