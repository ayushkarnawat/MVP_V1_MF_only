"""Idempotent Explore search-column backfill; also used by scheme-master-daily."""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal, commit_off_loop
from app.models.reference import Scheme
from app.services.explore.normalise import base_name, family_key, option_kind, search_key


def _fill_scheme_search_columns(db: Session) -> int:
    changed = 0
    for scheme in db.query(Scheme).filter(Scheme.is_active.is_(True)).yield_per(1000):
        values = (option_kind(scheme.name, None),
                  family_key(scheme.amc_name, base_name(scheme.name)),
                  search_key(scheme.name, scheme.amc_name))
        if (scheme.option_kind, scheme.family_key, scheme.search_key) != values:
            scheme.option_kind, scheme.family_key, scheme.search_key = values
            changed += 1
    return changed


def backfill_scheme_search_columns(db: Session) -> int:
    try:
        changed = _fill_scheme_search_columns(db)
        if changed:
            db.commit()
    except Exception:
        db.rollback()
        raise
    return changed


async def backfill_scheme_search_columns_async(db: Session) -> int:
    try:
        changed = _fill_scheme_search_columns(db)
        if changed:
            await commit_off_loop(db)
    except Exception:
        db.rollback()
        raise
    return changed


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        logging.info("scheme search columns: updated=%s", backfill_scheme_search_columns(db))


if __name__ == "__main__":
    main()
