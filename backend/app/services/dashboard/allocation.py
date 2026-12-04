"""Shallow asset-class/AMC allocation — Dashboard Service's own job per
PRD-03 FR-4, not deferred to the (unbuilt) Analytics service. Groups
already-computed holdings; does no NAV fetching or FIFO processing of its
own."""

from __future__ import annotations

import uuid
from collections import defaultdict
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.dashboard.holdings import compute_holdings
from app.services.dashboard.schemas import AllocationBucket, AllocationSummary
from app.services.dashboard.allocation_labels import asset_class_bucket


async def compute_allocation(db: Session, household_member_ids: list[uuid.UUID]) -> AllocationSummary:
    holdings = await compute_holdings(db, household_member_ids)

    valued_holdings = [h for h in holdings if not h.nav_unavailable]
    nav_unavailable_count = len(holdings) - len(valued_holdings)

    total_value = sum((Decimal(h.current_value) for h in valued_holdings), Decimal("0"))

    # Bucket label needs the raw sebi_category. HoldingRow now carries it too
    # (`sebi_category`); this lookup is kept as is rather than editing hot shared
    # code for a one-query saving. It is one batch query for every scheme in
    # this holding set, not one query per holding row.
    scheme_ids = {uuid.UUID(h.scheme_id) for h in valued_holdings}
    schemes = {s.id: s for s in db.query(Scheme).filter(Scheme.id.in_(scheme_ids)).all()} if scheme_ids else {}

    by_class: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    by_amc: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    for holding in valued_holdings:
        value = Decimal(holding.current_value)
        by_amc[holding.amc_name] += value
        scheme = schemes.get(uuid.UUID(holding.scheme_id))
        by_class[asset_class_bucket(scheme.sebi_category if scheme else "", scheme.name if scheme else holding.scheme_name)] += value

    def _to_buckets(grouped: dict[str, Decimal]) -> list[AllocationBucket]:
        buckets = []
        for label, value in sorted(grouped.items(), key=lambda item: item[1], reverse=True):
            percentage = (value / total_value * 100) if total_value else Decimal("0")
            buckets.append(AllocationBucket(label=label, current_value=str(value), percentage=str(percentage.quantize(Decimal("0.01")))))
        return buckets

    return AllocationSummary(
        by_asset_class=_to_buckets(by_class),
        by_amc=_to_buckets(by_amc),
        total_value=str(total_value),
        nav_unavailable_count=nav_unavailable_count,
    )
