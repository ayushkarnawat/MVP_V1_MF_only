"""Statement coverage derived from confirmed member imports."""

import uuid
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.imports import Import, ImportStatus


def latest_statement_end(db: Session, member_id: uuid.UUID) -> date | None:
    return db.query(func.max(Import.statement_to_date)).filter(
        Import.household_member_id == member_id,
        Import.status == ImportStatus.CONFIRMED,
    ).scalar()
