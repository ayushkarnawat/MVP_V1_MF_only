"""Freshness is required; optional folio details run in a savepoint."""

import logging
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal

from sqlalchemy import case
from sqlalchemy.orm import Session

from app.models.folio import Folio
from app.models.imports import Import
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import _LOT_CONSUMING_TYPES, _process_folio_lots
from app.services.import_ import coverage, facts
from app.services.import_.coverage_gap import evaluate_folio_coverage_gaps
from app.services.import_.parser import ParsedScheme, SchemeKey

logger = logging.getLogger(__name__)
DETAILS_WARNING = "We couldn't update folio details for this statement. Your transactions were saved."


def units_check(db: Session, folio: Folio, closing_units: Decimal | None,
                as_of: date | None) -> Literal["match", "differs", "not_checked"]:
    try:
        with db.begin_nested():
            folio.units_check_on = as_of
            if closing_units is None:
                folio.units_check, folio.units_check_diff = "not_checked", None
                return "not_checked"
            query = db.query(Transaction).filter_by(folio_id=folio.id)
            if as_of is not None:
                query = query.filter(Transaction.date <= as_of)
            rows = query.order_by(
                Transaction.date, case((Transaction.type.in_(_LOT_CONSUMING_TYPES), 1), else_=0), Transaction.id).all()
            units = _process_folio_lots(rows)[0]
            difference = abs(closing_units - units)
            folio.units_check_diff = difference
            open_rows = db.query(SourceDifference).filter_by(folio_id=folio.id, kind="units_differ", resolved_at=None).all()
            if difference > Decimal("0.001"):
                folio.units_check = "differs"
                detail = {"our_units": str(units), "closing_units": str(closing_units), "difference": str(difference)}
                if not open_rows:
                    db.add(SourceDifference(id=uuid.uuid4(), member_id=folio.household_member_id,
                        folio_id=folio.id, kind="units_differ", detail=detail))
                else:
                    for row in open_rows:
                        row.detail = detail
                return "differs"
            folio.units_check = "match"
            for row in open_rows:
                row.resolved_at, row.resolution = datetime.now(timezone.utc), "match"
            return "match"
    except Exception as error:
        logger.warning("Units check failed (%s)", type(error).__name__)
        return "not_checked"


def run(db: Session, *, member: HouseholdMember, import_rec: Import,
        parsed_schemes: list[ParsedScheme], folios_by_key: dict[SchemeKey, Folio],
        statement_to: date | None, source: str) -> list[str]:
    coverage.update_coverage(db, member.id, import_rec)
    coverage.record_sightings(db, import_rec, [folio.id for folio in folios_by_key.values()])
    try:
        with db.begin_nested():
            for scheme in parsed_schemes:
                folio = folios_by_key[scheme.key]
                if statement_to is not None:
                    for draft in scheme.facts.values():
                        facts.write_fact(db, folio_id=folio.id, fact=draft.fact, value=draft.value,
                            state=draft.state, reason=draft.reason, source=source,
                            as_of=statement_to, import_id=import_rec.id)
                units_check(db, folio, scheme.close_units, statement_to)
                evaluate_folio_coverage_gaps(db, folio.id)
    except Exception as error:
        logger.warning("Folio details update failed (%s)", type(error).__name__)
        return [DETAILS_WARNING]
    return []
