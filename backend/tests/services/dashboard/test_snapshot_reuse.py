import asyncio
import socket
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import event

from app.models.enums import ImportStatus, TransactionType
from app.models.imports import Import
from app.models.snapshot import PortfolioSnapshot
from app.models.transaction import Transaction
from app.services.dashboard import snapshots
from tests.services.dashboard.test_snapshots import _session, _household_member, _folio_with_purchase, seed_nav


@pytest.fixture
def history(monkeypatch):
    clock = [datetime(2026, 4, 15, 12, tzinfo=timezone.utc)]

    class ClockDate(date):
        @classmethod
        def today(cls):
            return clock[0].date()

    class ClockDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)

    connect = socket.socket.connect

    def refuse(sock, address):
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return connect(sock, address)
        raise AssertionError("Network is forbidden in this test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(snapshots, "date", ClockDate)
    monkeypatch.setattr(snapshots, "datetime", ClockDatetime)
    monkeypatch.setattr(snapshots, "today_ist", lambda: clock[0].astimezone(
        timezone(timedelta(hours=5, minutes=30))).date(), raising=False)
    monkeypatch.setattr(snapshots, "warm_nav_history", AsyncMock())
    compute = AsyncMock(wraps=snapshots._compute_member_months)
    monkeypatch.setattr(snapshots, "_compute_member_months", compute)
    db = _session()
    member = _household_member(db)
    folio, scheme = _folio_with_purchase(db, member, date(2026, 2, 15),
                                       Decimal("100"), Decimal("10"), Decimal("10"))
    yield db, member, folio, scheme, clock, compute
    db.close()
    db.get_bind().dispose()


def visit(history):
    db, member, *_ = history
    return asyncio.run(snapshots.get_snapshots(db, [member.id]))


def test_second_visit_same_day_writes_nothing(history):
    db, _, _, _, _, compute = history
    first = visit(history)
    writes = []

    def record(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
            writes.append(statement)

    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        assert visit(history) == first
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)
    assert compute.call_count == 1
    assert writes == []


def test_incomplete_history_is_retried_once_the_next_day(history):
    _, _, _, _, clock, compute = history
    visit(history)
    clock[0] += timedelta(days=1)
    visit(history)
    assert compute.call_count == 2
    visit(history)
    assert compute.call_count == 2


def test_new_transactions_rebuild_at_once(history):
    db, member, folio, _, clock, compute = history
    seed_nav(db, folio.scheme_id, date(2026, 2, 28), "20")
    assert visit(history)[0].total_value == "200.00"
    imp = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED,
                 uploaded_at=clock[0], confirmed_at=clock[0])
    db.add(imp)
    db.add(Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=imp.id,
                       type=TransactionType.PURCHASE, date=date(2026, 2, 20),
                       amount=Decimal("50"), units=Decimal("5"), nav=Decimal("10")))
    db.commit()
    assert visit(history)[0].total_value == "300.00"
    assert compute.call_count == 2


def test_new_month_rebuilds_at_once(history):
    db, _, folio, _, clock, compute = history
    seed_nav(db, folio.scheme_id, date(2026, 2, 28), "20")
    visit(history)
    clock[0] = datetime(2026, 4, 30, 19, tzinfo=timezone.utc)  # May 1 in India.
    rows = visit(history)
    assert rows[-1].snapshot_month == date(2026, 4, 30)
    assert compute.call_count == 2


@pytest.mark.parametrize("nav", ["0", "20"])
def test_missing_price_that_arrives_rebuilds_at_the_next_visit(history, nav):
    db, _, folio, _, _, compute = history
    assert all(row.is_partial for row in visit(history))
    seed_nav(db, folio.scheme_id, date(2026, 2, 28), nav)
    rows = visit(history)
    assert not any(row.is_partial for row in rows)
    assert rows[0].total_value == ("0.00" if nav == "0" else "200.00")
    assert compute.call_count == 2


def test_price_for_a_later_month_does_not_rebuild(history):
    db, _, folio, _, _, compute = history
    visit(history)
    seed_nav(db, folio.scheme_id, date(2026, 4, 1), "20")
    assert all(row.is_partial for row in visit(history))
    assert compute.call_count == 1


def test_complete_history_is_never_rebuilt(history):
    db, _, folio, _, clock, compute = history
    seed_nav(db, folio.scheme_id, date(2026, 2, 28), "20")
    first = visit(history)
    clock[0] += timedelta(days=2)
    assert visit(history) == first
    assert compute.call_count == 1


def test_price_query_uses_latest_missing_month_and_ignores_negative_nav(history):
    db, _, folio, _, _, compute = history
    visit(history)
    seed_nav(db, folio.scheme_id, date(2026, 2, 1), "-1")
    seed_nav(db, folio.scheme_id, date(2026, 3, 31), "20")
    rows = visit(history)
    assert [row.is_partial for row in rows] == [True, False]
    assert compute.call_count == 2
    visit(history)
    assert compute.call_count == 2  # The March price cannot repair February.


@pytest.mark.parametrize("computed_at, rebuild", [
    (datetime(2026, 4, 14, 18, 29), True),
    (datetime(2026, 4, 14, 18, 30), False),
    (datetime(2026, 4, 15, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))), False),
])
def test_partial_retry_uses_india_date_and_naive_utc(history, computed_at, rebuild):
    db, *_ = history
    visit(history)
    rows = db.query(PortfolioSnapshot).order_by(PortfolioSnapshot.snapshot_month).all()
    for row in rows:
        row.computed_at = computed_at
    assert snapshots._must_rebuild(db, rows, 0, date(2026, 4, 15)) is rebuild
