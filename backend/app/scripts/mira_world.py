"""Build the public world board after news refreshes and overnight."""
from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.services.admin.degraded import record_degraded
from app.services.mira.world.events import build_events


def main() -> None:
    try:
        with SessionLocal() as db:
            build_events(db, datetime.now(timezone.utc))
            db.commit()
    except Exception:
        record_degraded('mira', 'world_job_failed', 'world', 'World board job failed')
        raise RuntimeError('World board job failed') from None


if __name__ == '__main__':
    main()
