import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import settings
from app.db.session import SessionLocal
from app.services.vault.inbound_worker import run_worker
from scripts.job_summary import emit_summary


def main():
    queue_url = getattr(settings, "vault_inbound_queue_url", "")
    if not queue_url:
        raise ValueError("Vault inbound queue is not configured")
    with SessionLocal() as db:
        count = run_worker(db, queue_url=queue_url)
        emit_summary(processed=count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
