"""One TDS rule on every return path: netted into a same-folio same-day payout (which is
recorded gross), and an unmatched TDS contributes no cash flow (dashboard/xirr.py)."""
from datetime import date
from decimal import Decimal as D
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.enums import TransactionType as T
from app.models.transaction import Transaction
from app.services.analytics.benchmark import signed_flow_pairs
from app.services.analytics.benchmark_windows import WINDOWS, WindowContext, compute_window_rows
from app.services.dashboard.xirr import portfolio_cash_flows, portfolio_xirr
from app.services.fund_page.returns import _window_flows
from app.services.home.wealth import _period_flows

DAY = date(2026, 7, 1)
END = date(2026, 12, 1)
FOLIO = uuid4()
SCHEME = uuid4()


def txn(kind, amount, *, on=DAY, folio=FOLIO):
    return Transaction(id=uuid4(), folio_id=folio, type=kind, date=on,
                       amount=D(amount), units=D("0"), nav=D("0"))


def reference(rows):
    return [flow for flow in portfolio_cash_flows(rows, D("0"), price_date=END)[:-1]]


UNMATCHED = [txn(T.PURCHASE, "1000", on=date(2025, 7, 1)), txn(T.REDEMPTION, "1100"), txn(T.TDS, "50")]
WITH_PAYOUT = [txn(T.PURCHASE, "1000", on=date(2025, 7, 1)), txn(T.DIVIDEND_PAYOUT, "800"), txn(T.TDS, "80")]


@pytest.mark.parametrize("rows", [UNMATCHED, WITH_PAYOUT])
def test_benchmark_pairs_follow_portfolio_flows(rows):
    assert signed_flow_pairs(rows) == reference(rows)


@pytest.mark.parametrize("rows", [UNMATCHED, WITH_PAYOUT])
def test_wealth_flows_follow_portfolio_flows(rows):
    flows = _period_flows([(row, SCHEME) for row in rows], {})
    assert flows == [(day, -amount) for day, amount in reference(rows)]


@pytest.mark.parametrize("rows", [UNMATCHED, WITH_PAYOUT])
def test_fund_page_window_flows_follow_portfolio_flows(db_session, rows):
    ctx = SimpleNamespace(member_ids=[])
    flows = _window_flows(db_session, SimpleNamespace(id=SCHEME), ctx, rows, date(2025, 1, 1), END)
    assert flows == reference(rows)


@pytest.mark.parametrize("rows", [UNMATCHED, WITH_PAYOUT])
def test_benchmark_window_since_inception_follows_portfolio_xirr(rows):
    ctx = WindowContext(today=END, starts={w: None for w in WINDOWS},
                        portfolio_start_values={w: None for w in WINDOWS}, fund_start_values={})
    result = compute_window_rows(ctx, rows, D("200"), {})
    since_inception = next(row for row in result if row.window == "SI")
    expected = portfolio_xirr(rows, D("200"), price_date=END)
    assert D(since_inception.portfolio_xirr) == pytest.approx(expected, abs=D("0.000001"))


def test_unmatched_tds_changes_nothing():
    base = UNMATCHED[:2]
    assert signed_flow_pairs(UNMATCHED) == signed_flow_pairs(base)
    assert _period_flows([(r, SCHEME) for r in UNMATCHED], {}) == _period_flows([(r, SCHEME) for r in base], {})
    assert portfolio_xirr(UNMATCHED, D("0"), price_date=END) == portfolio_xirr(base, D("0"), price_date=END)


def test_tds_beside_payout_is_the_gross_figure():
    assert signed_flow_pairs(WITH_PAYOUT)[-1] == (DAY, D("880"))
