"""Transaction-scoped serialization shared by manual and daily AMC writes."""
import hashlib

from sqlalchemy import text
from sqlalchemy.orm import Session


def lock_house(db: Session, amc_name: str) -> None:
    if db.get_bind().dialect.name == 'postgresql':
        key = int.from_bytes(hashlib.sha256(('amc-house:' + amc_name).encode()).digest()[:8], signed=True)
        db.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': key})
