import uuid
from collections.abc import Mapping
from datetime import datetime
from typing import Protocol
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from app.models.contacts import EscalationEntry

_FIELDS = ("name", "email", "phone", "url", "source_url")
_KINDS = {"amc", "rta", "bank", "insurer", "exchange", "regulator"}


class DirectoryActor(Protocol):
    @property
    def id(self) -> uuid.UUID: ...


def _actor_id(actor: str | uuid.UUID | DirectoryActor) -> str:
    value = str(actor if isinstance(actor, (str, uuid.UUID)) else actor.id).strip()
    if not value:
        raise ValueError("A reviewer is required.")
    return value


def _snapshot(row: EscalationEntry) -> dict[str, str | None]:
    return {key: getattr(row, key) for key in _FIELDS}


def _validated(values: Mapping[str, str | None]) -> dict[str, str | None]:
    if set(values) - set(_FIELDS):
        raise ValueError("Unsupported directory field.")
    if any(value is not None and not isinstance(value, str) for value in values.values()):
        raise ValueError("Directory values must be text.")
    result = {key: (values.get(key) or "").strip() or None for key in _FIELDS}
    if not result["name"] or not result["source_url"]:
        raise ValueError("Name and source are required.")
    source = urlsplit(result["source_url"])
    if source.scheme != "https" or not source.hostname or source.username or source.password:
        raise ValueError("An HTTPS source link is required.")
    if result["url"]:
        link = urlsplit(result["url"])
        if link.scheme not in ("http", "https") or not link.hostname or link.username or link.password:
            raise ValueError("Invalid directory link.")
    return result


def _entry(db: Session, entry_id: uuid.UUID) -> EscalationEntry:
    row = db.get(EscalationEntry, entry_id)
    if row is None:
        raise LookupError("Directory entry not found.")
    return row


def list_queue(db: Session, *, status: str | None = None) -> list[EscalationEntry]:
    query = db.query(EscalationEntry)
    if status is None:
        query = query.filter(EscalationEntry.status.in_(("draft", "changed")))
    elif status in ("draft", "changed", "verified"):
        query = query.filter_by(status=status)
    else:
        raise ValueError("Unknown directory status.")
    return query.order_by(EscalationEntry.fetched_at.desc(), EscalationEntry.id).all()


def _approve(
    db: Session, row: EscalationEntry, values: Mapping[str, str | None], *, actor: str | uuid.UUID | DirectoryActor, now: datetime,
) -> EscalationEntry:
    validated = _validated(values)
    reviewer = _actor_id(actor)
    for key, value in validated.items():
        setattr(row, key, value)
    row.status = "verified"
    row.verified_by = reviewer
    row.verified_on = now.date()
    db.flush()
    return row


def verify_entry(
    db: Session, entry_id: uuid.UUID, *, actor: str | uuid.UUID | DirectoryActor, now: datetime,
) -> EscalationEntry:
    row = _entry(db, entry_id)
    if row.fetched_value is None:
        raise ValueError("No fetched values to verify.")
    return _approve(db, row, row.fetched_value, actor=actor, now=now)


def fix_entry(
    db: Session, entry_id: uuid.UUID, *, values: Mapping[str, str | None], actor: str | uuid.UUID | DirectoryActor, now: datetime,
) -> EscalationEntry:
    row = _entry(db, entry_id)
    base = row.fetched_value if row.fetched_value is not None else _snapshot(row)
    return _approve(db, row, {**base, **values}, actor=actor, now=now)


def keep_old_entry(
    db: Session, entry_id: uuid.UUID, *, actor: str | uuid.UUID | DirectoryActor, now: datetime,
) -> EscalationEntry:
    row = _entry(db, entry_id)
    if row.status != "changed" or row.verified_on is None:
        raise ValueError("Only a changed, previously verified entry can keep its old values.")
    # Retain the rejected candidate as the last-seen baseline so an unchanged
    # source does not reopen the same review on every monthly run.
    return _approve(db, row, _snapshot(row), actor=actor, now=now)


def add_manual_entry(
    db: Session, *, kind: str, name: str, ref_key: str, source_url: str, values: Mapping[str, str | None],
    actor: str | uuid.UUID | DirectoryActor, now: datetime,
) -> EscalationEntry:
    if kind not in _KINDS or not ref_key.strip():
        raise ValueError("A directory kind and reference key are required.")
    _actor_id(actor)
    validated = _validated({**values, "name": name, "source_url": source_url})
    row = EscalationEntry(kind=kind, ref_key=ref_key.strip(), name=validated["name"], source_url=validated["source_url"],
                          status="draft", fetched_value=validated, fetched_at=now)
    db.add(row)
    db.flush()
    return row
