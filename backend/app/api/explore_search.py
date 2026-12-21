from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore.schemas import SearchResult
from app.services.explore.search import search_funds, utc_now

router = APIRouter()


@router.get("/search", response_model=SearchResult)
def search(
    q: str = Query(default="", max_length=200),
    limit: int = Query(default=8, ge=1, le=50),
    user: User = Depends(get_data_user),
    db: Session = Depends(get_db),
) -> SearchResult:
    return search_funds(db, user.id, q, limit, now=utc_now())
