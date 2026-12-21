import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.admin.degraded import send_digest
from scripts.job_summary import emit_summary


def main() -> int:
    try:
        with SessionLocal() as db:
            covered = send_digest(db, datetime.now(timezone.utc))
            emit_summary(rows_emailed=covered)
    except Exception as exc:
        print(f"Degraded-parts digest failed: {type(exc).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
