"""Daily prices from the public AMFI latest-NAV snapshot."""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme
from app.services.analytics.scheme_universe import UniverseRow as AmfiRow


@dataclass(frozen=True)
class TopupReport:
    inserted: int = 0
    skipped: int = 0
    unknown_scheme: int = 0


def topup_prices(db: Session, amfi_rows: Iterable[AmfiRow], today: date) -> TopupReport:
    schemes = {s.amfi_code: s for s in db.query(Scheme).filter(Scheme.amfi_code.isnot(None)).all()}
    insert = {"sqlite": sqlite_insert, "postgresql": postgresql_insert}[db.get_bind().dialect.name]
    inserted = skipped = unknown = 0
    try:
        for row in amfi_rows:
            scheme = schemes.get(row.amfi_code)
            if scheme is None:
                unknown += 1
                continue
            if (not scheme.is_active or row.nav is None or not row.nav.is_finite() or row.nav <= 0
                    or row.nav_date is None or row.nav_date > today):
                skipped += 1
                continue
            result = db.execute(insert(NavHistory).values(
                scheme_id=scheme.id, date=row.nav_date, nav=row.nav,
            ).on_conflict_do_nothing(index_elements=[NavHistory.scheme_id, NavHistory.date]))
            inserted += result.rowcount
            skipped += 1 - result.rowcount
        db.commit()
    except Exception:
        db.rollback()
        raise
    return TopupReport(inserted, skipped, unknown)
