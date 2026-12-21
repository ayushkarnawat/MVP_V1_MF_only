import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.enums import AssetType
from app.models.reference import SchemeReportedValuation
from app.services.analytics.asset_allocation_lookthrough import build_debt_lookthrough
from app.services.analytics.lookthrough import compute_disclosure_scope
from tests.services.analytics.test_lookthrough import _scheme, _batch, _holding
from tests.services.fund_page.factories import make_session


@pytest.fixture
def db():
    session = make_session()
    yield session
    session.close()


def metric(db, fund, name, value, period=date(2026, 10, 31)):
    db.add(SchemeReportedValuation(scheme_id=fund.id, reference_period=period,
        metric=name, value=Decimal(value), basis="not_stated", method="file_footer",
        source_file="fixture", page=1))
    db.flush()


def scope(db):
    funds = [_scheme(db) for _ in range(2)]
    for fund in funds:
        fund.sebi_category = "Debt Scheme - Corporate Bond Fund"
    batches = {fund.id: _batch(db, fund, [("Bond", None, "100", AssetType.DEBT)])
        for fund in funds}
    return funds, SimpleNamespace(values=dict(zip((f.id for f in funds),
        (Decimal("100"), Decimal("900")))), schemes={f.id: f for f in funds},
        selected=batches, raw_rows=[], nav_as_of=date(2026, 10, 31),
        nav_dates={f.id: date(2026, 10, 31) for f in funds})


def test_coverage_is_per_metric_and_value(db):
    funds, book = scope(db)
    metric(db, funds[0], "portfolio_ytm", "6")
    metric(db, funds[1], "modified_duration", "0")
    result = build_debt_lookthrough(db, book)
    assert result.weighted_ytm == Decimal("6")
    assert result.weighted_modified_duration == Decimal("0")
    assert result.ytm_coverage.funds_total == result.duration_coverage.funds_total == 2
    assert result.ytm_coverage.funds_with_metric == 1
    assert result.ytm_coverage.value_pct == Decimal("10")
    assert result.duration_coverage.funds_with_metric == 1
    assert result.duration_coverage.value_pct == Decimal("90")
    assert result.coverage.funds_total == result.coverage.funds_looked_through == 2


def test_no_metric_has_zero_coverage(db):
    _, book = scope(db)
    result = build_debt_lookthrough(db, book)
    assert result.weighted_ytm is None and result.weighted_modified_duration is None
    assert result.ytm_coverage.funds_with_metric == result.duration_coverage.funds_with_metric == 0
    assert result.ytm_coverage.value_pct == result.duration_coverage.value_pct == Decimal("0")


def test_metrics_use_each_funds_cutoff(db):
    funds, book = scope(db)
    book.nav_as_of = book.nav_dates[funds[1].id] = date(2026, 9, 30)
    metric(db, funds[0], "portfolio_ytm", "6")
    metric(db, funds[0], "portfolio_ytm", "9", date(2026, 11, 30))
    metric(db, funds[1], "portfolio_ytm", "8")
    result = build_debt_lookthrough(db, book)
    assert result.weighted_ytm == Decimal("6")
    assert result.ytm_coverage.funds_with_metric == 1
    assert result.ytm_coverage.value_pct == Decimal("10")


def test_scope_retains_per_fund_cutoffs(db):
    funds, _ = scope(db)
    book = asyncio.run(compute_disclosure_scope(db, [], holdings=[
        _holding(funds[0], "100", date(2026, 10, 31)),
        _holding(funds[1], "900", date(2026, 9, 30)),
    ]))
    assert book.nav_as_of == date(2026, 9, 30)
    assert book.nav_dates == {funds[0].id: date(2026, 10, 31),
        funds[1].id: date(2026, 9, 30)}
