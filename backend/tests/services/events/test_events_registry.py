import asyncio
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import PortfolioEvent
from app.models.member_coverage import MemberCoverage
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.events import registry
from app.services.events.registry import (
    EventDraft, PriorWindow, prior_window, register_generator,
    run_after_import, run_after_import_detail, run_nightly,
)

NOW = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)


@pytest.fixture(params=["cas_member", "mfc_member", "mixed_member"])
def member_context(db_session, request, monkeypatch):
    monkeypatch.setattr(registry, "GENERATORS", {})
    user = User(phone_number="+919000009103", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Rahul", created_at=NOW)
    scheme = Scheme(name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="invented-101")
    db_session.add(folio)
    db_session.flush()
    routes = {"cas_member": (SourceCasType.CAMS, SourceCasType.CAMS),
              "mfc_member": (SourceCasType.MFCENTRAL, SourceCasType.MFCENTRAL),
              "mixed_member": (SourceCasType.CAMS, SourceCasType.MFCENTRAL)}[request.param]
    return SimpleNamespace(user_id=user.id, member_id=member.id, folio_id=folio.id, routes=routes)


def saved_import(db, context, *, start=date(2026, 4, 1), end=date(2026, 9, 30), index=0, when=None):
    when = when or NOW + timedelta(minutes=index)
    record = Import(household_member_id=context.member_id, status=ImportStatus.CONFIRMED,
                    source_cas_type=context.routes[min(index, 1)], statement_from_date=start,
                    statement_to_date=end, uploaded_at=when - timedelta(minutes=1), confirmed_at=when)
    db.add(record)
    db.flush()
    txn = Transaction(folio_id=context.folio_id, import_id=record.id, date=start, type=TransactionType.PURCHASE,
                      amount=Decimal("100"), units=Decimal("1"), nav=Decimal("100"), occurrence=index + 1)
    db.add(txn)
    db.flush()
    db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=record.id))
    source = "cas" if record.source_cas_type == SourceCasType.CAMS else "mfcentral"
    coverage = db.get(MemberCoverage, (context.member_id, source))
    if coverage is None:
        coverage = MemberCoverage(member_id=context.member_id, source=source)
        db.add(coverage)
    coverage.first_date, coverage.covered_to, coverage.last_import_id = start, end, record.id
    db.flush()
    return record


def register_dates(dates):
    def generator(db, context):
        return [EventDraft(context.member_id, "new_fund", "alpha", on, {"name": "Alpha"},
                           f"new_fund:{context.member_id}:alpha:{on}") for on in dates]
    register_generator("new_fund", generator)


def test_first_import_all_history(db_session, member_context):
    record = saved_import(db_session, member_context)
    register_dates([date(2026, 9, 15)])
    assert prior_window(db_session, member_context.member_id, record.id) is None
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert (result.written, result.new, result.history, result.new_kinds) == (1, 0, 1, ())
    assert db_session.scalar(select(PortfolioEvent)).from_history is True


def test_later_import_only_after_covered_to_is_new(db_session, member_context):
    saved_import(db_session, member_context)
    record = saved_import(db_session, member_context, index=1, end=date(2026, 10, 31))
    register_dates([date(2026, 9, 30), date(2026, 10, 1)])
    assert prior_window(db_session, member_context.member_id, record.id) == PriorWindow(date(2026, 4, 1), date(2026, 9, 30))
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert (result.written, result.new, result.history, result.new_kinds) == (2, 1, 1, ("new_fund",))


def test_earlier_history_import_is_history(db_session, member_context):
    saved_import(db_session, member_context)
    record = saved_import(db_session, member_context, index=1, start=date(2020, 1, 1), end=date(2026, 3, 31))
    register_dates([date(2020, 1, 1)])
    assert prior_window(db_session, member_context.member_id, record.id).first_date == date(2026, 4, 1)
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert (result.new, result.history) == (0, 1)


def test_same_period_other_route_writes_nothing_new(db_session, member_context):
    first = saved_import(db_session, member_context)
    register_dates([date(2026, 9, 15)])
    assert asyncio.run(run_after_import(db_session, first.id)) == 1
    repeat = saved_import(db_session, member_context, index=1)
    result = asyncio.run(run_after_import_detail(db_session, repeat.id))
    assert (result.written, result.new, result.history) == (0, 0, 0)
    assert len(list(db_session.scalars(select(PortfolioEvent)))) == 1


def test_failing_generator_does_not_stop_others(db_session, member_context, caplog):
    record = saved_import(db_session, member_context)

    def broken(db, context):
        db.add(PortfolioEvent(user_id=context.user_id, member_id=context.member_id,
                             kind="broken", subject="partial", occurred_on=NOW.date(), facts={}, dedupe_key="partial"))
        db.flush()
        raise RuntimeError("invented failure")

    register_generator("broken", broken)
    register_dates([date(2026, 9, 15)])
    assert asyncio.run(run_after_import(db_session, record.id)) == 1
    assert [e.kind for e in db_session.scalars(select(PortfolioEvent))] == ["new_fund"]
    assert "broken" in caplog.text


def test_prior_window_excludes_later_confirmed_imports(db_session, member_context):
    saved_import(db_session, member_context)
    current = saved_import(db_session, member_context, index=1, end=date(2026, 10, 31))
    saved_import(db_session, member_context, index=2, start=date(2010, 1, 1), end=date(2026, 11, 30))
    assert prior_window(db_session, member_context.member_id, current.id) == PriorWindow(date(2026, 4, 1), date(2026, 9, 30))


def test_nightly_uses_first_coverage_date_and_dedupes(db_session, member_context):
    saved_import(db_session, member_context)
    register_dates([date(2026, 3, 31), date(2026, 4, 1), date(2026, 10, 1)])
    assert asyncio.run(run_nightly(db_session, NOW)) == 3
    rows = list(db_session.scalars(select(PortfolioEvent).order_by(PortfolioEvent.occurred_on)))
    assert [row.from_history for row in rows] == [True, False, False]
    assert asyncio.run(run_nightly(db_session, NOW)) == 0


def test_nightly_no_coverage_is_history(db_session, member_context):
    register_dates([date(2026, 10, 1)])
    assert asyncio.run(run_nightly(db_session, NOW)) == 1
    assert db_session.scalar(select(PortfolioEvent)).from_history is True


def test_unconfirmed_and_foreign_member_imports_rejected(db_session, member_context):
    record = saved_import(db_session, member_context)
    with pytest.raises(LookupError):
        prior_window(db_session, uuid.uuid4(), record.id)
    record.status = ImportStatus.PENDING
    db_session.flush()
    with pytest.raises(ValueError):
        asyncio.run(run_after_import_detail(db_session, record.id))


def test_run_leaves_commit_to_caller(db_session, member_context):
    record = saved_import(db_session, member_context)
    db_session.commit()
    register_dates([date(2026, 9, 15)])
    assert asyncio.run(run_after_import(db_session, record.id)) == 1
    db_session.rollback()
    assert list(db_session.scalars(select(PortfolioEvent))) == []


def test_async_and_sync_generators_share_transaction(db_session, member_context):
    record = saved_import(db_session, member_context)
    register_dates([date(2026, 9, 15)])

    async def asynchronous(db, context):
        await asyncio.sleep(0)
        return [EventDraft(context.member_id, "async_fact", "alpha", date(2026, 10, 1), {},
                           f"async_fact:{context.member_id}:alpha:2026-10")]

    register_generator("async_fact", asynchronous)
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert result.written == 2
    db_session.rollback()
    assert list(db_session.scalars(select(PortfolioEvent))) == []


def test_async_failure_rolls_back_and_continues(db_session, member_context):
    record = saved_import(db_session, member_context)

    async def broken(db, context):
        db.add(PortfolioEvent(user_id=context.user_id, member_id=context.member_id,
                             kind="broken", subject="partial", occurred_on=NOW.date(),
                             facts={}, dedupe_key="async-partial"))
        db.flush()
        await asyncio.sleep(0)
        raise RuntimeError("invented async failure")

    register_generator("broken", broken)
    register_dates([date(2026, 9, 15)])
    assert asyncio.run(run_after_import(db_session, record.id)) == 1
    assert [e.kind for e in db_session.scalars(select(PortfolioEvent))] == ["new_fund"]


def test_builtin_generators_persist_and_dedupe_first_import(db_session, member_context):
    from app.services.events.generators import GENERATORS as builtins
    for kind, generator in builtins.items():
        register_generator(kind, generator)
    record = saved_import(db_session, member_context)
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert (result.written, result.new, result.history) == (2, 0, 2)
    rows = list(db_session.scalars(select(PortfolioEvent)))
    assert {e.kind for e in rows} == {"new_fund", "statement_imported"}
    assert all(isinstance(v, str) for e in rows for v in e.facts.values())
    assert asyncio.run(run_after_import_detail(db_session, record.id)).written == 0


def test_new_counts_only_written_non_history_events(db_session, member_context):
    saved_import(db_session, member_context)
    record = saved_import(db_session, member_context, index=1, end=date(2026, 10, 31))
    register_dates([date(2026, 9, 15), date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 2)])
    register_generator("other", lambda db, ctx: [EventDraft(ctx.member_id, "sip_started", "alpha",
        date(2026, 10, 3), {}, "sip-started")])
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert result.new_counts == {"new_fund": 2, "sip_started": 1}
    assert (result.written, result.new, result.history, result.new_kinds) == (4, 3, 1, ("new_fund", "sip_started"))
    assert asyncio.run(run_after_import_detail(db_session, record.id)).new_counts == {}


def test_failed_batch_does_not_contribute_new_counts(db_session, member_context):
    saved_import(db_session, member_context)
    record = saved_import(db_session, member_context, index=1, end=date(2026, 10, 31))

    def broken(db, ctx):
        return [EventDraft(ctx.member_id, "new_fund", "alpha", date(2026, 10, 1), {}, "rollback-count"),
                EventDraft(uuid.uuid4(), "new_fund", "foreign", date(2026, 10, 2), {}, "invalid-member")]

    register_generator("broken", broken)
    register_dates([date(2026, 10, 3)])
    result = asyncio.run(run_after_import_detail(db_session, record.id))
    assert result.new_counts == {"new_fund": 1}
    assert result.written == 1
    assert db_session.scalar(select(PortfolioEvent.id).where(PortfolioEvent.dedupe_key == "rollback-count")) is None
