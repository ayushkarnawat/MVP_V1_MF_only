"""Read the MF gold/silver sleeve once; module links are never added here."""
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.enums import AssetType
from app.services.analytics.lookthrough import DisclosureScope, get_disclosure_scope


async def look_through(db: Session, member_ids: Sequence[UUID], on: date) -> Decimal:
    if not member_ids:
        return Decimal('0')
    scope = await get_disclosure_scope(db, sorted(set(member_ids)))
    # The existing MF reader has no historical-date argument. Never present
    # today's units or NAV as a historical value.
    if any(nav_date > on for nav_date in scope.nav_dates.values()):
        raise ValueError('MF historical look-through is unavailable for this date')
    return sum(disclosed_gold_values(scope).values(), Decimal('0'))


def disclosed_gold_values(scope: DisclosureScope) -> dict[UUID, Decimal]:
    by_batch = {batch.id: sid for sid, batch in scope.selected.items()}
    values: dict[UUID, Decimal] = {}
    for row in scope.raw_rows:
        if row.asset_type == AssetType.GOLD_SILVER and row.pct_to_nav is not None:
            sid = by_batch[row.batch_id]
            values[sid] = values.get(sid, Decimal('0')) + scope.values[sid] * row.pct_to_nav / 100
    return values


def uncovered_gold_funds(scope: DisclosureScope) -> dict[UUID, Decimal]:
    """Native gold funds still count when their AMC has no written disclosure."""
    from app.services.home.allocation import bucket_class

    return {sid: value for sid, value in scope.values.items()
            if sid not in scope.selected and sid in scope.schemes
            and bucket_class(scope.schemes[sid].sebi_category, scope.schemes[sid].name) == 'gold'}
