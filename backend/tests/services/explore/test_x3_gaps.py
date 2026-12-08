from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from app.models.enums import AssetType
from app.models.reference import SchemeFundManager, SchemeHolding
from app.services.explore import lists, screener
from tests.api.test_explore_lists import NOW, USER, add
from tests.services.explore.test_compare import batch, run, samples  # noqa: F401
from tests.services.explore.test_x2_list_gaps import EQUITY, statements


def screen(db, **kwargs):
    return screener.screen(db, USER, screener.ScreenFilters(**kwargs), now=NOW)


@pytest.mark.parametrize("value,band,tone", [("11.9999", "Low", "pos"),
    ("12", "Moderate", "warn"), ("18", "Moderate", "warn"), ("18.0001", "High", "neg")])
def test_screener_rows_carry_risk_band(db_session, value, band, tone):
    add(db_session, 1, category_raw=EQUITY, volatility_3y=Decimal(value))
    row = screen(db_session).rows[0]
    assert (row.risk_band, row.risk_tone) == (band, tone)


def test_screener_risk_band_null_for_non_equity_and_missing_volatility(db_session):
    for n, category in enumerate(["Debt Scheme - Liquid Fund", "Hybrid Scheme - Aggressive Hybrid Fund", EQUITY], 1):
        add(db_session, n, category_raw=category, volatility_3y=None if n == 3 else Decimal("20"))
    assert all(r.risk_band is None and r.risk_tone is None for r in screen(db_session).rows)


def test_screener_row_equals_category_list_row(db_session):
    add(db_session, 1, family_key="a", category_raw=EQUITY, volatility_3y=Decimal("20"),
        holdings_as_of=date(2026, 10, 31))
    add(db_session, 2, family_key="a", plan_type="regular")
    row = screen(db_session).rows[0]
    category = lists.category_funds(db_session, USER, "flexi_cap", now=NOW).rows[0]
    assert row.variants and row.holdings_as_of == date(2026, 10, 31)
    for name in ("risk_band", "risk_tone", "holdings_as_of", "variants"):
        assert getattr(row, name) == getattr(category, name)


def test_screener_sibling_query_once_per_page(db_session):
    for n in range(1, 31):
        add(db_session, n, family_key=f"family-{n % 3}")
    with statements(db_session) as seen:
        result = screen(db_session, size=50)
    assert len(result.rows) == 30 and all(len(r.variants) == 9 for r in result.rows)
    assert sum("SELECT explore_fund_metrics.family_key" in s and
               "explore_fund_metrics.family_key IN" in s for s in seen) == 1


def test_screener_no_family_no_sibling_query(db_session):
    add(db_session, 1)
    with statements(db_session) as seen:
        assert screen(db_session).rows[0].variants == []
    assert not any("explore_fund_metrics.family_key IN" in s for s in seen)


def test_read_still_fills_siblings(db_session):
    add(db_session, 1, family_key="a")
    add(db_session, 2, family_key="a", plan_type="regular")
    snapshot = lists._read(db_session, "category", "flexi_cap", "direct")
    assert {s.scheme_id.int for s in snapshot.siblings["a"]} == {1, 2}
    row = lists.category_funds(db_session, USER, "flexi_cap", now=NOW).rows[0]
    assert [(v.scheme_id.int, v.plan, v.rank_scope) for v in row.variants] == [(2, "regular", "other_plan")]


@pytest.mark.parametrize("minimum,expected", [("1000", [2, 3]), ("2500", [3]), ("0.5", [1, 2, 3, 4])])
def test_size_min_crore_against_lakh(db_session, minimum, expected):
    for n, aum in enumerate(["99999.9999", "100000", "250000", "50", "49.9999"], 1):
        add(db_session, n, aum=Decimal(aum))
    result = screen(db_session, size_min=Decimal(minimum))
    assert [r.scheme_id.int for r in result.rows] == expected
    assert result.applied_filters == ["size_min"]


def test_size_min_zero_keeps_all_with_size(db_session):
    for n, aum in enumerate([Decimal("0"), Decimal("50"), None], 1):
        add(db_session, n, aum=aum)
    assert [r.scheme_id.int for r in screen(db_session, size_min=Decimal("0")).rows] == [1, 2]


def test_top10_weight_sums_ten_largest_equity_rows(db_session, samples):
    latest = batch(db_session, 4, [(n, str(13 - n)) for n in range(1, 13)], date(2026, 11, 15))
    db_session.add(SchemeHolding(batch_id=latest.id, instrument_name="Example Debt",
        asset_type=AssetType.DEBT, pct_to_nav=Decimal("20"), market_value=Decimal("100")))
    # International equity without an ISIN still contributes to the figure.
    holding = db_session.query(SchemeHolding).filter_by(batch_id=latest.id, pct_to_nav=Decimal("12")).one()
    holding.asset_type, holding.isin = AssetType.EQUITY_INTERNATIONAL, None
    db_session.flush()
    row = run(db_session, (4,)).rows[0].model_dump(mode="json")
    assert row["top10_weight"] == "75.000000" and row["holdings_as_of"] == "2026-11-15"


def test_top10_weight_latest_written_batch_only(db_session, samples):
    batch(db_session, 1, [(1, "42")], date(2027, 1, 31))
    row = run(db_session, (1,)).rows[0]
    assert row.top10_weight == Decimal("100") and row.holdings_as_of == date(2026, 10, 31)


def test_top10_weight_null_without_batch_or_equity(db_session, samples):
    assert all(r.top10_weight is None for r in run(db_session, (3, 5)).rows)


def test_manager_longest_serving_current(db_session, samples):
    row = run(db_session, (1,)).rows[0]
    assert (row.manager_name, row.manager_since) == ("Example Manager A", date(2019, 4, 1))


def test_manager_name_without_date(db_session, samples):
    row = run(db_session, (2,)).rows[0]
    assert (row.manager_name, row.manager_since) == ("Example Manager C", None)


def test_manager_future_dates_ignored(db_session, samples):
    for name, period, since, order in [("Example Future Period", date(2027, 1, 31), date(2010, 1, 1), 0),
        ("Example Future Start", date(2026, 10, 31), date(2027, 1, 1), 0)]:
        db_session.add(SchemeFundManager(scheme_id=UUID(int=1), manager_name=name,
            reference_period=period, managing_since=since, managing_since_raw=since.isoformat(),
            sequence_order=order, match_method="EXACT"))
    db_session.flush()
    row = run(db_session, (1,)).rows[0]
    assert (row.manager_name, row.manager_since) == ("Example Manager A", date(2019, 4, 1))


def test_manager_none(db_session, samples):
    row = run(db_session, (3,)).rows[0]
    assert row.manager_name is None and row.manager_since is None


def test_manager_one_query(db_session, samples):
    with statements(db_session) as seen:
        run(db_session, (1, 2, 3))
    assert sum("FROM scheme_fund_managers" in s for s in seen) == 1


def test_compare_golden_fields_serialised(db_session, samples):
    rows = run(db_session, (1, 2, 3)).model_dump(mode="json")["rows"]
    assert [(r["top10_weight"], r["manager_name"], r["manager_since"]) for r in rows] == [
        ("100.000000", "Example Manager A", "2019-04-01"),
        ("100.000000", "Example Manager C", None), (None, None, None)]
