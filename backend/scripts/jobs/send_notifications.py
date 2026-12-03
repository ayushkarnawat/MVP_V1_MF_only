"""Send one batch from the notification outbox."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.notifications.outbox import run_outbox
from scripts.job_summary import emit_summary


def main(db: Session | None = None) -> int:
    if db is None:
        with SessionLocal() as session:
            return main(session)
    result = run_outbox(db)
    print(f"NOTIFICATION_OUTBOX sent={result.sent} retried={result.retried} failed={result.failed} skipped={result.skipped} suppressed={result.suppressed} deferred={result.deferred}")
    if result.failed:
        print(f"NOTIFICATION_ALERT failed={result.failed}")
    emit_summary(sent=result.sent, retried=result.retried, failed=result.failed, skipped=result.skipped,
                 suppressed=result.suppressed, deferred=result.deferred)
    return 0


if __name__ == "__main__":
    sys.exit(main())
