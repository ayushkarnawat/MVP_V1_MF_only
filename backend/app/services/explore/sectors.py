"""Resolve reviewed sector aliases and retain unknown disclosure labels."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.reference import SectorMap


def canonical_sector(db: Session, raw: str | None) -> str:
    cleaned = " ".join((raw or "").split())
    if not cleaned:
        return ""
    db.flush()
    row = db.scalar(select(SectorMap).where(func.lower(SectorMap.raw_sector) == cleaned.lower())
                    .order_by((SectorMap.status == "mapped").desc(), SectorMap.raw_sector).limit(1))
    if row is not None:
        return row.canonical_sector if row.status == "mapped" else cleaned
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    db.execute(insert(SectorMap).values(
        id=uuid.uuid4(), raw_sector=cleaned, canonical_sector=cleaned, status="unmapped",
    ).on_conflict_do_nothing(index_elements=["raw_sector"]))
    row = db.scalar(select(SectorMap).where(SectorMap.raw_sector == cleaned))
    return row.canonical_sector if row is not None and row.status == "mapped" else cleaned
