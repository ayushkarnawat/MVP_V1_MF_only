"""Explain unknown folio data using its source, date and available history."""

import calendar
import uuid
from datetime import date, datetime
from enum import Enum
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.enums import ImportStatus, TransactionOrigin, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.member_coverage import FolioSighting
from app.models.transaction import Transaction
from app.services.import_.coverage import coverage_for_member, source_of
from app.services.import_.facts import FACTS, read_facts
from app.services.settings import get_setting


class UnknownReason(str, Enum):
    NOT_IN_SOURCE = "not_in_source"
    ONLY_YES_NO = "only_yes_no"
    BLANK_IN_STATEMENT = "blank_in_statement"
    SUMMARY_STATEMENT = "summary_statement"
    FOLIO_NOT_SEEN = "folio_not_seen"
    STALE = "stale"
    HISTORY_INCOMPLETE = "history_incomplete"


_SENTENCES = {
    UnknownReason.NOT_IN_SOURCE: "Your CAS doesn't show {fact_label}. MF Central does.",
    UnknownReason.ONLY_YES_NO: "MF Central shows a nominee is registered but not their name.",
    UnknownReason.BLANK_IN_STATEMENT: "Your CAS of {date} left this blank for this folio.",
    UnknownReason.SUMMARY_STATEMENT: "A summary CAS lists holdings only, no transactions or nominees.",
    UnknownReason.FOLIO_NOT_SEEN: "This folio wasn't in your MF Central fetch, so we only have what your CAS showed.",
    UnknownReason.STALE: "Last seen {date} in your {source}. It may have changed.",
    UnknownReason.HISTORY_INCOMPLETE: "Your statement starts in {month_year}, so we don't know when units held before then were bought.",
}
SOURCE_CAPABILITY: dict[str, frozenset[str]] = {
    "cas": frozenset(FACTS) - {"lien", "units_available", "redeem_allowed", "switch_allowed", "tax_status"},
    "mfcentral": frozenset(FACTS) - {"nominee_names"},
}


def reason_sentence(reason: UnknownReason, **ctx: str) -> str:
    if reason == UnknownReason.NOT_IN_SOURCE and ctx.get("flag") == "off":
        return "Only MF Central shows this. Coming soon."
    sentence = _SENTENCES[reason]
    for name, value in ctx.items():
        sentence = sentence.replace("{" + name + "}", value)
    return sentence


def _months_before(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def unknown_reason_for(db: Session, *, member_id: uuid.UUID, folio_id: uuid.UUID | None,
                       fact: str, now: datetime) -> UnknownReason | None:
    folio = db.get(Folio, folio_id) if folio_id is not None else None
    if folio_id is not None and (folio is None or folio.household_member_id != member_id):
        raise ValueError("Folio does not belong to this member")
    imports = db.query(Import).filter_by(household_member_id=member_id, status=ImportStatus.CONFIRMED).all()
    if imports and all(str((record.raw_parser_output or {}).get("cas_type", "")).split(".")[-1].upper() == "SUMMARY"
                       for record in imports):
        return UnknownReason.SUMMARY_STATEMENT
    stored = read_facts(db, [folio_id])[folio_id].get(fact) if folio_id is not None else None
    if stored is not None and stored.reason in ("blank_in_statement", "only_yes_no"):
        return UnknownReason(stored.reason)
    coverage = coverage_for_member(db, member_id)
    routes = {row.source for row in coverage} or {source_of(record) for record in imports} - {None}
    if stored is not None and stored.state == "known":
        months = get_setting(db, "facts.stale_months", 6, on=now.astimezone(ZoneInfo("Asia/Kolkata")).date())
        cutoff = _months_before(now.astimezone(ZoneInfo("Asia/Kolkata")).date(), months)
        return UnknownReason.STALE if stored.as_of < cutoff else None
    if fact in FACTS and not any(fact in SOURCE_CAPABILITY.get(route, frozenset()) for route in routes):
        return UnknownReason.NOT_IN_SOURCE
    if folio is not None and "mfcentral" in routes:
        sightings = db.query(FolioSighting).filter_by(folio_id=folio.id).all()
        cas = next((row for row in sightings if row.source == "cas"), None)
        mfc = next((row for row in sightings if row.source == "mfcentral"), None)
        covered_to = next((row.covered_to for row in coverage if row.source == "mfcentral"), None)
        if cas is not None and (mfc is None or (covered_to is not None and mfc.as_of < covered_to)):
            return UnknownReason.FOLIO_NOT_SEEN
    if folio is not None:
        opening = db.query(Transaction).filter_by(folio_id=folio.id, origin=TransactionOrigin.CAS_OPENING).first()
        if opening is not None and db.query(Transaction.id).filter(
            Transaction.folio_id == folio.id, Transaction.date < opening.date,
            Transaction.origin != TransactionOrigin.CAS_OPENING,
            Transaction.type.in_((TransactionType.PURCHASE, TransactionType.PURCHASE_SIP)),
        ).first() is None:
            return UnknownReason.HISTORY_INCOMPLETE
    return UnknownReason.NOT_IN_SOURCE
