"""Send today's saved AMC arrivals in one plain-text email."""
import logging
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.intake.arrivals import IST, send_arrivals
from scripts.job_summary import emit_summary


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        sent = send_arrivals(db, datetime.now(IST).date())
    emit_summary(sent=sent)
    return 0


if __name__ == '__main__':
    sys.exit(main())
