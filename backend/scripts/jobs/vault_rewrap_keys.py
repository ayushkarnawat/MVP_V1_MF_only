import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.session import SessionLocal
from app.services.admin.audit import audit_system
from app.services.stored_objects.store import rewrap_all
from app.services.vault.privacy import rewrap_secrets
from scripts.job_summary import emit_summary


def run(db):
    count = rewrap_all(db)
    secrets = rewrap_secrets(db)
    audit_system(db, "vault.rewrap", "stored_objects", reason="key rotation")
    db.commit()
    emit_summary(rewrapped=count, secrets=secrets)
    return 0


def main():
    with SessionLocal() as db:
        return run(db)


if __name__ == "__main__":
    sys.exit(main())
