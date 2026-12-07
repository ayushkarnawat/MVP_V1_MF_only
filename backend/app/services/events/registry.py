"""Generate portfolio facts inside the caller's transaction."""
import logging
import inspect
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from collections import Counter
from datetime import date, datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.folio import Folio
from app.models.imports import Import, ImportStatus
from app.models.journal import PortfolioEvent
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from app.services.import_.coverage import coverage_for_member

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PriorWindow:
    first_date: date
    covered_to: date


@dataclass(frozen=True)
class EventContext:
    user_id: uuid.UUID
    member_id: uuid.UUID | None
    import_id: uuid.UUID | None
    now: datetime
    window: PriorWindow | None


@dataclass(frozen=True)
class EventDraft:
    member_id: uuid.UUID | None
    kind: str
    subject: str
    occurred_on: date
    facts: dict
    dedupe_key: str


@dataclass(frozen=True)
class RunResult:
    written: int
    new: int
    history: int
    new_kinds: tuple[str, ...]
    new_counts: dict[str, int] = field(default_factory=dict)


Generator = Callable[[Session, EventContext], list[EventDraft] | Awaitable[list[EventDraft]]]
GENERATORS: dict[str, Generator] = {}


def register_generator(kind: str, fn: Generator) -> None:
    GENERATORS[kind] = fn


def _confirmed(db, import_id) -> Import:
    record = db.get(Import, import_id)
    if record is None:
        raise LookupError("Import not found")
    if record.status != ImportStatus.CONFIRMED or record.confirmed_at is None:
        raise ValueError("Import is not confirmed")
    return record


def prior_window(db, member_id, import_id) -> PriorWindow | None:
    record = _confirmed(db, import_id)
    if record.household_member_id != member_id:
        raise LookupError("Import not found")
    records = list(db.scalars(select(Import).where(
        Import.household_member_id == member_id, Import.id != import_id,
        Import.status == ImportStatus.CONFIRMED, Import.confirmed_at < record.confirmed_at,
    )))
    if not records:
        return None
    ids = [row.id for row in records]
    linked = select(TransactionImport.transaction_id).where(
        TransactionImport.transaction_id == Transaction.id,
        TransactionImport.transaction_date == Transaction.date,
        TransactionImport.import_id.in_(ids),
    ).exists()
    first = db.scalar(select(func.min(Transaction.date)).join(Folio, Folio.id == Transaction.folio_id).where(
        Folio.household_member_id == member_id, or_(Transaction.import_id.in_(ids), linked),
    ))
    ends = [r.statement_to_date or r.confirmed_at.date() for r in records]
    # A quiet statement can have no transaction or opening row.
    if first is None:
        first = min(r.statement_from_date or r.statement_to_date or r.confirmed_at.date() for r in records)
    return PriorWindow(first, max(ends))


def _sqlite_transaction(db) -> None:
    connection = db.connection()
    if connection.dialect.name == "sqlite" and not connection.connection.driver_connection.in_transaction:
        # Legacy sqlite3 transaction mode otherwise commits a released outermost savepoint.
        connection.exec_driver_sql("BEGIN")


async def _run(db, context: EventContext) -> RunResult:
    _sqlite_transaction(db)
    new = history = 0
    kinds = set()
    counts = Counter()
    for kind, generator in tuple(GENERATORS.items()):
        batch_new = batch_history = 0
        batch_kinds = set()
        batch_counts = Counter()
        try:
            with db.begin_nested():
                drafts = generator(db, context)
                if inspect.isawaitable(drafts):
                    drafts = await drafts
                for draft in drafts:
                    if draft.member_id is not None and db.scalar(select(HouseholdMember.id).where(
                        HouseholdMember.id == draft.member_id, HouseholdMember.user_id == context.user_id,
                    )) is None:
                        raise ValueError("Event member belongs to another account")
                    if db.scalar(select(PortfolioEvent.id).where(PortfolioEvent.dedupe_key == draft.dedupe_key)) is not None:
                        continue
                    window = context.window
                    from_history = window is None or draft.occurred_on < window.first_date
                    if context.import_id is not None and window is not None:
                        from_history = from_history or draft.occurred_on <= window.covered_to
                    try:
                        with db.begin_nested():
                            event = PortfolioEvent(user_id=context.user_id, member_id=draft.member_id,
                                kind=draft.kind, subject=draft.subject, occurred_on=draft.occurred_on,
                                facts=draft.facts, dedupe_key=draft.dedupe_key, from_history=from_history,
                                created_at=context.now)
                            db.add(event)
                            db.flush()
                            # An alert failure must never drop the journal events of this batch, so it
                            # gets its own savepoint and its own handler.
                            try:
                                from app.services.explore.watchlist import emit_watchlist_alerts
                                with db.begin_nested():
                                    emit_watchlist_alerts(db, event)
                            except Exception:
                                logger.warning("Watchlist alert failed for event kind %s", event.kind, exc_info=True)
                    except IntegrityError:
                        if db.scalar(select(PortfolioEvent.id).where(PortfolioEvent.dedupe_key == draft.dedupe_key)) is None:
                            raise
                        continue
                    if from_history:
                        batch_history += 1
                    else:
                        batch_new += 1
                        batch_kinds.add(draft.kind)
                        batch_counts[draft.kind] += 1
        except Exception:
            logger.warning("Journal event generator failed: %s", kind)
            continue
        new += batch_new
        history += batch_history
        kinds.update(batch_kinds)
        counts.update(batch_counts)
    return RunResult(new + history, new, history, tuple(sorted(kinds)), dict(counts))


async def run_after_import_detail(db, import_id) -> RunResult:
    record = _confirmed(db, import_id)
    member = db.get(HouseholdMember, record.household_member_id)
    window = prior_window(db, member.id, record.id)
    return await _run(db, EventContext(member.user_id, member.id, record.id, record.confirmed_at, window))


async def run_after_import(db, import_id: uuid.UUID) -> int:
    return (await run_after_import_detail(db, import_id)).written


async def run_nightly(db, now: datetime) -> int:
    written = 0
    for member in db.scalars(select(HouseholdMember).order_by(HouseholdMember.id)):
        coverage = coverage_for_member(db, member.id)
        first = min((r.first_date for r in coverage if r.first_date is not None), default=None)
        end = max((r.covered_to for r in coverage if r.covered_to is not None), default=None)
        window = PriorWindow(first, end or first) if first is not None else None
        written += (await _run(db, EventContext(member.user_id, member.id, None, now, window))).written
    return written
