from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import event

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme
from app.services.explore.pool_monthly import (
    effective_annual_from_tbill, load_pool_monthly, month_grid, monthly_returns,
)
from uuid import UUID

SID = UUID(int=101)


def test_grid_is_37_month_ends():
    grid = month_grid(date(2026, 11, 30), 37)
    assert len(grid) == 37
    assert (grid[0], grid[-1]) == (date(2023, 11, 30), date(2026, 11, 30))
    assert month_grid(date(2026, 12, 8), 37) == grid
    assert month_grid(date(2024, 3, 1), 2) == [date(2024, 1, 31), date(2024, 2, 29)]


def load(db):
    return load_pool_monthly(db, [SID], benchmark_key="nifty_500", tbill_series="tbill_91d",
                             reference=date(2026, 11, 30), points=37)


def test_prices_aligned_none_before_first_nav(db_session):
    db_session.add(Scheme(id=SID, name="Fiction Growth", amc_name="Fiction AMC", sebi_category="Equity"))
    db_session.flush()
    db_session.add(NavHistory(scheme_id=SID, date=date(2024, 1, 15), nav=Decimal("100")))
    db_session.flush()
    result = load(db_session)
    assert result.prices[SID] == [None, None] + [Decimal("100")] * 35


def test_benchmark_and_tbill_walk_carries_last_value_forward(db_session):
    start = date(2023, 11, 30)
    for name, kind, lag, value in [("nifty_500", BenchmarkReturnType.TRI, 40, "1000"),
                                   ("tbill_91d", BenchmarkReturnType.PRICE, 120, "6")]:
        db_session.add(BenchmarkIndexHistory(index_name=name, return_type=kind,
                                            date=start - timedelta(days=lag), value=Decimal(value)))
    db_session.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.PRICE,
                                        date=start, value=Decimal("9999")))
    db_session.flush()
    result = load(db_session)
    assert result.benchmark == [Decimal("1000")] * 37
    assert result.tbill_pct == [Decimal("6")] * 37


def test_monthly_returns_none_on_gap_or_zero_price():
    assert monthly_returns([None, Decimal(2), Decimal(3), None, Decimal(0), Decimal(2)]) == [
        None, Decimal("0.5"), None, None, None,
    ]


def test_effective_annual_matches_hand_value():
    assert abs(effective_annual_from_tbill(Decimal("6")) - Decimal("0.0613648334549134")) < Decimal("1e-12")
    assert effective_annual_from_tbill(Decimal(0)) == 0


def test_loader_is_read_only(db_session):
    calls = []
    def before_flush(*args):
        calls.append(True)
    event.listen(db_session, "before_flush", before_flush)
    try:
        load(db_session)
        assert not calls
        assert not db_session.new and not db_session.dirty and not db_session.deleted
    finally:
        event.remove(db_session, "before_flush", before_flush)
