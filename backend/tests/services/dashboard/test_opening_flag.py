import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.enums import CostSource, ImportStatus, PlanType, TransactionOrigin, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard import holdings, xirr
from app.services.dashboard.portfolio_schemas import PortfolioSummaryResponse
from app.services.dashboard.portfolio_summary import compute_portfolio_summary
from app.services.dashboard.schemas import AggregateHoldingsResponse, HoldingRow, MemberHoldingsResponse, OpeningLotInfo, RealizedSummary
from tests.services.dashboard.test_portfolio_summary import _movers


TODAY = date(2026, 10, 23)
START = date(2025, 10, 23)
NOW = datetime(2026, 10, 23, 13, tzinfo=timezone.utc)


@pytest.fixture
def opening_book(db_session, monkeypatch):
    class Clock(date):
        @classmethod
        def today(cls):
            return cls(2026, 10, 23)

    monkeypatch.setattr(holdings, 'date', Clock)
    monkeypatch.setattr(xirr, 'date', Clock)
    db = db_session
    user = User(phone_number='+919000000692', created_at=NOW)
    db.add(user)
    db.flush()
    members = [HouseholdMember(user_id=user.id, name=f'Invented Investor {n}', created_at=NOW)
               for n in range(2)]
    db.add_all(members)
    db.flush()

    def position(member, *, origin=TransactionOrigin.CAS_ROW, closed=False, priced=True):
        scheme = Scheme(name='Alpha Equity Fund', amc_name='Invented AMC', sebi_category='Equity')
        db.add(scheme)
        db.flush()
        folio = Folio(household_member_id=member.id, scheme_id=scheme.id,
                      folio_number='OPENING-SYNTHETIC', plan_type=PlanType.DIRECT)
        imported = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=NOW)
        db.add_all([folio, imported])
        db.flush()
        kind = TransactionType.PURCHASE if origin == TransactionOrigin.CAS_ROW else TransactionType.OPENING_BALANCE
        db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=kind, origin=origin,
            date=START, amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10'),
            cost_source=CostSource.CAS_COST))
        if closed:
            db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.REDEMPTION,
                date=TODAY, amount=Decimal('120'), units=Decimal('10'), nav=Decimal('12')))
        if priced:
            db.add(NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal('12')))
        db.flush()
        opening = OpeningLotInfo(units='10', since=START, cost_source='cas_cost') if origin == TransactionOrigin.CAS_OPENING else None
        row = HoldingRow(scheme_id=str(scheme.id), scheme_name=scheme.name, amc_name=scheme.amc_name,
            household_member_id=str(member.id), household_member_name=member.name, plan_type=PlanType.DIRECT,
            units_held='10', average_nav='10', current_nav='12' if priced else None,
            current_nav_date=TODAY if priced else None, amount_invested='100',
            current_value='120' if priced else None, current_profit_total='20' if priced else None,
            realized_gain='0', unrealized_gain='20' if priced else None, today_gain=None,
            opening_lot=opening, nav_unavailable=not priced)
        return None if closed else row

    yield SimpleNamespace(db=db, user=user, members=members, position=position)
    for member in members:
        holdings.invalidate_holdings_cache(member.id)


def summary(book, member_ids, rows):
    return compute_portfolio_summary(rows, xirr.calculate_dashboard_xirr(book.db, member_ids, rows),
        holdings.compute_realized_summary(book.db, member_ids),
        _movers(net_change='0', net_pct=None, previous_nav_date=None))


def test_summary_has_opening_lot_true_when_an_opening_lot_is_held(opening_book):
    b = opening_book
    row = b.position(b.members[0], origin=TransactionOrigin.CAS_OPENING)
    result = summary(b, [b.members[0].id], [row])
    assert result.has_opening_lot is True
    assert result.total_invested == Decimal('100')


@pytest.mark.parametrize('origin', [TransactionOrigin.CAS_ROW, TransactionOrigin.MANUAL])
def test_summary_has_opening_lot_false_without(opening_book, origin):
    b = opening_book
    row = b.position(b.members[0], origin=origin)
    assert summary(b, [b.members[0].id], [row]).has_opening_lot is False


def test_summary_flag_covers_a_closed_opening_lot_in_lifetime_figures(opening_book):
    b = opening_book
    b.position(b.members[0], origin=TransactionOrigin.CAS_OPENING, closed=True)
    result = summary(b, [b.members[0].id], [])
    assert result.has_opening_lot is True
    assert result.total_value == 0 and result.realized_gain == Decimal('20')
    assert result.lifetime_xirr is not None and result.current_holdings_xirr is None


@pytest.mark.parametrize('closed', [False, True])
def test_xirr_bundle_flag_matches(opening_book, closed):
    b = opening_book
    row = b.position(b.members[0], origin=TransactionOrigin.CAS_OPENING, closed=closed)
    rows = [] if row is None else [row]
    result = xirr.calculate_dashboard_xirr(b.db, [b.members[0].id], rows)
    assert result.has_opening_lot is True
    assert result.has_opening_lot == summary(b, [b.members[0].id], rows).has_opening_lot


def test_flag_respects_member_scope_and_excludes_unpriced_opening_funds(opening_book):
    b = opening_book
    first = b.position(b.members[0])
    second = b.position(b.members[1], origin=TransactionOrigin.CAS_OPENING)
    assert summary(b, [b.members[0].id], [first]).has_opening_lot is False
    assert summary(b, [b.members[1].id], [second]).has_opening_lot is True
    assert summary(b, [m.id for m in b.members], [first, second]).has_opening_lot is True
    excluded = second.model_copy(update={'current_value': None, 'nav_unavailable': True})
    assert summary(b, [m.id for m in b.members], [first, excluded]).has_opening_lot is False


def test_empty_scope_has_no_opening_lot(opening_book):
    assert summary(opening_book, [], []).has_opening_lot is False


def test_opening_flag_response_defaults_and_serialization():
    empty = RealizedSummary(total='0', funds=[])
    member = MemberHoldingsResponse(holdings=[], realized_summary=empty,
                                   lifetime_xirr=None, current_holdings_xirr=None)
    family = AggregateHoldingsResponse(holdings=[], realized_summary=empty, members=[])
    for response in (member, family):
        assert response.model_dump(mode='json')['has_opening_lot'] is False
    assert PortfolioSummaryResponse.model_fields['has_opening_lot'].default is False


@pytest.mark.parametrize('origin', [TransactionOrigin.CAS_ROW, TransactionOrigin.CAS_OPENING, TransactionOrigin.MANUAL])
def test_async_flag_equals_any_row_opening_lot_for_same_scope(opening_book, origin):
    b = opening_book
    b.position(b.members[0], origin=origin)
    rows = asyncio.run(holdings.compute_holdings(b.db, [b.members[0].id], stored_only=True))
    expected = any(row.opening_lot is not None for row in rows)
    assert expected is (origin == TransactionOrigin.CAS_OPENING)
    assert summary(b, [b.members[0].id], rows).has_opening_lot is expected


@pytest.mark.parametrize('closed', [False, True])
def test_async_opening_flag_reaches_member_and_family_responses(opening_book, closed):
    from app.api.dashboard import get_member_holdings
    from app.api.portfolio import _summary
    from app.services.dashboard.aggregate import get_aggregate_holdings

    b = opening_book
    b.position(b.members[0], origin=TransactionOrigin.CAS_OPENING, closed=closed)
    b.position(b.members[1])
    for response in (
        asyncio.run(get_member_holdings(b.members[0].id, user=b.user, db=b.db)),
        asyncio.run(get_aggregate_holdings(b.db, b.user.id)),
        asyncio.run(_summary(b.db, b.user, b.members[0].id, NOW)),
        asyncio.run(_summary(b.db, b.user, None, NOW)),
    ):
        assert response.model_dump(mode='json')['has_opening_lot'] is True
    for response in (
        asyncio.run(get_member_holdings(b.members[1].id, user=b.user, db=b.db)),
        asyncio.run(_summary(b.db, b.user, b.members[1].id, NOW)),
    ):
        assert response.model_dump(mode='json')['has_opening_lot'] is False
