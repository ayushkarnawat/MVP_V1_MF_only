"""Versioned vault keys, authenticated file encryption and keyed content lookup."""

import hashlib
import hmac
import os
import uuid

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings
from app.services.import_.crypto import decode_key


class KeyVersionUnavailable(RuntimeError):
    pass


def new_file_key() -> bytes:
    return os.urandom(32)


def aad_for(object_id: uuid.UUID, owner_user_id: uuid.UUID) -> bytes:
    return f"unifolio.store.v1|{object_id}|{owner_user_id}".encode("ascii")


def master_key(version: int) -> bytes:
    if version <= 0:
        raise KeyVersionUnavailable("Vault key version is unavailable")
    if version == settings.vault_master_key_version:
        return decode_key(settings.vault_master_key, "VAULT_MASTER_KEY")
    if version == settings.vault_master_key_previous_version:
        return decode_key(settings.vault_master_key_previous, "VAULT_MASTER_KEY_PREVIOUS")
    raise KeyVersionUnavailable("Vault key version is unavailable")


def encrypt_blob(data: bytes, file_key: bytes, aad: bytes) -> tuple[bytes, bytes]:
    if len(file_key) != 32:
        raise ValueError("File key must contain 32 bytes")
    nonce = os.urandom(12)
    return nonce, AESGCM(file_key).encrypt(nonce, data, aad)


def decrypt_blob(nonce: bytes, ciphertext: bytes, file_key: bytes, aad: bytes) -> bytes:
    if len(file_key) != 32:
        raise ValueError("File key must contain 32 bytes")
    return AESGCM(file_key).decrypt(nonce, ciphertext, aad)


def wrap_key(file_key: bytes, *, version: int, aad: bytes) -> bytes:
    nonce, ciphertext = encrypt_blob(file_key, master_key(version), aad)
    return nonce + ciphertext


def unwrap_key(wrapped: bytes, *, version: int, aad: bytes) -> bytes:
    return decrypt_blob(wrapped[:12], wrapped[12:], master_key(version), aad)


def content_hmac(data: bytes, *, owner_user_id: uuid.UUID) -> str:
    pepper = decode_key(settings.vault_hmac_pepper, "VAULT_HMAC_PEPPER")
    return hmac.new(pepper, owner_user_id.bytes + data, hashlib.sha256).hexdigest()


def encrypt_small(secret: bytes, *, aad: bytes) -> bytes:
    version = settings.vault_master_key_version
    return version.to_bytes(4, "big") + wrap_key(secret, version=version, aad=b"unifolio.secret.v1|" + aad)


def decrypt_small(token: bytes, *, aad: bytes) -> bytes:
    return unwrap_key(token[4:], version=int.from_bytes(token[:4], "big"), aad=b"unifolio.secret.v1|" + aad)


def rewrap_small(token: bytes, old: int, new: int, *, aad: bytes) -> bytes:
    if int.from_bytes(token[:4], "big") != old:
        raise ValueError("Small secret key version does not match")
    secret = decrypt_small(token, aad=aad)
    return new.to_bytes(4, "big") + wrap_key(secret, version=new, aad=b"unifolio.secret.v1|" + aad)
