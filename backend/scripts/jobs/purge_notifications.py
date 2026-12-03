"""Purge notifications and their deliveries after the 90-day retention period."""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.notifications.cleanup import purge_old
from scripts.job_summary import emit_summary


def main(db: Session | None = None) -> int:
    if db is None:
        with SessionLocal() as session:
            return main(session)
    count = purge_old(db, now=datetime.now(timezone.utc))
    db.commit()
    print(f'NOTIFICATIONS_PURGED count={count}')
    emit_summary(purged=count)
    return 0


if __name__ == '__main__':
    sys.exit(main())
