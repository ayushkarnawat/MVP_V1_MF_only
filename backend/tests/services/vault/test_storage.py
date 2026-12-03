from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.models.app_settings import AppSetting
from app.models.notifications import Notification, NotificationKind
from app.models.stored_objects import StoredObject
from app.models.user import User
from app.models.vault import VaultDocument
from app.services.notifications.kinds import KIND_SEED
from app.services.vault.storage import VaultFull, check_room, storage_summary

NOW = datetime(2026, 11, 25, tzinfo=timezone.utc)
MB = 1024 * 1024


@pytest.fixture
def owner(db_session):
    user = User(phone_number="+919100000099", created_at=NOW)
    db_session.add(user)
    db_session.add(NotificationKind(**asdict(next(k for k in KIND_SEED if k.key == "vault_storage_full"))))
    db_session.flush()
    return user.id


def object_row(db, owner, size, **kw):
    obj = StoredObject(owner_user_id=owner, name="invented.pdf", mime=kw.pop("mime", "application/pdf"),
                       kind=kw.pop("object_kind", "vault_document"), size_bytes=size, key_version=1)
    db.add(obj)
    db.flush()
    doc = VaultDocument(user_id=owner, stored_object_id=obj.id, kind=kw.pop("kind", "soa"), source=kw.pop("source", "forward"),
                        size=size, title="Invented", **kw)
    db.add(doc)
    db.flush()
    return doc


def test_check_room_refuses_at_limit(db_session, owner):
    db_session.add(AppSetting(key="vault.storage_mb", value=1, effective_from=NOW.date(), reason="Invented test", approved_by="invented"))
    object_row(db_session, owner, 9 * MB // 10)
    with pytest.raises(VaultFull) as exc:
        check_room(db_session, owner, MB // 5, NOW)
    assert (exc.value.used_bytes, exc.value.limit_bytes) == (9 * MB // 10, MB)
    with pytest.raises(ValueError):
        check_room(db_session, owner, -1, NOW)


def test_storage_full_notifies_once_a_month(db_session, owner):
    object_row(db_session, owner, 460 * MB)
    check_room(db_session, owner, 0, NOW)
    check_room(db_session, owner, 0, NOW + timedelta(days=1))
    rows = db_session.query(Notification).filter_by(account_id=owner).all()
    assert len(rows) == 1
    assert rows[0].facts == {"pct": "92"}
    assert rows[0].dedupe_key == f"vault_storage_full:{owner}:2026-11"


def test_summary_matches_vx07(db_session, owner):
    for count, size_mb, kind, source in ((612, 301, "soa", "forward"), (44, 121, "other", "upload"), (23, 40, "report", "created")):
        total = size_mb * MB
        for i in range(count):
            object_row(db_session, owner, total // count + (i < total % count), kind=kind, source=source)
    # Journal attachments and other families do not consume Vault space.
    db_session.add(StoredObject(owner_user_id=owner, name="journal.png", mime="image/png", kind="journal_attachment", size_bytes=90 * MB, key_version=1))
    db_session.flush()
    summary = storage_summary(db_session, owner, NOW)
    assert (summary.used_bytes, summary.limit_bytes, summary.pct) == (462 * MB, 500 * MB, Decimal("92"))
    assert (summary.statements.files, summary.uploads.files, summary.reports.files) == (612, 44, 23)
    assert (summary.statements.bytes, summary.uploads.bytes, summary.reports.bytes) == (301 * MB, 121 * MB, 40 * MB)


def test_cleanup_buckets_and_deleted_objects(db_session, owner):
    object_row(db_session, owner, 6 * MB, source="upload", mime="image/png")
    object_row(db_session, owner, MB, kind="report", source="created", created_at=NOW - timedelta(days=366))
    dead = object_row(db_session, owner, MB)
    db_session.get(StoredObject, dead.stored_object_id).deleted_at = NOW
    db_session.flush()
    summary = storage_summary(db_session, owner, NOW)
    assert summary.large_photos.files == summary.old_reports.files == 1
    assert summary.used_bytes == 7 * MB
