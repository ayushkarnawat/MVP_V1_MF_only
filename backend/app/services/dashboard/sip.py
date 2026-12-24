"""Follow SIP due dates against the latest statement covering each folio."""

from __future__ import annotations

import calendar
import uuid
from collections import defaultdict
from datetime import date, timedelta
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models.enums import TransactionType, ImportStatus
from app.models.imports import Import
from app.models.transaction_import import TransactionImport
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import _LOT_CONSUMING_TYPES, _process_folio_lots
from app.services.dashboard.schemas import SipMonthlyRow, SipRow


def _add_months_clamped(anchor: date, months: int) -> date:
    """anchor's day-of-month, `months` months later (negative allowed, for
    projecting backward), clamped to the target month's actual length."""
    month_index = anchor.month - 1 + months
    year = anchor.year + month_index // 12
    month = month_index % 12 + 1
    day = min(anchor.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _next_due_on_or_after(anchor: date, today: date) -> date:
    """First monthly-cadence occurrence of anchor's day-of-month that
    falls on or after today. Loop bound is small in practice — an anchor
    a decade stale is ~120 iterations of pure date arithmetic."""
    months = 0
    candidate = anchor
    while candidate < today:
        months += 1
        candidate = _add_months_clamped(anchor, months)
    return candidate

def _folio_transactions_by_id(
    db: Session, folios: list[Folio]
) -> dict[uuid.UUID, list[Transaction]]:
    """Single batched query for every given folio's transactions, ordered
    exactly like holdings.py's per-folio query (same-date redemptions
    sorted after purchases, so _process_folio_lots gets correctly-ordered
    input) — replaces what would otherwise be one query per folio."""
    folio_ids = [f.id for f in folios]
    if not folio_ids:
        return {}
    transactions = (
        db.query(Transaction)
        .filter(Transaction.folio_id.in_(folio_ids))
        .order_by(
            Transaction.date,
            case((Transaction.type.in_(_LOT_CONSUMING_TYPES), 1), else_=0),
            Transaction.id,
        )
        .all()
    )
    by_folio: dict[uuid.UUID, list[Transaction]] = defaultdict(list)
    for txn in transactions:
        by_folio[txn.folio_id].append(txn)
    return by_folio


def _schemes_by_id(db: Session, folios: list[Folio]) -> dict[uuid.UUID, Scheme]:
    """Single batched query for every distinct scheme referenced by the
    given folios — replaces a per-folio `db.get(Scheme, ...)`, which would
    otherwise emit one query per folio (SQLAlchemy's default
    expire_on_commit forces a reload on every db.get() call once the
    session has committed, so identity-map caching doesn't save this)."""
    scheme_ids = {f.scheme_id for f in folios}
    if not scheme_ids:
        return {}
    schemes = db.query(Scheme).filter(Scheme.id.in_(scheme_ids)).all()
    return {s.id: s for s in schemes}


@dataclass(frozen=True)
class SipSeries:
    amount: Decimal          # the latest instalment's amount
    parallel: int
    last_date: date
    first_date: date
    amounts: frozenset = frozenset()  # every amount this series was paid at


def _same_sip(a: Decimal, b: Decimal) -> bool:
    """From 1 July 2020 a 0.005% stamp duty is taken from each instalment
    (53,712.50 -> 53,709.81), so one SIP's amount shifts slightly. Amounts
    within 0.01% (at least Rs 0.05, for paisa rounding) are one SIP; clearly
    different amounts stay separate series (decided 6 Oct)."""
    return abs(a - b) <= max(max(a, b) * Decimal("0.0001"), Decimal("0.05"))


def sip_series(transactions: list[Transaction]) -> list[SipSeries]:
    grouped = defaultdict(list)
    for txn in transactions:
        if txn.type == TransactionType.PURCHASE_SIP:
            grouped[txn.amount].append(txn.date)
    clusters: list[list[Decimal]] = []
    for amount in sorted(grouped):
        # Compared with the series' first amount, so small steps can't chain
        # two different SIPs together (review L6).
        if clusters and _same_sip(clusters[-1][0], amount):
            clusters[-1].append(amount)
        else:
            clusters.append([amount])
    out = []
    for cluster in clusters:
        dated = [(day, amount) for amount in cluster for day in grouped[amount]]
        counts = defaultdict(int)
        for day, _ in dated:
            counts[day.year, day.month] += 1
        last_day = max(day for day, _ in dated)
        latest = max(amount for day, amount in dated if day == last_day)
        out.append(SipSeries(latest, max(counts.values()), last_day, min(day for day, _ in dated),
                             frozenset(cluster)))
    return out


def missed_instalments(last_date: date, reference: date) -> int:
    return max(0, (reference.year-last_date.year)*12 + reference.month-last_date.month-1)


def _references(db: Session, folios: list[Folio]) -> dict[uuid.UUID, date]:
    if not folios:
        return {}
    return dict(db.query(Transaction.folio_id, func.max(Import.statement_to_date))
                .join(TransactionImport, (TransactionImport.transaction_id == Transaction.id)
                      & (TransactionImport.transaction_date == Transaction.date))
                .join(Import, Import.id == TransactionImport.import_id)
                .filter(Transaction.folio_id.in_([f.id for f in folios]),
                        Import.status == ImportStatus.CONFIRMED)
                .group_by(Transaction.folio_id).all())


GRACE_DAYS = 7
STOP_AFTER_MISSED = 3


@dataclass
class SipStream:
    paid: list[tuple[date, Decimal]]
    per_month: int = 1
    frequent: bool = False
    amount_group: int = 0

    @property
    def last_date(self) -> date:
        return self.paid[-1][0]

    @property
    def first_date(self) -> date:
        return self.paid[0][0]

    @property
    def amount(self) -> Decimal:
        return self.paid[-1][1]

    @property
    def every(self) -> int:
        recent = self.paid[-7:]
        gaps = sorted(_gap_months(a[0], b[0]) for a, b in zip(recent, recent[1:]))
        return gaps[(len(gaps) - 1) // 2] if len(gaps) >= 2 else 1

    def due(self, n: int) -> date:
        return _add_months_clamped(self.last_date, n * self.every)

    def missed(self, as_of: date) -> int:
        if self.frequent:
            return STOP_AFTER_MISSED if (as_of - self.last_date).days > 30 else 0
        last, every, covered = self.last_date, self.every, as_of - timedelta(days=GRACE_DAYS)
        n = 0
        while _add_months_clamped(last, (n + 1) * every) <= covered:
            n += 1
        return n


def _gap_months(start: date, end: date) -> int:
    # Nearest month using the mean 30.44-day month, without float arithmetic.
    return max(1, ((end - start).days * 100 + 1522) // 3044)


def _without_reversed(transactions: list[Transaction]) -> list[Transaction]:
    paid = [t for t in transactions if t.type == TransactionType.PURCHASE_SIP]
    reversals = sorted((t for t in transactions if t.type == TransactionType.REVERSAL), key=lambda t: t.date)
    for reversal in reversals:
        hits = [t for t in paid if 0 <= (reversal.date - t.date).days <= 30
                and abs(t.units) == abs(reversal.units)]
        if hits:
            paid.remove(max(hits, key=lambda t: t.date))
    return sorted(paid, key=lambda t: t.date)


def _is_frequent(gaps: list[int]) -> bool:
    """Weekly or daily: nearly every payment follows the last within a week or so. Equal SIPs a few days
    apart (the 5th and the 8th) also have small gaps, but a long one every month."""
    return len(gaps) >= 5 and 1 <= gaps[len(gaps) // 2] <= 8 and gaps[len(gaps) * 4 // 5] <= 14


def _take_in_late_payments(stream: SipStream, open_streams: list[SipStream]) -> None:
    """A debit more than a week late starts a stream of its own. When the SIP then carries on after a hole that
    such a short stream fits into, its payments are the missing instalments, not another SIP."""
    (start, _), (end, _) = stream.paid[-2:]
    missing = _gap_months(start, end) // stream.every - 1
    for late in list(open_streams):
        if missing <= 0:
            return
        if (late is not stream and len(late.paid) <= missing and len(late.paid) < len(stream.paid)
                and start < late.first_date and late.last_date < end):
            stream.paid = sorted(stream.paid + late.paid)
            open_streams.remove(late)
            missing -= len(late.paid)


def _continues(old: SipStream, new: SipStream, as_of: date) -> bool:
    """Is `new` the same SIP as `old`, with another amount or day? Only when `old` has really stopped paying:
    otherwise a second SIP in the folio would hide the first one."""
    due, grace = old.due(1), timedelta(days=GRACE_DAYS)
    if old.frequent or new.frequent or not old.last_date < new.first_date < old.due(2) - grace:
        return False
    equal = old.amount_group == new.amount_group
    if not equal and new.first_date < due - grace:
        # Another amount, begun while the old one was not due yet: a second SIP. The old one may be paused, or
        # quarterly with too few payments to know it; hiding it would be worse than showing it until three are missed.
        return False
    if due + grace <= as_of:                                  # its due date went by unpaid
        return True
    if due - grace <= new.first_date and due <= as_of:        # the new one took the place of that payment
        return True
    # First instalment on the day of registration, then the chosen day from the next month on.
    return (len(old.paid) == 1 and equal
            and (new.first_date - old.last_date).days > 14
            and (new.first_date.year, new.first_date.month) != (old.last_date.year, old.last_date.month))


def sip_streams(transactions: list[Transaction], as_of: date) -> list[SipStream]:
    """Each SIP of one folio with its own payments, as seen in a statement up to `as_of`."""
    clusters: list[list[Transaction]] = []
    for txn in sorted(_without_reversed(transactions), key=lambda t: t.amount):
        if clusters and _same_sip(clusters[-1][0].amount, txn.amount):
            clusters[-1].append(txn)
        else:
            clusters.append([txn])

    streams: list[SipStream] = []
    for group, cluster in enumerate(clusters):
        rows = sorted((t.date, t.amount) for t in cluster)
        gaps = sorted((b[0] - a[0]).days for a, b in zip(rows, rows[1:]))
        if _is_frequent(gaps):
            recent = sum((rows[-1][0] - day).days < 28 for day, _ in rows)
            streams.append(SipStream(rows, recent, True, group))
            continue
        open_streams: list[SipStream] = []
        for day, amount in rows:
            best: tuple[int, int, SipStream] | None = None
            for stream in open_streams:
                months = _gap_months(stream.last_date, day)
                offset = abs((day - _add_months_clamped(stream.last_date, months)).days)
                if offset <= GRACE_DAYS and (best is None or (offset, months) < best[:2]):
                    best = (offset, months, stream)
            if best is None:
                open_streams.append(SipStream([(day, amount)], amount_group=group))
            else:
                best[2].paid.append((day, amount))
                _take_in_late_payments(best[2], open_streams)
        streams.extend(open_streams)

    out: list[SipStream] = []
    for stream in sorted(streams, key=lambda s: s.first_date):
        prior = [old for old in out if _continues(old, stream, as_of)]
        if prior:
            old = min(prior, key=lambda s: (abs((stream.first_date - s.due(1)).days), abs(stream.amount - s.amount)))
            old.paid.extend(stream.paid)
            old.amount_group = stream.amount_group
        else:
            out.append(stream)
    return out


def statement_date(folio: Folio, references: dict[uuid.UUID, date], today: date) -> date:
    linked = references.get(folio.id)
    seen = folio.last_seen_as_of if folio.units_check != "differs" else None
    return max((day for day in (linked, seen) if day is not None), default=today)


def is_stopped(stream: SipStream, units: Decimal, as_of: date) -> bool:
    return units <= 0 or stream.missed(as_of) >= STOP_AFTER_MISSED


def compute_active_sips(db: Session, household_member_ids: list[uuid.UUID], *,
                        include_stopped: bool = False, today: date | None = None) -> list[SipRow]:
    if not household_member_ids:
        return []
    # `today` is the caller's IST date. Only a folio with no confirmed statement end falls back to it;
    # the default (server date) keeps callers that have no request context working (L19).
    today = today or date.today()
    members = {m.id:m for m in db.query(HouseholdMember).filter(HouseholdMember.id.in_(household_member_ids)).all()}
    folios = db.query(Folio).filter(Folio.household_member_id.in_(household_member_ids)).all()
    by_folio = _folio_transactions_by_id(db, folios)
    schemes = _schemes_by_id(db, folios)
    references = _references(db, folios)
    rows = []
    for folio in folios:
        transactions = by_folio.get(folio.id, [])
        units, _, _ = _process_folio_lots(transactions)
        as_of = statement_date(folio, references, today)
        merged: dict[tuple[int, date, str], tuple[int, SipStream]] = {}
        for stream in sip_streams(transactions, as_of):
            status = "stopped" if is_stopped(stream, units, as_of) else "active"
            key = (stream.amount_group, stream.last_date, status)
            count, representative = merged.get(key, (0, stream))
            merged[key] = (count + stream.per_month, max(stream, representative, key=lambda s: s.amount))
        for (_, last, status), (count, stream) in merged.items():
            if status == "stopped" and not include_stopped:
                continue
            scheme = schemes[folio.scheme_id]
            nxt = last
            n = 0
            while nxt < today:
                n += 1
                nxt = last + timedelta(days=7 * n) if stream.frequent else stream.due(n)
            missed = stream.missed(as_of)
            rows.append(SipRow(scheme_id=str(scheme.id), scheme_name=scheme.name,
                               household_member_id=str(folio.household_member_id),
                               household_member_name=members[folio.household_member_id].name,
                               sip_date=last, sip_amount=f"{stream.amount:.2f}", next_due_date=nxt,
                               series_count=count, status=status, missed=missed,
                               first_missed=stream.due(1) if missed else None))
    return rows


def compute_sips_for_month(db: Session, household_member_ids: list[uuid.UUID], year: int, month: int, *,
                           today: date | None = None) -> list[SipMonthlyRow]:
    if not household_member_ids:
        return []
    today = today or date.today()
    members = {m.id:m for m in db.query(HouseholdMember).filter(HouseholdMember.id.in_(household_member_ids)).all()}
    folios = db.query(Folio).filter(Folio.household_member_id.in_(household_member_ids)).all()
    by_folio = _folio_transactions_by_id(db, folios)
    schemes = _schemes_by_id(db, folios)
    references = _references(db, folios)
    rows = []
    counts = defaultdict(int)
    for folio in folios:
        transactions = by_folio.get(folio.id, [])
        units, _, _ = _process_folio_lots(transactions)
        scheme = schemes[folio.scheme_id]
        as_of = statement_date(folio, references, today)
        for stream in sip_streams(transactions, as_of):
            dates = [(day, amount) for day, amount in stream.paid if (day.year, day.month) == (year, month)]
            expected = False
            if not dates and not stream.frequent and not is_stopped(stream, units, as_of):
                ahead = (year - stream.last_date.year) * 12 + month - stream.last_date.month
                if ahead > 0 and ahead % stream.every == 0:
                    due = stream.due(ahead // stream.every)
                    if due > as_of - timedelta(days=GRACE_DAYS):
                        dates, expected = [(due, stream.amount)], True
            for day, amount in dates:
                key = (scheme.id, folio.household_member_id, day, amount)
                counts[key] += 1
                rows.append(SipMonthlyRow(scheme_id=str(scheme.id), scheme_name=scheme.name,
                                          household_member_id=str(folio.household_member_id),
                                          household_member_name=members[folio.household_member_id].name,
                                          date=day, amount=f"{amount:.2f}", instalment=counts[key], expected=expected))
    return rows
