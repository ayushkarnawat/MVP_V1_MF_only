from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import users_admin
from app.services.admin.audit import audit

router = APIRouter(prefix="/admin/api/search", tags=["admin-search"])


@router.get("", response_model=list[users_admin.UserHit])
def search(q: str = Query(default="", max_length=200),
           actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    rows = users_admin.search(db, q)
    audit(db, actor, "users.search", "users", after={"rows":len(rows)}, reason="Search accounts")
    db.commit()
    return rows
