from datetime import timezone

from fastapi import HTTPException
from app.models.folio import Folio
from app.models.imports import Import
from app.models.user import HouseholdMember


def owned_folio(db, user_id, folio_id):
    row = db.query(Folio).join(HouseholdMember, HouseholdMember.id == Folio.household_member_id).filter(
        Folio.id == folio_id, HouseholdMember.user_id == user_id).with_for_update().one_or_none()
    if row is None:
        raise HTTPException(404, 'Folio not found')
    return row


def mark_submitted(db, *, user_id, folio_id, check, now):
    from app.services.folio_health.view import health_view
    folio = owned_folio(db, user_id, folio_id)
    view = health_view(db, user_id=user_id, member_id=folio.household_member_id, now=now)
    if not any(r['folio_id'] == folio_id and r['check'] == check and r['severity'] != 'info' for r in view.rows):
        raise HTTPException(404, 'Check not found')
    folio.fix_marked_at = now
    db.flush()


def dismiss_missing(db, *, user_id, folio_id, now):
    owned_folio(db, user_id, folio_id).missing_dismissed_at = now
    db.flush()


def clear_fix_marks_for_import(db, *, import_id):
    record = db.get(Import, import_id)
    if record is None or record.statement_to_date is None:
        return 0
    count = 0
    for folio in db.query(Folio).filter(Folio.last_seen_import_id == import_id, Folio.fix_marked_at.isnot(None)).all():
        marked = folio.fix_marked_at.replace(tzinfo=timezone.utc)
        if record.statement_to_date > marked.date():
            folio.fix_marked_at = None
            count += 1
    db.flush()
    return count
