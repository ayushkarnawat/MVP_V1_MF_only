from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import event

from app.config import settings
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import (
    BenchmarkIndexHistory, FundPeMonthly, IndexPeMonthly, NavHistory, SchemeTer,
)
from app.services.analytics.scorer_v2.inputs import load_inputs
from app.services.explore.peer_rule import PeerFlag
from app.services.settings import clear_settings_cache
from tests.services.fund_page.factories import add_scheme, make_session


AS_OF = date(2026, 11, 30)
CATEGORY = "Equity Scheme - Large Cap Fund"


@dataclass(frozen=True)
class SchemeRef:
    scheme_id: UUID
    amfi_code: str | None
    plan_type: str
    history_months: int


@dataclass
class PeerGroup:
    category_key: str
    plan_type: str
    full: list[SchemeRef]
    provisional: list[SchemeRef]
    flag: PeerFlag
    not_scored: dict[UUID, str]


@pytest.fixture
def db():
    with make_session() as session:
        yield session


def group(db, count=1):
    refs = []
    for i in range(count):
        scheme = add_scheme(db, f"inputs-{i}", CATEGORY, SchemePlanType.DIRECT, str(900000 + i))
        refs.append(SchemeRef(scheme.id, scheme.amfi_code, "DIRECT", 84))
    return PeerGroup(CATEGORY, "DIRECT", refs, [], "none", {})


def benchmark(db, on, value, kind=BenchmarkReturnType.TRI, key="nifty_100"):
    db.add(BenchmarkIndexHistory(index_name=key, date=on, return_type=kind,
                                value=Decimal(value)))


def test_nav_hole_is_none_not_forward_filled_beyond_7_days(db):
    pool = group(db, 2)
    pool.provisional = [pool.full.pop()]
    first, second = pool.full[0].scheme_id, pool.provisional[0].scheme_id
    db.add_all([
        NavHistory(scheme_id=first, date=AS_OF - timedelta(days=8), nav=Decimal("10")),
        NavHistory(scheme_id=second, date=AS_OF - timedelta(days=7), nav=Decimal("20")),
        NavHistory(scheme_id=first, date=AS_OF + timedelta(days=1), nav=Decimal("99")),
        NavHistory(scheme_id=first, date=date(2019, 11, 24), nav=Decimal("5")),
    ])
    db.flush()
    result = load_inputs(db, pool, AS_OF)
    assert len(result.month_ends) == 85
    assert result.month_ends[0] == date(2019, 11, 30)
    assert result.month_ends[-1] == AS_OF
    assert date(2020, 2, 29) in result.month_ends
    assert result.nav[first][0] == Decimal("5")
    assert result.nav[first][-1] is None
    assert result.nav[first][-2] is None
    assert result.nav[second][-1] == Decimal("20")
    assert all(len(series) == 85 for series in result.nav.values())


def test_bench_uses_tri_series(db):
    pool = group(db)
    benchmark(db, AS_OF - timedelta(days=2), "123")
    benchmark(db, AS_OF, "999", BenchmarkReturnType.PRICE)
    benchmark(db, AS_OF, "888", key="nifty_500")
    benchmark(db, AS_OF + timedelta(days=1), "777")
    db.flush()
    result = load_inputs(db, pool, AS_OF)
    assert len(result.bench) == 85
    assert result.bench[-1] == Decimal("123")
    assert result.bench[-2] is None


def test_rf_is_mean_of_month_end_tbill_yields(db):
    pool = group(db)
    benchmark(db, date(2019, 11, 29), "6", BenchmarkReturnType.PRICE, "tbill_91d")
    benchmark(db, AS_OF, "7", BenchmarkReturnType.PRICE, "tbill_91d")
    benchmark(db, date(2026, 11, 1), "99", BenchmarkReturnType.PRICE, "tbill_91d")
    db.flush()
    mean = (Decimal(6) * 84 + 7) / 85
    expected = (1 + mean / 100 * 91 / 365) ** (Decimal(365) / 91) - 1
    assert load_inputs(db, pool, AS_OF).rf_annual == expected


def test_rf_none_when_series_empty(db, monkeypatch):
    monkeypatch.setattr(settings, "risk_free_rate", Decimal("0.99"))
    assert load_inputs(db, group(db), AS_OF).rf_annual is None


@pytest.mark.parametrize("missing", [None, "fund", "index", "fund_null", "index_null"])
def test_pe_3m_mean_needs_all_three_months_else_none(db, missing):
    pool = group(db, 2)
    scheme_id = pool.full[0].scheme_id
    for i, month in enumerate([9, 10, 11]):
        on = date(2026, month, 1)
        if not (missing == "fund" and i == 1):
            db.add(FundPeMonthly(scheme_id=scheme_id, month=on,
                pe=None if missing == "fund_null" and i == 1 else Decimal(20 + i),
                coverage_pct=Decimal(100), basis="computed"))
        if not (missing == "index" and i == 1):
            db.add(IndexPeMonthly(index_key="nifty_100", month=on,
                pe=None if missing == "index_null" and i == 1 else Decimal(30 + i), source="test"))
    db.add(FundPeMonthly(scheme_id=scheme_id, month=date(2026, 12, 1),
                        pe=Decimal(99), coverage_pct=Decimal(100), basis="computed"))
    db.flush()
    result = load_inputs(db, pool, AS_OF)
    assert result.pe_fund_3m[scheme_id] == (None if missing in ("fund", "fund_null") else Decimal(21))
    assert result.pe_fund_3m[pool.full[1].scheme_id] is None
    assert result.pe_bench_3m == (None if missing in ("index", "index_null") else Decimal(31))


def test_ter_is_month_t(db):
    pool = group(db, 2)
    scheme_id = pool.full[0].scheme_id
    for month, value in [(10, "1.5"), (11, "1.2"), (12, "0.9")]:
        db.add(SchemeTer(scheme_id=scheme_id, reference_period=date(2026, month, 1),
                         ter_value=Decimal(value)))
    db.add(SchemeTer(scheme_id=pool.full[1].scheme_id,
                     reference_period=date(2026, 10, 1), ter_value=Decimal("2")))
    db.add(SchemeTer(scheme_id=pool.full[1].scheme_id,
                     reference_period=date(2026, 11, 1), ter_value=None))
    db.flush()
    result = load_inputs(db, pool, AS_OF)
    assert result.ter == {scheme_id: Decimal("1.2"), pool.full[1].scheme_id: Decimal("2")}
    from app.services.analytics.scorer_v2.inputs import ter_for

    current = ter_for(db, scheme_id, AS_OF)
    stale = ter_for(db, pool.full[1].scheme_id, AS_OF)
    assert (current.value, current.month, current.stale) == (Decimal("1.2"), date(2026, 11, 1), False)
    assert (stale.value, stale.month, stale.stale) == (Decimal("2"), date(2026, 10, 1), True)


def test_bulk_loads_use_constant_query_count(db):
    pool = group(db, 12)
    for ref in pool.full:
        db.add(NavHistory(scheme_id=ref.scheme_id, date=AS_OF, nav=Decimal(10)))
    benchmark(db, date(2019, 11, 30), "6", BenchmarkReturnType.PRICE, "tbill_91d")
    db.flush()
    counts = []
    statements = []

    def count(*args):
        statements.append(args[2])

    event.listen(db.bind, "before_cursor_execute", count)
    try:
        for size in [1, 12]:
            clear_settings_cache()
            statements.clear()
            subset = PeerGroup(CATEGORY, "DIRECT", pool.full[:size], [], "none", {})
            result = load_inputs(db, subset, AS_OF)
            assert len(result.nav) == size
            assert all(values[-1] == Decimal(10) for values in result.nav.values())
            counts.append(len(statements))
    finally:
        event.remove(db.bind, "before_cursor_execute", count)
    assert counts[0] == counts[1]
    assert 0 < counts[0] <= 10
