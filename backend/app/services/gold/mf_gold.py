"""Read the MF gold/silver sleeve once; module links are never added here."""
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.enums import AssetType
from app.services.analytics.lookthrough import get_disclosure_scope


async def look_through(db: Session, member_ids: Sequence[UUID], on: date) -> Decimal:
    if not member_ids:
        return Decimal('0')
    scope = await get_disclosure_scope(db, sorted(set(member_ids)))
    # The existing MF reader has no historical-date argument. Never present
    # today's units or NAV as a historical value.
    if any(nav_date > on for nav_date in scope.nav_dates.values()):
        raise ValueError('MF historical look-through is unavailable for this date')
    by_batch = {batch.id: sid for sid, batch in scope.selected.items()}
    return sum((scope.values[by_batch[row.batch_id]] * row.pct_to_nav / 100
                for row in scope.raw_rows
                if row.asset_type == AssetType.GOLD_SILVER and row.pct_to_nav is not None), Decimal('0'))
