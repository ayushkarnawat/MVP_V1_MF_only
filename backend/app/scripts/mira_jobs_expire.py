"""Remove expired waiting uploads, including while Mira is disabled."""
from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.services.admin.degraded import record_degraded
from app.services.mira.jobs.engine import expire_waiting


def main() -> None:
    try:
        with SessionLocal() as db:
            count = expire_waiting(db, now=datetime.now(timezone.utc))
        print(f'expired={count}')
    except Exception:
        record_degraded('mira', 'jobs_expire_failed', 'jobs', 'Waiting job expiry failed')
        raise RuntimeError('Waiting job expiry failed') from None


if __name__ == '__main__':
    main()
