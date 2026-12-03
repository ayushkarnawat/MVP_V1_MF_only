"""List missing grandfather NAVs; --fetch explicitly warms their full histories."""
import argparse
import asyncio
from pathlib import Path
import sys
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.reference import Scheme
from app.services.dashboard.nav import warm_nav_history
from app.services.tax.grandfather import missing_grandfather_navs


def run(db: Session, *, fetch: bool = False) -> list[UUID]:
    missing = missing_grandfather_navs(db)
    if fetch and missing:
        schemes = db.scalars(select(Scheme).where(Scheme.id.in_(missing))).all()
        # A current NAV does not prove the 2018 history is present.
        asyncio.run(warm_nav_history(db, schemes, fresh_ids=set()))
        missing = missing_grandfather_navs(db)
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    with SessionLocal() as db:
        missing = run(db, fetch=args.fetch)
        for scheme_id in missing:
            print(scheme_id)
    return 1 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())
