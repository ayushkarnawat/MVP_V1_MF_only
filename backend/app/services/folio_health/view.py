import uuid
from collections.abc import Sequence
from datetime import date, datetime

from fastapi import HTTPException
from pydantic import BaseModel, PrivateAttr
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.folio_health.checks import checks_for, contact_outliers
from app.services.folio_health.mask import mask_email, mask_folio, mask_mobile
from app.services.folio_health.missing import missing_folios
from app.services.import_.facts import read_facts, read_fact_hashes, read_facts_before_imports
from app.services.notifications.service import notify


class FolioHealthOut(BaseModel):
    _import_id: uuid.UUID | None = PrivateAttr(default=None)
    as_of: date | None
    folio_count: int
    counts: dict[str, int]
    banners: list[dict]
    rows: list[dict]
    all_folios: list[dict]


FolioHealthSnapshot = FolioHealthOut


def source_out(fact, folio):
    source = fact.source if fact else folio.last_seen_source or 'cas'
    return dict(kind='mfcentral' if source.startswith('mfcentral') else 'cas',
                detail='summary' if source.endswith('summary') else 'detailed',
                as_of=fact.as_of if fact else folio.last_seen_as_of)


def health_view(db, *, user_id: uuid.UUID, member_id: uuid.UUID | None, now: datetime,
                _before_import_ids=()) -> FolioHealthOut:
    members = {m.id: m for m in db.query(HouseholdMember).filter_by(user_id=user_id).all()}
    if member_id is not None:
        if member_id not in members:
            raise HTTPException(404, 'Member not found')
        members = {member_id: members[member_id]}
    records = db.query(Folio, Scheme).join(Scheme, Scheme.id == Folio.scheme_id).filter(
        Folio.household_member_id.in_(members)).order_by(Folio.id).all()
    folios = [f for f, _ in records]
    facts = (read_facts_before_imports(db, [f.id for f in folios], _before_import_ids)
             if _before_import_ids else read_facts(db, [f.id for f in folios]))
    outliers = contact_outliers(folios, members, read_fact_hashes(
        db, [f.id for f in folios], before_import_ids=_before_import_ids))
    missing = {m.folio_id: m for member in members for m in missing_folios(db, member)
               if m.newer_import_id not in _before_import_ids}
    rows, all_folios, banners = [], [], []
    for folio, scheme in records:
        member = members[folio.household_member_id]
        stored = facts[folio.id]
        common = dict(folio_id=folio.id, member_id=member.id, member_name=member.name,
                      initial=member.name[:1], fund_name=scheme.name, folio_masked=mask_folio(folio.folio_number))
        checks = checks_for(folio, stored)
        email = stored.get('email')
        if folio.id in outliers:
            other = next((facts[f.id].get('email') for f in folios if f.household_member_id == member.id
                          and f.id not in outliers and facts[f.id].get('email')), None)
            detail = f'Folio email {mask_email(email.value)}, not {mask_email(other.value)} like the rest' if other else 'Folio email differs'
            checks.append(('contact_differs', 'medium', 'Contact differs', detail, email))
        if folio.id in missing:
            checks.append(('missing_from_statement', 'medium', 'Missing from last statement',
                           'This folio was not in your latest statement.', None))
        for check, severity, label, detail, fact in checks:
            rows.append(dict(common, id=f'{folio.id}:{check}', check=check, severity=severity, label=label,
                             fund_house=scheme.amc_name, source=source_out(fact, folio), detail=detail,
                             detail_secondary=None, fix=dict(state='submitted', marked_at=folio.fix_marked_at)
                             if folio.fix_marked_at and severity != 'info' else None))
        nominee = stored.get('nominee')
        value = nominee.value if nominee and nominee.state == 'known' else None
        names = value.get('names') if value else None
        all_folios.append(dict(common, nominee=dict(
            state='unknown' if value is None else 'set' if value['registered'] else 'none',
            names=[dict(name=name, share=None) for name in names or []],
            yes_no_only=value is not None and names is None),
            kyc=stored['kyc'].value if stored.get('kyc') and stored['kyc'].state == 'known' else 'unknown',
            source=source_out(nominee, folio), last_seen_note=None))
    for member in members.values():
        scoped = [facts[f.id] for f in folios if f.household_member_id == member.id]
        cas_emails = [s['email'] for s in scoped if s.get('email') and s['email'].reason == 'from_request']
        summary = [s for s in scoped if s.get('nominee') and s['nominee'].reason == 'summary_statement']
        if cas_emails:
            banners.append(dict(kind='cas_contact', member_name=member.name, count=len(cas_emails),
                                email_masked=mask_email(cas_emails[0].value)))
        if summary:
            banners.append(dict(kind='unknown_summary', member_name=member.name, count=len(summary), email_masked=None))
    counts = {check: sum(r['check'] == check for r in rows) for check in ('nominee_missing', 'kyc_action', 'contact_differs')}
    counts.update(missing=sum(r['check'] == 'missing_from_statement' for r in rows),
                  all_good=len(folios) - len({r['folio_id'] for r in rows}))
    dates = [f.last_seen_as_of for f in folios if f.last_seen_as_of]
    return FolioHealthOut(as_of=max(dates) if dates else None, folio_count=len(folios),
                          counts=counts, banners=banners, rows=rows, all_folios=all_folios)


def notify_folio_health_changes(db, *, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID],
                               before: FolioHealthSnapshot, now: datetime) -> None:
    after = health_view(db, user_id=user_id, member_id=None, now=now)
    def issues(view):
        return {r['id'] for r in view.rows if r['member_id'] in member_ids and r['severity'] != 'info'}
    old, new = issues(before), issues(after)
    if old == new:
        return
    from app.models.imports import Import
    record = db.query(Import).filter(Import.household_member_id.in_(member_ids)).order_by(
        Import.confirmed_at.desc(), Import.uploaded_at.desc(), Import.id.desc()).first()
    import_id = before._import_id or (record.id if record else None)
    if import_id is None:
        return
    names = [m.name for m in db.query(HouseholdMember).filter(
        HouseholdMember.id.in_(member_ids), HouseholdMember.user_id == user_id).all()]
    notify(db, account_id=user_id, kind='folio_health_change',
           facts=dict(member_names=names, new_count=len(new - old), fixed_count=len(old - new)),
           dedupe_key=f'folio_health:{user_id}:{import_id}', now=now)
