import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from app.api import home, portfolio
from app.models.enums import ImportStatus
from app.models.imports import Import
from app.models.user import HouseholdMember, User
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.allocation import MemberValue, build_allocation
from app.services.home.context import HomeInputs, ScopeContext
from app.services.home.movers import compute_movers
from app.services.home.schemas import MemberOut
from app.services.home.series import build_value_series

NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)


@pytest.fixture
def member_views(db_session, monkeypatch):
    db = db_session
    user = User(phone_number='test-zero-members', created_at=NOW)
    db.add(user)
    db.flush()
    members = [HouseholdMember(user_id=user.id, name=name, created_at=NOW)
               for name in ('Test holder', 'Test duplicate', 'Test new member')]
    members[0].pan_lookup_hash = 'synthetic-pan-hash'
    members[1].detected_pan_hash = 'synthetic-pan-hash'
    members[1].detected_pan_encrypted = 'synthetic-ciphertext'
    db.add_all(members)
    db.flush()
    for member in members[:2]:
        db.add(Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=NOW))
    db.flush()
    ctx = ScopeContext('aggregate', None, tuple(m.id for m in members), tuple(
        MemberOut(id=str(m.id), name=m.name, has_data=i < 2) for i, m in enumerate(members)), None)
    allocation = build_allocation(total_value=Decimal('100'), mix=None,
        buckets={'equity': Decimal('100')}, members=[
            MemberValue(m.id, m.name, Decimal('100') if i == 0 else Decimal('0'))
            for i, m in enumerate(members)])
    inputs = HomeInputs((), (), compute_movers([], NOW.date(), 'fund'),
                        build_value_series({}, {}, []), date(2026, 12, 15), False, ())
    for module, loader in ((home, '_inputs'), (portfolio, '_load_inputs')):
        monkeypatch.setattr(module, 'resolve_scope', lambda *args: ctx)
        monkeypatch.setattr(module, loader, AsyncMock(return_value=inputs))
        monkeypatch.setattr(module, 'load_allocation', AsyncMock(return_value=allocation))
    monkeypatch.setattr(portfolio, 'calculate_dashboard_xirr', lambda *args: DashboardXirrSummary(None, None))
    return db, user, members


@pytest.mark.parametrize('route', [home._summary, home._allocation, portfolio._allocation])
def test_zero_value_unique_member_is_kept(member_views, route):
    db, user, members = member_views
    result = asyncio.run(route(db, user, None, NOW))
    ids = [m['id'] if isinstance(m, dict) else m.id for m in result.members]
    assert str(members[2].id) in ids


@pytest.mark.parametrize('route', [home._summary, home._allocation, portfolio._allocation])
def test_zero_value_duplicate_pan_member_is_hidden(member_views, route):
    db, user, members = member_views
    result = asyncio.run(route(db, user, None, NOW))
    ids = [m['id'] if isinstance(m, dict) else m.id for m in result.members]
    assert str(members[1].id) not in ids
    assert str(members[0].id) in ids


def test_member_counts_match_rows(member_views):
    db, user, _ = member_views
    result = asyncio.run(home._summary(db, user, None, NOW))
    assert result.members_total == len(result.members) == 2
    assert result.members_connected == sum(m.has_data for m in result.members) == 1
