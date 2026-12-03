import base64
import hashlib
import uuid

import pytest
from cryptography.exceptions import InvalidTag

from app.config import settings
from app.services.stored_objects import envelope as e


def test_new_file_keys_are_independent_256_bit_keys():
    a, b = e.new_file_key(), e.new_file_key()
    assert len(a) == len(b) == 32 and a != b


def test_aad_format_binds_object_and_owner():
    obj, owner = uuid.uuid4(), uuid.uuid4()
    assert e.aad_for(obj, owner) == f"unifolio.store.v1|{obj}|{owner}".encode()


def test_blob_and_wrapped_key_round_trip_bind_aad():
    key, aad = e.new_file_key(), b"test-object-and-owner"
    nonce, ciphertext = e.encrypt_blob(b"invented document", key, aad)
    wrapped = e.wrap_key(key, version=1, aad=aad)
    assert len(nonce) == 12
    assert e.unwrap_key(wrapped, version=1, aad=aad) == key
    assert e.decrypt_blob(nonce, ciphertext, key, aad) == b"invented document"
    with pytest.raises(InvalidTag):
        e.unwrap_key(wrapped, version=1, aad=b"another owner")
    with pytest.raises(InvalidTag):
        e.decrypt_blob(nonce, ciphertext, key, b"another object")


@pytest.mark.parametrize("size", [16, 24])
def test_blob_helpers_require_256_bit_keys(size):
    with pytest.raises(ValueError, match="32 bytes"):
        e.encrypt_blob(b"data", b"k" * size, b"aad")
    with pytest.raises(ValueError, match="32 bytes"):
        e.decrypt_blob(b"n" * 12, b"ciphertext", b"k" * size, b"aad")


def test_missing_master_key_version_raises_key_version_unavailable(monkeypatch):
    with pytest.raises(e.KeyVersionUnavailable):
        e.master_key(99)
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 0)
    with pytest.raises(e.KeyVersionUnavailable):
        e.master_key(0)


def test_wrong_master_key_cannot_unwrap(monkeypatch):
    wrapped = e.wrap_key(e.new_file_key(), version=1, aad=b"a")
    monkeypatch.setattr(settings, "vault_master_key", base64.b64encode(b"w" * 32).decode())
    with pytest.raises(InvalidTag):
        e.unwrap_key(wrapped, version=1, aad=b"a")


@pytest.mark.parametrize("field", ["vault_master_key", "vault_hmac_pepper"])
def test_invalid_key_material_fails_closed(monkeypatch, field):
    monkeypatch.setattr(settings, field, base64.b64encode(b"short").decode())
    with pytest.raises(RuntimeError):
        e.master_key(1) if field == "vault_master_key" else e.content_hmac(b"x", owner_user_id=uuid.UUID(int=1))


def test_hmac_changes_with_the_pepper(monkeypatch):
    before = e.content_hmac(b"x", owner_user_id=uuid.UUID(int=1))
    assert len(before) == 64 and before != hashlib.sha256(b"x").hexdigest()
    monkeypatch.setattr(settings, "vault_hmac_pepper", base64.b64encode(b"j" * 32).decode())
    assert e.content_hmac(b"x", owner_user_id=uuid.UUID(int=1)) != before


def test_encrypt_small_round_trip_binds_aad_and_remembers_version(monkeypatch):
    token = e.encrypt_small(b"invented password", aad=b"member and sender")
    assert e.decrypt_small(token, aad=b"member and sender") == b"invented password"
    with pytest.raises(InvalidTag):
        e.decrypt_small(token, aad=b"other sender")
    monkeypatch.setattr(settings, "vault_master_key_previous", settings.vault_master_key)
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 1)
    monkeypatch.setattr(settings, "vault_master_key_version", 2)
    monkeypatch.setattr(settings, "vault_master_key", base64.b64encode(b"n" * 32).decode())
    assert e.decrypt_small(token, aad=b"member and sender") == b"invented password"


def test_tampered_small_secret_fails_closed():
    token = e.encrypt_small(b"secret", aad=b"a")
    with pytest.raises(InvalidTag):
        e.decrypt_small(token[:-1] + bytes([token[-1] ^ 1]), aad=b"a")


def test_small_secrets_and_file_wraps_have_distinct_domains():
    aad = b"same caller aad"
    wrapped = e.wrap_key(b"k" * 32, version=1, aad=aad)
    with pytest.raises(InvalidTag):
        e.decrypt_small((1).to_bytes(4, "big") + wrapped, aad=aad)
    token = e.encrypt_small(b"k" * 32, aad=aad)
    with pytest.raises(InvalidTag):
        e.unwrap_key(token[4:], version=1, aad=aad)


def test_rewrap_small_rotates_version_and_retains_domain(monkeypatch):
    token = e.encrypt_small(b"secret", aad=b"a")
    monkeypatch.setattr(settings, "vault_master_key_previous", settings.vault_master_key)
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 1)
    monkeypatch.setattr(settings, "vault_master_key_version", 2)
    monkeypatch.setattr(settings, "vault_master_key", base64.b64encode(b"n" * 32).decode())
    rotated = e.rewrap_small(token, 1, 2, aad=b"a")
    monkeypatch.setattr(settings, "vault_master_key_previous_version", 0)
    assert rotated[:4] == (2).to_bytes(4, "big")
    assert e.decrypt_small(rotated, aad=b"a") == b"secret"
    with pytest.raises(InvalidTag):
        e.unwrap_key(rotated[4:], version=2, aad=b"a")
