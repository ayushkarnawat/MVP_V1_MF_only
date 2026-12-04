import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.admin.job_catalog import sync_registry
from app.services.admin.watcher import ensure_watcher_registry, find_missed, record_and_alert
from scripts.job_summary import emit_summary


def main() -> int:
    try:
        with SessionLocal() as db:
            sync_registry(db)
            ensure_watcher_registry(db)
            db.commit()
            now = datetime.now(timezone.utc)
            missed = find_missed(db, now)
            outcome = record_and_alert(db, missed, now)
            emit_summary(missed=len(missed), recorded=outcome.recorded, alerts_sent=outcome.emails_sent)
    except Exception:
        print("Missed-run check failed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
