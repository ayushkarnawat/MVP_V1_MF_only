import base64
import hashlib
import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

from app.config import settings
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember, User
from app.services.import_.file_storage import LocalFileStorage
from app.services.stored_objects import envelope as e
from app.services.stored_objects import store as s


@pytest.fixture
def storage(tmp_path):
    return LocalFileStorage(str(tmp_path))


@pytest.fixture
def accounts(db_session):
    users = [User(phone_number=f"+91910000000{i}", created_at=datetime.now(timezone.utc)) for i in (1, 2)]
    db_session.add_all(users)
    db_session.flush()
    return users


def put(db, storage, owner, data=b"invented file", **kwargs):
    return s.put(db, owner_user_id=owner.id, data=data, name=kwargs.pop("name", "statement.pdf"),
                 mime="application/pdf", kind=kwargs.pop("kind", "vault_document"), storage=storage, **kwargs)


def test_round_trip_returns_the_same_bytes(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0])
    db_session.commit()
    assert s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage) == b"invented file"
    assert obj.storage_ref == f"stored/{accounts[0].id}/{obj.id}"


def test_stored_bytes_are_ciphertext_not_plaintext(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0], b"Rahul Sharma folio 123 units 10.5")
    assert b"Rahul" not in storage.read(obj.storage_ref)


def test_every_object_gets_its_own_key(db_session, storage, accounts):
    a, b = [put(db_session, storage, accounts[0]) for _ in range(2)]
    assert a.wrapped_key != b.wrapped_key and a.nonce != b.nonce
    assert storage.read(a.storage_ref) != storage.read(b.storage_ref)
    aad = e.aad_for(a.id, a.owner_user_id)
    assert e.unwrap_key(a.wrapped_key, version=1, aad=aad) != e.unwrap_key(
        b.wrapped_key, version=1, aad=e.aad_for(b.id, b.owner_user_id))


def test_read_with_another_owner_is_refused(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0])
    for object_id in (obj.id, uuid.uuid4()):
        with pytest.raises(s.ObjectNotFound):
            s.read(db_session, object_id, user_id=accounts[1].id, storage=storage)
        with pytest.raises(s.ObjectNotFound):
            s.delete(db_session, object_id, user_id=accounts[1].id, storage=storage)
    assert s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage) == b"invented file"


@pytest.mark.parametrize("different_owner", [False, True])
def test_aad_binds_object_and_owner(db_session, storage, accounts, different_owner):
    a = put(db_session, storage, accounts[0])
    b = put(db_session, storage, accounts[int(different_owner)])
    b.storage_ref, b.wrapped_key, b.nonce = a.storage_ref, a.wrapped_key, a.nonce
    db_session.flush()
    with pytest.raises(s.StoreIntegrityError):
        s.read(db_session, b.id, user_id=b.owner_user_id, storage=storage)


def test_delete_destroys_key_and_bytes(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0])
    ref = obj.storage_ref
    s.delete(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    db_session.commit()
    db_session.refresh(obj)
    assert obj.wrapped_key is None and obj.nonce is None and obj.storage_ref is None
    assert obj.content_hmac is None
    assert obj.deleted_at is not None and (obj.name, obj.mime, obj.size_bytes) == ("", "", 0)
    with pytest.raises(FileNotFoundError):
        storage.read(ref)
    with pytest.raises(s.ObjectNotFound):
        s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage)


def test_delete_rollback_preserves_readable_file(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0])
    db_session.commit()
    object_id, owner_id, ref = obj.id, accounts[0].id, obj.storage_ref
    s.delete(db_session, object_id, user_id=owner_id, storage=storage)
    assert storage.read(ref)
    db_session.rollback()
    assert s.read(db_session, object_id, user_id=owner_id, storage=storage) == b'invented file'
    db_session.commit()
    assert storage.read(ref)


def test_savepoint_rollback_cancels_only_its_blob_deletes(db_session, storage, accounts):
    first, second = [put(db_session, storage, accounts[0]) for _ in range(2)]
    db_session.commit()
    owner_id, first_ref, second_ref = accounts[0].id, first.storage_ref, second.storage_ref
    s.delete(db_session, first.id, user_id=owner_id, storage=storage)
    nested = db_session.begin_nested()
    s.delete(db_session, second.id, user_id=owner_id, storage=storage)
    nested.rollback()
    db_session.commit()
    with pytest.raises(FileNotFoundError):
        storage.read(first_ref)
    assert storage.read(second_ref)


def test_a_leaked_ciphertext_copy_is_unreadable_after_delete(db_session, storage, accounts, monkeypatch):
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 2)
    obj = put(db_session, storage, accounts[0])
    ciphertext, nonce, aad = storage.read(obj.storage_ref), obj.nonce, e.aad_for(obj.id, obj.owner_user_id)
    s.delete(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    db_session.commit()
    db_session.refresh(obj)
    assert obj.wrapped_key is None
    for version in (1, 2):
        with pytest.raises(InvalidTag):
            e.decrypt_blob(nonce, ciphertext, e.master_key(version), aad)


def test_double_delete_is_a_noop(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0])
    s.delete(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    db_session.refresh(obj)  # Compare both timestamps in SQLite's stored form.
    deleted_at = obj.deleted_at
    s.delete(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    assert obj.deleted_at == deleted_at


def test_usage_bytes_counts_live_objects_only_and_filters_by_kind(db_session, storage, accounts):
    deleted = put(db_session, storage, accounts[0], b"deleted")
    put(db_session, storage, accounts[0], b"123")
    put(db_session, storage, accounts[0], b"12345", kind="journal_attachment")
    put(db_session, storage, accounts[1], b"another user")
    s.delete(db_session, deleted.id, user_id=accounts[0].id, storage=storage)
    assert s.usage_bytes(db_session, accounts[0].id) == 8
    assert s.usage_bytes(db_session, accounts[0].id, kinds=["journal_attachment"]) == 5
    assert s.usage_bytes(db_session, accounts[0].id, kinds=[]) == 0
    assert s.usage_bytes(db_session, accounts[1].id) == 12


def rotate(monkeypatch):
    monkeypatch.setattr(settings, "vault_master_key_previous", settings.vault_master_key)
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 1)
    monkeypatch.setattr(settings, "vault_master_key_version", 2)
    monkeypatch.setattr(settings, "vault_master_key", base64.b64encode(b"n" * 32).decode())


def test_rotation_rewraps_keys_only_and_is_resumable(db_session, storage, accounts, monkeypatch):
    objects = [put(db_session, storage, accounts[0]) for _ in range(3)]
    before = [(obj.nonce, storage.read(obj.storage_ref)) for obj in objects]
    deleted = put(db_session, storage, accounts[0])
    s.delete(db_session, deleted.id, user_id=accounts[0].id, storage=storage)
    rotate(monkeypatch)
    current = put(db_session, storage, accounts[0])
    current_key = current.wrapped_key
    # A partly finished rotation: the first key is already current.
    obj = objects[0]
    aad = e.aad_for(obj.id, obj.owner_user_id)
    obj.wrapped_key = e.wrap_key(e.unwrap_key(obj.wrapped_key, version=1, aad=aad), version=2, aad=aad)
    obj.key_version = 2
    db_session.flush()
    assert s.rewrap_all(db_session, batch=1) == 2
    db_session.commit()
    assert s.rewrap_all(db_session, batch=1) == 0
    for obj, (nonce, ciphertext) in zip(objects, before):
        assert obj.key_version == 2 and obj.nonce == nonce and storage.read(obj.storage_ref) == ciphertext
        assert s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage) == b"invented file"
    assert current.wrapped_key == current_key and deleted.wrapped_key is None


def test_read_missing_master_key_version_fails_explicitly(db_session, storage, accounts, monkeypatch):
    obj = put(db_session, storage, accounts[0])
    monkeypatch.setattr(settings, "vault_master_key_version", 2)
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 0)
    with pytest.raises(e.KeyVersionUnavailable):
        s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage)


def test_duplicate_detection_uses_the_keyed_hash_same_owner_only(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0], b"x")
    assert obj.content_hmac != hashlib.sha256(b"x").hexdigest()
    assert s.find_duplicate(db_session, owner_user_id=accounts[0].id, data=b"x").id == obj.id
    assert s.find_duplicate(db_session, owner_user_id=accounts[1].id, data=b"x") is None
    s.delete(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    assert s.find_duplicate(db_session, owner_user_id=accounts[0].id, data=b"x") is None


@pytest.mark.parametrize("name", ["ABCDE1234F-statement.pdf", "abcde1234f.pdf"])
def test_name_with_a_pan_pattern_is_refused(db_session, storage, accounts, name):
    with pytest.raises(ValueError, match="name looks like it contains a PAN"):
        put(db_session, storage, accounts[0], name=name)
    assert db_session.query(StoredObject).count() == 0


def test_nothing_secret_is_logged(db_session, storage, accounts, caplog):
    caplog.set_level(logging.DEBUG)
    obj = put(db_session, storage, accounts[0], b"invented confidential body", name="private-name.pdf")
    wrapped = obj.wrapped_key
    s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    s.delete(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    for secret in ("invented confidential body", "private-name.pdf", repr(wrapped), settings.vault_master_key,
                   repr(e.master_key(1)), settings.vault_hmac_pepper):
        assert secret not in caplog.text


def test_delete_all_for_user_removes_every_object_and_only_theirs(db_session, storage, accounts):
    objects = [put(db_session, storage, accounts[0], kind=kind) for kind in ("vault_document", "journal_attachment", "report")]
    other = put(db_session, storage, accounts[1])
    assert s.delete_all_for_user(db_session, accounts[0].id, storage=storage) == 3
    assert s.delete_all_for_user(db_session, accounts[0].id, storage=storage) == 0
    assert all(obj.wrapped_key is None for obj in objects)
    assert s.read(db_session, other.id, user_id=accounts[1].id, storage=storage) == b"invented file"


def test_account_deletion_cascade_shreds_objects(db_session, storage, accounts):
    from app.services.auth.account_deletion import hard_delete_expired_accounts

    user = accounts[0]
    member = HouseholdMember(user_id=user.id, name="Invented Member", created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    obj = put(db_session, storage, user, member_id=member.id)
    object_id, ref = obj.id, obj.storage_ref
    other = put(db_session, storage, accounts[1])
    user.pending_deletion = True
    user.deletion_scheduled_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()
    assert hard_delete_expired_accounts(db_session, storage=storage) == 1
    db_session.expire_all()
    assert db_session.query(StoredObject).filter_by(id=object_id).first() is None
    with pytest.raises(FileNotFoundError):
        storage.read(ref)
    assert s.read(db_session, other.id, user_id=accounts[1].id, storage=storage) == b"invented file"


def test_tamper_one_byte_of_ciphertext_fails_closed(db_session, storage, accounts):
    obj = put(db_session, storage, accounts[0])
    ct = storage.read(obj.storage_ref)
    storage.save(obj.storage_ref, ct[:-1] + bytes([ct[-1] ^ 1]))
    with pytest.raises(s.StoreIntegrityError):
        s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage)


@pytest.mark.parametrize("size", [0, 10 * 1024 * 1024])
def test_empty_and_large_files(db_session, storage, accounts, size):
    data = b"x" * size
    obj = put(db_session, storage, accounts[0], data)
    assert obj.size_bytes == size
    assert s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage) == data


def test_each_member_scoped_object_keeps_member_id(db_session, storage, accounts):
    member = HouseholdMember(user_id=accounts[0].id, name="Invented Member", created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    obj = put(db_session, storage, accounts[0], member_id=member.id)
    db_session.commit()
    assert obj.member_id == member.id
    with pytest.raises(ValueError, match="member does not belong to owner"):
        put(db_session, storage, accounts[1], member_id=member.id)


def test_backups_note_is_documented():
    assert "database backups hold wrapped keys" in s.__doc__
    assert "unreadable once backups older than 7 days expire" in s.__doc__


def test_migration_is_additive_and_unnumbered():
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect

    path = Path(__file__).resolve().parents[3] / "alembic/versions/p1_0a_stored_objects.py"
    spec = importlib.util.spec_from_file_location("store_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.revision == "p1_0a_stored_objects" and migration.down_revision == "0054"
    with create_engine("sqlite://").begin() as conn:
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()
        schema = inspect(conn)
        assert next(c for c in schema.get_columns("stored_objects") if c["name"] == "content_hmac")["nullable"]
        assert schema.get_table_names() == ["stored_objects"]
        assert {tuple(i["column_names"]) for i in schema.get_indexes("stored_objects")} >= {
            ("owner_user_id", "kind", "deleted_at"), ("owner_user_id", "content_hmac")}
        migration.downgrade()
        assert inspect(conn).get_table_names() == []


def test_identical_content_hashes_are_private_to_owner(db_session, storage, accounts):
    a, b = [put(db_session, storage, owner, b"same bytes") for owner in accounts]
    assert a.content_hmac != b.content_hmac


def test_default_storage_is_separate_from_cas(db_session, accounts, monkeypatch, tmp_path):
    from app.services.import_.file_storage import default_file_storage
    vault = s.vault_file_storage
    assert vault is not default_file_storage
    assert vault._base_dir.resolve() != default_file_storage._base_dir.resolve()
    monkeypatch.setattr(vault, "_base_dir", tmp_path / "vault")
    obj = s.put(db_session, owner_user_id=accounts[0].id, data=b"vault", name="doc", mime="text/plain", kind="vault_document")
    assert (tmp_path / "vault" / obj.storage_ref).exists()
    assert s.read(db_session, obj.id, user_id=accounts[0].id) == b"vault"
    s.delete(db_session, obj.id, user_id=accounts[0].id)
    db_session.commit()
    assert not (tmp_path / "vault" / f"stored/{accounts[0].id}/{obj.id}").exists()


@pytest.mark.parametrize("code", ["NoSuchKey", "AccessDenied", "InternalError"])
def test_storage_client_errors_are_sanitized(db_session, storage, accounts, monkeypatch, caplog, code):
    from botocore.exceptions import ClientError
    obj = put(db_session, storage, accounts[0])
    def fail(reference):
        raise ClientError({"Error": {"Code": code, "Message": "private-bucket/private-key"}}, "GetObject")
    monkeypatch.setattr(storage, "read", fail)
    with pytest.raises(s.StoreIntegrityError) as caught:
        s.read(db_session, obj.id, user_id=accounts[0].id, storage=storage)
    assert "private-bucket" not in str(caught.value) + caplog.text
    assert caught.value.__suppress_context__


def test_default_account_deletion_uses_vault_storage(db_session, accounts, monkeypatch, tmp_path):
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    monkeypatch.setattr(s.vault_file_storage, "_base_dir", tmp_path / "vault")
    user = accounts[0]
    obj = s.put(db_session, owner_user_id=user.id, data=b"vault", name="doc", mime="text/plain", kind="vault_document")
    path = tmp_path / "vault" / obj.storage_ref
    user.pending_deletion = True
    user.deletion_scheduled_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()
    assert hard_delete_expired_accounts(db_session) == 1
    assert not path.exists()
