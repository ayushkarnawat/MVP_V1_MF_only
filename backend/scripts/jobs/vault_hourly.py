import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.vault.inbound_worker import purge_held
from app.services.vault.requests import tick_requests
from app.services.vault.withdrawal import purge_due as purge_withdrawn
from scripts.job_summary import emit_summary


def run(db, *, now=None):
    now = now or datetime.now(timezone.utc)
    overdue, expired = tick_requests(db, now)
    purged = purge_held(db, now)
    # Vaults whose storing consent was withdrawn more than 30 days ago (owner decision 3, 14 Dec 2026).
    withdrawn_erased = purge_withdrawn(db, now)
    db.commit()
    emit_summary(overdue=overdue, expired=expired, purged=purged, withdrawn_erased=withdrawn_erased)
    return 0


def main():
    with SessionLocal() as db:
        return run(db)


if __name__ == "__main__":
    sys.exit(main())
