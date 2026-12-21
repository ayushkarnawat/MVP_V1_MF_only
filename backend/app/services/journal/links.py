"""Backlinks and dated fund facts. Prices and money stay Decimal until serialization."""
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from sqlalchemy import select

from app.models.enums import ImportStatus
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import LINK_KINDS
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.analytics.fund_xray import build_fund_xray
from app.services.dashboard.holdings import _LOT_CONSUMING_TYPES, _process_folio_lots
from app.services.dashboard.xirr import _FUND_DEBIT_TYPES, _FUND_RELEVANT_TYPES, portfolio_xirr
from app.services.journal.notes import NoteLinkIn, NoteNotFound, _IST, _utc
from app.services.journal.search import search_notes


@dataclass(frozen=True)
class FundMove:
    nav_change_pct: str | None
    category_change_pct: str | None


def _scheme(db, scheme_id):
    row = db.get(Scheme, scheme_id)
    if row is None:
        raise NoteNotFound("Fund not found")
    return row


def _member_ids(db, user_id, member_id=None):
    ids = list(db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == user_id)))
    if member_id is not None:
        if member_id not in ids:
            raise NoteNotFound("Member not found")
        return [member_id]
    return ids


def backlinks(db, *, user_id, kind, target_id, today):
    if kind not in LINK_KINDS:
        raise ValueError("Invalid link kind")
    if kind == "member":
        _member_ids(db, user_id, uuid.UUID(target_id))
    elif kind == "scheme":
        _scheme(db, uuid.UUID(target_id))
    return search_notes(db, user_id=user_id, link=NoteLinkIn(kind, target_id), today=today)


def fund_notes(db, *, user_id, scheme_id, today):
    return backlinks(db, user_id=user_id, kind="scheme", target_id=str(scheme_id), today=today)


def _nav(db, scheme_id, on):
    return db.scalar(select(NavHistory).where(NavHistory.scheme_id == scheme_id, NavHistory.date <= on)
                     .order_by(NavHistory.date.desc()).limit(1))


def _position(db, user_id, scheme_id, member_id, on):
    _scheme(db, scheme_id)
    ids = _member_ids(db, user_id, member_id)
    folios = list(db.scalars(select(Folio).where(Folio.scheme_id == scheme_id, Folio.household_member_id.in_(ids))))
    if not folios:
        raise NoteNotFound("Fund not found")
    rows = list(db.scalars(select(Transaction).join(Import, Transaction.import_id == Import.id).where(
        Transaction.folio_id.in_([f.id for f in folios]), Transaction.date <= on, Import.status == ImportStatus.CONFIRMED)
        .order_by(Transaction.date, Transaction.id)))
    rows.sort(key=lambda t: (t.date, t.type in _LOT_CONSUMING_TYPES, str(t.id)))
    units = sum((_process_folio_lots([t for t in rows if t.folio_id == f.id])[0] for f in folios), Decimal("0"))
    nav = _nav(db, scheme_id, on)
    return units, nav, rows, ids


def capture_fund_block(db, *, user_id, scheme_id, on: date, member_id=None) -> dict:
    units, nav, _, _ = _position(db, user_id, scheme_id, member_id, on)
    return {"scheme_id": str(scheme_id), "captured_on": on.isoformat(), "units": str(units),
            "nav": str(nav.nav) if nav else None, "value": str(units*nav.nav) if nav else None}


def _pct(before, after):
    if before is None or after is None or before <= 0:
        return None
    return str(((after/before-1)*100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def fund_block_today(db, *, user_id, block: dict, on: date, member_id=None):
    if not isinstance(block, dict) or not isinstance(block.get("scheme_id"), str):
        raise ValueError("Invalid fund block")
    raw_nav = block.get("nav")
    if raw_nav is not None and not isinstance(raw_nav, str):
        raise ValueError("Captured NAV must be text")
    try:
        before = Decimal(raw_nav) if raw_nav is not None else None
    except InvalidOperation:
        raise ValueError("Invalid captured NAV") from None
    if before is not None and not before.is_finite():
        raise ValueError("Invalid captured NAV")
    current = capture_fund_block(db, user_id=user_id, scheme_id=uuid.UUID(block["scheme_id"]), member_id=member_id, on=on)
    current["nav_change_pct"] = _pct(before, Decimal(current["nav"]) if current["nav"] is not None else None)
    return current


def category_move_since(db, scheme_id, since, on) -> str | None:
    return None


def fund_move_since(db, scheme_id, since, on) -> FundMove:
    _scheme(db, scheme_id)
    if on < since:
        raise ValueError("End date precedes start date")
    before, after = _nav(db, scheme_id, since), _nav(db, scheme_id, on)
    return FundMove(_pct(before.nav if before else None, after.nav if after else None),
                    category_move_since(db, scheme_id, since, on))


async def context_facts(db, *, user_id, scheme_id, now, member_id=None) -> dict:
    today = _utc(now).astimezone(_IST).date()
    units, nav, rows, ids = _position(db, user_id, scheme_id, member_id, today)
    value = units*nav.nav if nav else None
    rate = portfolio_xirr([r for r in rows if r.type in _FUND_RELEVANT_TYPES], value,
        extra_debit_types=_FUND_DEBIT_TYPES, price_date=nav.date) if nav else None
    xray = await build_fund_xray(db, member_ids=ids, member_name=None, now=now)
    changes = [r.model_dump(mode="json") for f in xray.funds if f.scheme_id == scheme_id for r in f.rows][:3]
    notes = search_notes(db, user_id=user_id, link=NoteLinkIn("scheme", str(scheme_id)), member_id=member_id, today=today)[:5]
    return {"scheme_id": str(scheme_id), "units": str(units), "value": str(value) if value is not None else None,
            "xirr": str((rate*100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) if rate is not None else None,
            "xray_rows": changes, "notes": notes}
