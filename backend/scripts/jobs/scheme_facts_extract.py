"""Weekly extraction of scheme facts from retained documents."""
from datetime import datetime
import logging
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.explore.scheme_facts_extract import refresh_scheme_facts


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        count = refresh_scheme_facts(db, today=datetime.now(ZoneInfo("Asia/Kolkata")).date())
        db.commit()
        if count:
            logging.getLogger(__name__).info("Scheme facts checked: %d", count)


if __name__ == "__main__":
    main()
