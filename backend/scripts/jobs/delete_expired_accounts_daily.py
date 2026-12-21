import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.auth.account_deletion import hard_delete_expired_accounts
from app.models.user import User
from app.services.admin import privacy, user_data

logger = logging.getLogger(__name__)


def run(db: Session, *, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    try:
        expired = db.scalars(select(User).where(User.pending_deletion.is_(True),
            User.deletion_scheduled_at <= now).with_for_update()).all()
        for user in expired:
            user_data.prepare_erasure(db, user.id)
        deleted = hard_delete_expired_accounts(db, now=now)
    except Exception:
        db.rollback()
        raise
    privacy.close_completed_erasures(db, now)
    return deleted


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        deleted = run(db)
        logger.info("delete_expired_accounts_daily: deleted_accounts=%d success=True", deleted)


if __name__ == "__main__":
    main()
