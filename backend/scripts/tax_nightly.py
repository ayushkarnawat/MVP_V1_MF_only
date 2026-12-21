"""Send tax lot reminders in the caller's transaction."""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.services.tax.reminders import send_turning_long_term


def main(db=None, *, now=None):
    if db is None:
        with SessionLocal() as session:
            return main(session, now=now)
    try:
        sent = send_turning_long_term(db, now or datetime.now(timezone.utc))
        db.commit()
    except Exception:
        db.rollback()
        raise
    print(f'TAX_NIGHTLY notified={sent}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
