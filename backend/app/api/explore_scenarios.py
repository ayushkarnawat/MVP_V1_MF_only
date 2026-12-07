from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import scenarios

router = APIRouter()


@router.get("/funds/{scheme_id}/scenarios", response_model=scenarios.ScenarioResult)
def scenarios_for_fund(scheme_id: UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return scenarios.scenarios_for_fund(db, scheme_id)
