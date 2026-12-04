"""Side-pocket matching and the shared, paisa-preserving cost split."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import re
from uuid import UUID
from typing import TYPE_CHECKING

from sqlalchemy.orm import Session

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction

if TYPE_CHECKING:
    from app.services.tax.replay import LotRow


@dataclass(frozen=True)
class SplitCost:
    main_cost: Decimal
    pocket_cost: Decimal
    main_share: Decimal


def split_cost(original_cost: Decimal, main_nav: Decimal | None,
               pocket_nav: Decimal | None) -> SplitCost | None:
    if main_nav is None or pocket_nav is None or main_nav + pocket_nav <= 0:
        return None
    share = main_nav / (main_nav + pocket_nav)
    pocket = (original_cost * pocket_nav / (main_nav + pocket_nav)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    return SplitCost(original_cost - pocket, pocket, share)


_POCKET = re.compile(r'\bsegregated\s+portfolio\s+\d+(?:\s*\([^)]*\))?', re.I)


def _normalise(name: str) -> str:
    return ' '.join(re.sub(r'[-\s]+', ' ', name.casefold()).split())


def resolve_parent_scheme(db: Session, pocket_scheme_id: UUID, folio_id: UUID) -> Scheme | None:
    pocket = db.get(Scheme, pocket_scheme_id)
    folio = db.get(Folio, folio_id)
    if pocket is None or folio is None or folio.scheme_id != pocket_scheme_id or not _POCKET.search(pocket.name):
        return None
    name = _normalise(_POCKET.sub('', pocket.name))
    matches = db.query(Scheme).join(Folio, Folio.scheme_id == Scheme.id).filter(
        Folio.household_member_id == folio.household_member_id,
        Folio.folio_key == folio.folio_key, Scheme.id != pocket_scheme_id).all()
    matches = [scheme for scheme in matches if _normalise(scheme.name) == name]
    return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True)
class SegregationEvent:
    parent_folio_id: UUID
    parent_scheme_id: UUID
    main_nav: Decimal | None
    pocket_nav: Decimal | None


def segregation_events(db: Session, rows: Iterable[Transaction | LotRow]) -> dict[UUID, SegregationEvent]:
    events = {}
    for row in rows:
        if row.type != TransactionType.SEGREGATION:
            continue
        folio = db.get(Folio, row.folio_id)
        parent = resolve_parent_scheme(db, folio.scheme_id, folio.id)
        if parent is None:
            continue
        parent_folio = db.query(Folio).filter_by(household_member_id=folio.household_member_id,
            folio_key=folio.folio_key, scheme_id=parent.id).one()
        navs = dict(db.query(NavHistory.scheme_id, NavHistory.nav).filter(
            NavHistory.scheme_id.in_([parent.id, folio.scheme_id]), NavHistory.date == row.date).all())
        txn_id = row.txn_id if hasattr(row, 'txn_id') else row.id
        events[txn_id] = SegregationEvent(parent_folio.id, parent.id,
                                        navs.get(parent.id), navs.get(folio.scheme_id))
    return events


@dataclass(frozen=True)
class SegregationInfo:
    date: date
    original_cost: Decimal
    main_nav: Decimal | None
    pocket_nav: Decimal | None
    main_cost: Decimal
    pocket_cost: Decimal
    main_share_pct: Decimal | None
    parent_scheme_id: UUID | None
    approximate: bool = False


def segregation_info(db: Session, pocket_folio_id: UUID) -> SegregationInfo | None:
    from app.services.dashboard.holdings import FifoState, _load_folio_transactions

    folio = db.get(Folio, pocket_folio_id)
    if folio is None:
        return None
    folios, rows = _load_folio_transactions(db, [folio.household_member_id])
    events = [row for row in rows.get(folio.id, []) if row.type == TransactionType.SEGREGATION]
    if not events:
        return None
    event = min(events, key=lambda row: (row.date, row.id))
    states = FifoState.replay(db, folios, rows, as_of=event.date)
    return states[folio.id].segregations.get(event.id)
