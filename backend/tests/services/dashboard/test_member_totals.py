import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.api import portfolio
from app.services.dashboard import portfolio_summary
from app.services.dashboard.schemas import RealizedSummary
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.context import HomeInputs, ScopeContext
from app.services.home.schemas import MemberOut
from app.services.home.series import ValueSeries
from tests.services.dashboard.test_portfolio_summary import _holding, _movers


@pytest.fixture
def summary(monkeypatch):
    def run(values, *, member=False, hidden=()):
        members = tuple(MemberOut(id=str(uuid.UUID(int=i + 1)), name=f"Person {i}", has_data=bool(rows))
                        for i, rows in enumerate(values))
        holdings = tuple(_holding(str(uuid.uuid4()), value=value or "0", invested="1.00",
                                  nav_unavailable=value is None).model_copy(update={"household_member_id": m.id})
                         for m, rows in zip(members, values) for value in rows)
        ctx = ScopeContext("member" if member else "aggregate", uuid.UUID(members[0].id) if member else None,
                           tuple(uuid.UUID(m.id) for m in members), members, None)
        inputs = HomeInputs(holdings, (), _movers(net_change="0", net_pct=None, previous_nav_date=None),
                            ValueSeries((), False, ()), None, False, ())
        monkeypatch.setattr(portfolio, "resolve_scope", lambda *args: ctx)
        monkeypatch.setattr(portfolio, "_load_inputs", AsyncMock(return_value=inputs))
        monkeypatch.setattr(portfolio, "_members", AsyncMock(return_value=None if member else
                            [m for i, m in enumerate(members) if i not in hidden]))
        monkeypatch.setattr(portfolio, "calculate_dashboard_xirr", lambda *args: DashboardXirrSummary(None, None))
        monkeypatch.setattr(portfolio, "compute_realized_summary", lambda *args: RealizedSummary(total="0", funds=[]))
        # No database is available: totals must use the holdings already loaded.
        return asyncio.run(portfolio._summary(None, SimpleNamespace(id=uuid.UUID(int=99)), ctx.member_id,
                                             datetime(2026, 12, 24, tzinfo=timezone.utc)))
    return run


@pytest.mark.parametrize("n", [1, 3, 6])
def test_member_totals_equal_the_single_member_summary(summary, n):
    values = [["10.005", "20.004"] for _ in range(n)]
    out = summary(values)
    totals = {t.id: t.value for t in out.member_totals}
    assert list(totals.values()) == [Decimal("30.01")] * n
    assert totals == {m.id: summary([rows], member=True).total_value for m, rows in zip(out.members, values)}


def test_member_without_holdings_is_zero(summary):
    out = summary([["12.00"], []])
    assert out.member_totals[1].value == Decimal("0.00")


def test_hidden_duplicate_member_is_not_listed(summary):
    out = summary([["12.00"], [], []], hidden=(1,))
    assert [t.id for t in out.member_totals] == [m.id for m in out.members]
    assert len(out.member_totals) == 2


def test_fund_without_price_is_left_out_as_today(summary):
    out = summary([["12.00", None], [None]])
    assert [t.value for t in out.member_totals] == [Decimal("12.00"), Decimal("0.00")]
    assert out.total_value == Decimal("12.00")


def test_totals_add_up_to_the_family_total(summary):
    out = summary([["10.005", "0.004"], ["20.005"], []])
    assert sum(t.value for t in out.member_totals) == out.total_value == Decimal("30.02")
    assert out.model_dump(mode="json")["member_totals"][0] == {"id": out.members[0].id, "value": "10.01"}


def test_single_member_summary_has_none(summary):
    assert summary([["12.00"]], member=True).member_totals is None


def test_holdings_total_keeps_per_row_rounding_and_price_exclusion():
    rows = [_holding("s1", value="1.005", invested="1"),
            _holding("s2", value="1.005", invested="1"),
            _holding("s3", value="100", invested="1", nav_unavailable=True)]
    assert portfolio_summary.holdings_total(rows) == Decimal("2.02")
