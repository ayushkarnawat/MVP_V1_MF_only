"""Temporary P1 seam. Claude replaces this stub with P1's module at merge."""
import uuid
from datetime import date
from typing import TypedDict

from sqlalchemy.orm import Session


class RatingAlertState(TypedDict):
    scheme_id: uuid.UUID
    fund_name: str
    house: str
    disclosure_month: date


def rating_alert_state(db: Session) -> list[RatingAlertState]:
    """Affected funds, houses and disclosure months; empty until P1 is merged."""
    return []
