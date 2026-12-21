"""One release gate for readers of published V2 scores."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import FundScoreV2
from app.services.settings import get_setting


def score_visible(db: Session, on: date) -> bool:
    if not get_setting(db, "explore.score_visible", False, on=on):
        return False
    return db.scalar(select(FundScoreV2.scheme_id).where(
        FundScoreV2.status == "PUBLISHED", FundScoreV2.as_of <= on,
    ).limit(1)) is not None
