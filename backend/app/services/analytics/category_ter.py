from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.analytics.category_ranking import _aum_weighted_average, _latest_aaum_by_scheme
from app.services.analytics.ter import _latest_ter_for_scheme


async def category_ter_context(
    db: Session, universe: list[Scheme]
) -> tuple[dict[uuid.UUID, Decimal], Decimal | None]:
    """TER-vs-category-average inputs, computed once per category so a
    portfolio holding several funds in the same category doesn't repeat
    the AUM-weighted average for every held scheme in it."""
    if not universe:
        return {}, None
    ter_by_scheme = {
        s.id: info[0] for s in universe if (info := _latest_ter_for_scheme(db, s.id)) is not None
    }
    aaum_by_scheme = _latest_aaum_by_scheme(db, list(ter_by_scheme.keys()))
    category_avg = _aum_weighted_average(ter_by_scheme, aaum_by_scheme)
    return ter_by_scheme, category_avg



_category_ter_context = category_ter_context
