"""Account-scoped on/off switch for the Gold and Real Estate asset classes.

Both flags default OFF. One helper so the routes, the Home allocation and the reminders job
agree on what "off" means: no tracked assets of that class.
"""
from uuid import UUID

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.settings import flag_enabled

ASSET_CLASS_FLAGS = {"gold": "gold", "real_estate": "real_estate"}


def enabled_classes(db: Session, user_id: UUID) -> list[str]:
    return [cls for cls, key in ASSET_CLASS_FLAGS.items() if flag_enabled(db, key, account_id=user_id)]


def _gate(key: str):
    def dependency(user: User = Depends(get_data_user), db: Session = Depends(get_db)) -> None:
        # 404 like the vault_forwarding routes: a switched-off feature looks absent.
        if not flag_enabled(db, key, account_id=user.id):
            raise HTTPException(status_code=404, detail={"code": "not_found"})
    return dependency


require_gold = _gate("gold")
require_real_estate = _gate("real_estate")
