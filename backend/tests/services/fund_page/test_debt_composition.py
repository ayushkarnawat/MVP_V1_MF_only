from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import SchemePlanType
from app.models.reference import SchemeReportedValuation
from tests.services.fund_page.factories import add_scheme, make_session


@pytest.fixture
def db():
    session = make_session()
    yield session
    session.close()


def scheme(db):
    return add_scheme(db, "debt", "Debt Scheme - Liquid Fund", SchemePlanType.DIRECT, "DEBT")


def metric(db, fund, name, method, value, period=date(2026, 9, 30)):
    db.add(SchemeReportedValuation(
        scheme_id=fund.id, reference_period=period, metric=name,
        value=Decimal(value), method=method, basis="not_stated", source_file="fixture", page=1,
    ))
    db.flush()


def test_profile_prefers_footer_over_factsheet(db):
    from app.services.fund_page.debt_composition import build_debt_profile
    fund = scheme(db)
    metric(db, fund, "portfolio_ytm", "file_footer", "6")
    profile = build_debt_profile(db, fund, date(2026, 10, 31))
    assert profile.ytm == Decimal("6")
    assert profile.basis["ytm"] == "file_footer"
    assert profile.debt_type.key == "overnight_liquid"


def test_profile_basis_per_metric_mixed(db):
    from app.services.fund_page.debt_composition import build_debt_profile
    fund = scheme(db)
    metric(db, fund, "portfolio_ytm", "computed", "6")
    metric(db, fund, "modified_duration", "factsheet", "1.9")
    result = build_debt_profile(db, fund, date(2026, 10, 31))
    assert result.basis["ytm"] == "computed"
    assert result.basis["modified_duration"] == "factsheet"
    assert result.modified_duration == Decimal("1.9")


def test_profile_unknown_metric_is_none_not_zero(db):
    from app.services.fund_page.debt_composition import build_debt_profile
    result = build_debt_profile(db, scheme(db), date(2026, 10, 31))
    assert result.ytm is None
    assert result.riskometer is None
    assert result.as_of["ytm"] is None


def test_profile_uses_newest_period_per_metric(db):
    from app.services.fund_page.debt_composition import build_debt_profile
    fund = scheme(db)
    metric(db, fund, "portfolio_ytm", "file_footer", "6")
    metric(db, fund, "portfolio_ytm", "computed", "7", date(2026, 10, 31))
    metric(db, fund, "portfolio_ytm", "factsheet", "8", date(2026, 11, 30))
    result = build_debt_profile(db, fund, date(2026, 10, 31))
    assert result.ytm == Decimal("7")
    assert result.as_of["ytm"] == date(2026, 10, 31)


@pytest.mark.parametrize("category,kind", [
    ("Debt Scheme - Liquid Fund", "debt"),
    ("Hybrid Scheme - Arbitrage Fund", "debt"),
    ("Hybrid Scheme - Aggressive Hybrid Fund", "hybrid"),
    ("Equity Scheme - Flexi Cap Fund", "equity"),
])
def test_kind_and_bond_top10(db, category, kind):
    from app.models.enums import AssetType
    from app.models.reference import SchemeHolding
    from app.services.fund_page.composition import build_composition
    from tests.services.fund_page.factories import add_disclosure_batch
    fund = scheme(db)
    fund.sebi_category = category
    batch = add_disclosure_batch(db, fund, date(2026, 9, 30), [
        ("Z Bond", None, Decimal("40"), AssetType.DEBT, None),
        ("A Bond", None, Decimal("40"), AssetType.DEBT, None),
        ("Stock", "INE000000001", Decimal("20"), AssetType.EQUITY_DOMESTIC, "Finance"),
    ])
    for row in db.query(SchemeHolding).filter_by(batch_id=batch.id):
        row.rating_raw = "AAA"
        row.rating_bucket = "aaa_a1plus"
        row.instrument_kind = "corporate_bond"
        row.ytm = Decimal("6")
    db.flush()
    result = build_composition(db, fund, date(2026, 10, 31))
    assert result.kind == kind
    if kind == "equity":
        assert result.debt_profile is None and result.bond_top10 == []
    else:
        assert result.debt_profile is not None
        assert [row.instrument_name for row in result.bond_top10] == ["A Bond", "Z Bond"]
        assert result.bond_top10[0].rating == "AAA"
        assert result.bond_top10[0].ytm == Decimal("6")
        assert bool(result.allocation.sector) == (kind == "hybrid")
        if kind == "debt":
            assert result.allocation.market_cap == []


def test_allocations_and_missing_maturity():
    from types import SimpleNamespace
    from app.models.enums import AssetType
    from app.services.fund_page.debt_composition import rating_allocation, maturity_allocation
    rows = [SimpleNamespace(asset_type=AssetType.DEBT, rating_bucket=None,
        maturity_date=None, pct_to_nav=Decimal("100"))]
    assert rating_allocation(rows)[0].key == "unrated"
    assert rating_allocation(rows)[0].percentage == Decimal("100")
    assert maturity_allocation(rows, date(2026, 10, 31), "medium_long")[0].label == "Date not given"


def test_no_file_state(db):
    from app.services.fund_page.composition import build_composition
    result = build_composition(db, scheme(db), date(2026, 11, 10))
    assert result.kind == "debt"
    assert result.state_notes[0].reason == "no_file_for_type"
    assert result.holdings_as_of is None and result.debt_profile is None
    from app.services.fund_page.schemas import CompositionResponse
    with pytest.raises(ValueError):
        CompositionResponse.model_validate(result.model_dump() | {"kind": "equity"})


@pytest.mark.parametrize("debt_type,label", [("overnight_liquid", "Under 30 days"), ("medium_long", "Under 1")])
def test_maturity_buckets_and_rating_cash(debt_type, label):
    from types import SimpleNamespace
    from app.models.enums import AssetType
    from app.services.fund_page.debt_composition import rating_allocation, instrument_allocation, maturity_allocation
    rows = [SimpleNamespace(asset_type=AssetType.DEBT, rating_bucket="sovereign",
        maturity_date=date(2026, 11, 15), instrument_kind="t_bill", pct_to_nav=Decimal("80")),
        SimpleNamespace(asset_type=AssetType.CASH_EQUIVALENT, rating_bucket=None,
        maturity_date=None, instrument_kind="treps", pct_to_nav=Decimal("20"))]
    assert sum(row.percentage for row in rating_allocation(rows)) == Decimal("100")
    assert sum(row.percentage for row in instrument_allocation(rows)) == Decimal("100")
    assert {row.label: row.percentage for row in maturity_allocation(rows, date(2026, 10, 31), debt_type)} == {
        label: Decimal("80"), "Cash and TREPS": Decimal("20"),
    }


def test_reason_sentences_and_late_date(db):
    from app.models.enums import AssetType
    from app.services.fund_page.composition import build_composition
    from tests.services.fund_page.factories import add_disclosure_batch
    fund = scheme(db)
    fund.amc_name = "Alpha Mutual Fund"
    add_disclosure_batch(db, fund, date(2026, 9, 30), [
        ("Bond", None, Decimal("100"), AssetType.DEBT, None),
    ])
    result = build_composition(db, fund, date(2026, 11, 10))
    notes = {note.reason: note.sentence for note in result.state_notes}
    assert notes["file_late"] == "October's file from Alpha Mutual Fund is not in yet. Holdings and credit quality are from 30 Sep 2026."
    assert "no_rating_in_file" in notes
    assert any(note.card == "maturity" for note in result.state_notes)


def test_footer_beats_factsheet_for_the_same_month_even_if_factsheet_day_is_later(db):
    from app.services.fund_page.debt_composition import build_debt_profile
    fund = scheme(db)
    metric(db, fund, "portfolio_ytm", "file_footer", "6", period=date(2026, 9, 10))
    metric(db, fund, "portfolio_ytm", "factsheet", "7", period=date(2026, 9, 28))
    profile = build_debt_profile(db, fund, date(2026, 10, 31))
    assert profile.ytm == Decimal("6") and profile.basis["ytm"] == "file_footer"
    # A genuinely later month still wins.
    metric(db, fund, "portfolio_ytm", "factsheet", "8", period=date(2026, 10, 5))
    assert build_debt_profile(db, fund, date(2026, 10, 31)).ytm == Decimal("8")
