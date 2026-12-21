"""Vault storage has no CAS retention policy; S3 requires its own bucket."""

from pathlib import Path

from app.config import settings
from app.services.import_.file_storage import FileStorage, LocalFileStorage, S3FileStorage


def build_vault_storage() -> FileStorage:
    if settings.vault_storage_backend == "s3":
        if not settings.vault_storage_bucket_name or settings.vault_storage_bucket_name == settings.cas_files_bucket_name:
            raise RuntimeError("VAULT_STORAGE_BUCKET_NAME must be a dedicated bucket without CAS expiry")
        return S3FileStorage(settings.vault_storage_bucket_name)
    if settings.vault_storage_backend != "local":
        raise RuntimeError("Unknown VAULT_STORAGE_BACKEND")
    if Path(settings.vault_storage_dir).resolve() == Path(settings.cas_file_storage_dir).resolve():
        raise RuntimeError("VAULT_STORAGE_DIR must differ from CAS storage")
    return LocalFileStorage(settings.vault_storage_dir)


vault_file_storage = build_vault_storage()
