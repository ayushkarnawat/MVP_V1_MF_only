"""Warm the two internal model slots after cron starts the service. No downloads."""
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.mira import MiraModelRelease
from app.config import settings
from app.services.mira.model_client import ModelClient, start_fingerprint


def main():
    with SessionLocal() as db:
        releases = list(db.scalars(select(MiraModelRelease.file_sha256).where(
            MiraModelRelease.active.is_(True), MiraModelRelease.kind == 'model')))
    if not releases:
        print('mira-warm: no approved model, nothing to warm')
        return 0
    approved = releases[0] if len(releases) == 1 else None
    if not settings.mira_model_url:
        return 0
    worker = start_fingerprint()
    if worker is not None:
        worker.join()
    def warm(slot):
        return ModelClient(approved_sha=approved).pick('Show total portfolio value', ['portfolio.total_value'], slot=slot)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(warm, (0, 1)))
    return 0 if all(r == 'A' for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
