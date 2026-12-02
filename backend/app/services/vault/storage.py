from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_DOWN

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.stored_objects import StoredObject
from app.models.transaction import Transaction
from app.models.user import User
from app.models.vault import VaultDocument
from app.services.dashboard.holdings import _process_folio_lots
from app.services.notifications.service import notify
from app.services.settings import get_setting
from app.services.stored_objects.store import ObjectNotFound, usage_bytes
from app.services.vault.schemas import Bucket, StorageSummary

MB = 1024 * 1024
KINDS = ("vault_document", "report")


class VaultFull(Exception):
    def __init__(self, used_bytes: int, limit_bytes: int):
        self.used_bytes, self.limit_bytes = used_bytes, limit_bytes
        super().__init__("Vault storage is full")


def _usage(db, user_id, now):
    limit = get_setting(db, "vault.storage_mb", 500, on=now.date()) * MB
    used = usage_bytes(db, user_id, kinds=KINDS)
    pct = (Decimal(used) * 100 / limit).quantize(Decimal("1"), rounding=ROUND_DOWN) if limit else Decimal(100)
    return used, limit, pct


def check_room(db: Session, user_id, incoming_bytes: int, now: datetime) -> None:
    if incoming_bytes < 0:
        raise ValueError("incoming_bytes must be nonnegative")
    if db.scalar(select(User.id).where(User.id == user_id).with_for_update()) is None:
        raise ObjectNotFound("Account not found")
    db.flush()
    used, limit, pct = _usage(db, user_id, now)
    if used * 10 >= limit * 9:
        notify(db, account_id=user_id, kind="vault_storage_full", facts={"pct": pct},
               dedupe_key=f"vault_storage_full:{user_id}:{now:%Y-%m}", now=now)
    if used + incoming_bytes > limit:
        raise VaultFull(used, limit)


def storage_summary(db: Session, user_id, now: datetime) -> StorageSummary:
    db.flush()
    used, limit, pct = _usage(db, user_id, now)
    pairs = db.execute(select(VaultDocument, StoredObject).join(StoredObject, VaultDocument.stored_object_id == StoredObject.id).where(
        VaultDocument.user_id == user_id, VaultDocument.deleted_at.is_(None), StoredObject.owner_user_id == user_id,
        StoredObject.deleted_at.is_(None), StoredObject.kind.in_(KINDS),
    )).all()
    bins: dict[str, list[int]] = {k: [0, 0] for k in ("statements", "uploads", "reports", "large_photos", "old_reports", "sold_funds")}
    sold = set()
    for folio_id in {doc.folio_id for doc, _ in pairs if doc.folio_id}:
        transactions = db.scalars(select(Transaction).where(Transaction.folio_id == folio_id).order_by(Transaction.date, Transaction.id)).all()
        if transactions and _process_folio_lots(transactions)[0] <= Decimal("0"):
            sold.add(folio_id)
    cutoff = now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now
    for doc, obj in pairs:
        keys = ["reports" if doc.kind == "report" else "uploads" if doc.source == "upload" else "statements"]
        if doc.source == "upload" and obj.mime in ("image/jpeg", "image/png") and obj.size_bytes > 5 * MB:
            keys.append("large_photos")
        created = doc.created_at.replace(tzinfo=timezone.utc) if doc.created_at.tzinfo is None else doc.created_at
        if doc.kind == "report" and created < cutoff - timedelta(days=365):
            keys.append("old_reports")
        if doc.kind != "report" and doc.folio_id in sold:
            keys.append("sold_funds")
        for key in keys:
            bins[key][0] += obj.size_bytes
            bins[key][1] += 1
    return StorageSummary(used, limit, pct, **{key: Bucket(*values) for key, values in bins.items()})
