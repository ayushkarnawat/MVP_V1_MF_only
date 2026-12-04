from sqlalchemy.orm import Session

from app.config import settings
from app.models.app_settings import FeatureFlag
from app.services.settings import flag_enabled


def hypotheticals_enabled(db: Session) -> bool:
    row = db.query(FeatureFlag.id).filter_by(
        key="scenario_hypotheticals", environment=settings.environment,
    ).first()
    if row is None:
        return settings.scenario_hypotheticals_enabled
    return flag_enabled(db, "scenario_hypotheticals")
