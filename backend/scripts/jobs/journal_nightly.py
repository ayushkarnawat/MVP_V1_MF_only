"""Refresh journal events, purge expired trash and deliver review reminders."""
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.events.registry import run_nightly
from app.services.events.worth_noting import send_review_due
from app.services.journal.notes import purge_trash


def main(db=None, *, now=None) -> int:
    if db is None:
        with SessionLocal() as session:
            return main(session, now=now)
    now = now or datetime.now(timezone.utc)
    try:
        written = asyncio.run(run_nightly(db, now))
        purged = purge_trash(db, now)
        notified = send_review_due(db, now)
        db.commit()
    except Exception:
        db.rollback()
        raise
    print(f"JOURNAL_NIGHTLY written={written} purged={purged} notified={notified}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
