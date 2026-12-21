import uuid
from datetime import date, datetime, timedelta, timezone

from pydantic import BaseModel
from sqlalchemy import select

from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.vault import StatementRequest, VaultDocument
from app.services.import_.facts import read_facts
from app.services.notifications.service import notify
from app.services.settings import get_setting
from app.services.vault.documents import _member
from app.services.vault.registrars import REGISTRAR_LIMITATIONS, REGISTRAR_PAGES, normalize, registrar_for


class RequestFolio(BaseModel):
    folio_id: uuid.UUID
    folio_number: str
    folio_masked: str
    scheme_name: str
    preselected: bool


class RequestGroup(BaseModel):
    registrar: str | None
    label: str
    url: str | None
    limitation: str | None = None
    folios: list[RequestFolio]


class RequestPlan(BaseModel):
    member_id: uuid.UUID
    groups: list[RequestGroup]


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def request_plan(db, *, user_id, member_id, folio_id=None) -> RequestPlan:
    _member(db, user_id, member_id)
    query = select(Folio, Scheme).join(Scheme, Folio.scheme_id == Scheme.id).where(Folio.household_member_id == member_id)
    if folio_id:
        query = query.where(Folio.id == folio_id)
    rows = db.execute(query.order_by(Scheme.name, Folio.id)).all()
    if folio_id and not rows:
        raise ValueError("folio does not belong to member")
    facts = read_facts(db, [f.id for f, _ in rows])
    amc_map = get_setting(db, "vault.registrar_by_amc", {})
    docs = list(db.scalars(select(VaultDocument).where(VaultDocument.user_id == user_id,
        VaultDocument.member_id == member_id, VaultDocument.kind == "soa", VaultDocument.status == "filed",
        VaultDocument.deleted_at.is_(None))))
    cutoff = datetime.now(timezone.utc).date() - timedelta(days=365)
    groups: dict[str | None, list[RequestFolio]] = {}
    for folio, scheme in rows:
        registrar = registrar_for(folio, facts.get(folio.id, {}), amc_map, amc_name=scheme.amc_name)
        recent = any(d.folio_id == folio.id and (d.period_to or utc(d.created_at).date()) >= cutoff for d in docs)
        groups.setdefault(registrar, []).append(RequestFolio(folio_id=folio.id, folio_number=folio.folio_number,
            folio_masked="••••" + folio.folio_number[-4:], scheme_name=scheme.name, preselected=not recent))
    return RequestPlan(member_id=member_id, groups=[RequestGroup(registrar=key,
        label={"cams": "CAMS", "kfintech": "KFintech"}.get(key, "Registrar not known"),
        url=REGISTRAR_PAGES.get(key), limitation=REGISTRAR_LIMITATIONS.get(key), folios=groups[key])
        for key in ("cams", "kfintech", None) if key in groups])


def create_request(db, *, user_id, member_id, registrar, folio_ids, period_from, period_to, now):
    _member(db, user_id, member_id)
    ids = list(dict.fromkeys(uuid.UUID(str(i)) for i in folio_ids))
    if registrar not in REGISTRAR_PAGES or not ids or (period_from and period_to and period_from > period_to):
        raise ValueError("invalid request")
    owned = set(db.scalars(select(Folio.id).where(Folio.id.in_(ids), Folio.household_member_id == member_id)))
    if owned != set(ids):
        raise ValueError("folio does not belong to member")
    row = StatementRequest(user_id=user_id, member_id=member_id, registrar=registrar,
        folio_ids=[str(i) for i in ids], period_from=period_from, period_to=period_to, requested_at=now, status="waiting")
    db.add(row)
    db.flush()
    return row


def cancel_request(db, *, user_id, request_id):
    row = db.scalar(select(StatementRequest).where(StatementRequest.id == request_id,
        StatementRequest.user_id == user_id).with_for_update())
    if row is None:
        from app.services.stored_objects.store import ObjectNotFound
        raise ObjectNotFound("Request not found")
    if row.status in ("waiting", "overdue"):
        row.status, row.closed_at = "cancelled", datetime.now(timezone.utc)
    db.flush()


def _notify(db, row, state, now):
    notify(db, account_id=row.user_id, kind="registrar_request_update",
        facts={"member_id": row.member_id, "registrar": row.registrar},
        dedupe_key=f"registrar_request_update:{row.id}:{state}", now=now)


def close_on_match(db, document, now):
    if document.kind != "soa" or document.status != "filed" or document.deleted_at is not None or not document.folio_id:
        return None
    db.flush()
    requests = db.scalars(select(StatementRequest).where(StatementRequest.user_id == document.user_id,
        StatementRequest.member_id == document.member_id, StatementRequest.status.in_(["waiting", "overdue"])
        ).order_by(StatementRequest.requested_at).with_for_update()).all()
    closed = None
    for row in requests:
        if str(document.folio_id) not in row.folio_ids or normalize(document.issuer) != row.registrar:
            continue
        docs = list(db.scalars(select(VaultDocument).where(VaultDocument.user_id == row.user_id,
            VaultDocument.member_id == row.member_id, VaultDocument.kind == "soa", VaultDocument.status == "filed",
            VaultDocument.deleted_at.is_(None), VaultDocument.created_at >= row.requested_at)))
        covered = {str(d.folio_id) for d in docs if normalize(d.issuer) == row.registrar
            and (row.period_from is None or d.period_from is not None and d.period_from <= row.period_from)
            and (row.period_to is None or d.period_to is not None and d.period_to >= row.period_to)}
        if set(row.folio_ids) <= covered:
            row.status, row.closed_at, row.closed_by_document_id = "arrived", now, document.id
            _notify(db, row, "arrived", now)
            closed = row
    db.flush()
    return closed


def tick_requests(db, now):
    overdue = expired = 0
    for row in db.scalars(select(StatementRequest).where(StatementRequest.status.in_(["waiting", "overdue"]))
                          .with_for_update()).all():
        age = utc(now) - utc(row.requested_at)
        if age >= timedelta(hours=get_setting(db, "vault.request_expire_hours", 72)):
            row.status, row.closed_at = "expired", now
            expired += 1
            _notify(db, row, "expired", now)
        elif row.status == "waiting" and age >= timedelta(hours=get_setting(db, "vault.request_overdue_hours", 24)):
            row.status, row.overdue_notified_at = "overdue", now
            overdue += 1
            _notify(db, row, "overdue", now)
    db.flush()
    return overdue, expired
