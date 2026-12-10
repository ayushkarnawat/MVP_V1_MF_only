"""Translate the shared asset spine to the existing Decimal XIRR solver."""
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, AssetOwner
from app.services.analytics.xirr import xirr
from app.services.assets.valuations import latest

_OUTFLOWS = frozenset({'purchase', 'capital_cost', 'charge', 'exchange_in'})
_INFLOWS = frozenset({'sale', 'income', 'redemption', 'exchange_out'})


def to_cashflows(flows: Sequence[AssetCashFlow], terminal: tuple[date, Decimal] | None
                 ) -> list[tuple[date, Decimal]]:
    result = []
    for flow in flows:
        if flow.kind not in _OUTFLOWS | _INFLOWS:
            raise ValueError('Unknown cash-flow kind')
        if not isinstance(flow.amount, Decimal) or not flow.amount.is_finite() or flow.amount < 0:
            raise ValueError('Stored amounts must be finite non-negative Decimals')
        result.append((flow.flow_date, -flow.amount if flow.kind in _OUTFLOWS else flow.amount))
    if terminal is not None:
        if not isinstance(terminal[1], Decimal) or not terminal[1].is_finite() or terminal[1] < 0:
            raise ValueError('Terminal value must be a finite non-negative Decimal')
        result.append(terminal)
    return result


def family_xirr(db: Session, member_ids: Sequence[UUID]) -> Decimal | None:
    if not member_ids:
        return None
    shares = (select(AssetOwner.asset_id, func.sum(AssetOwner.share_pct).label('share_pct'))
              .where(AssetOwner.household_member_id.in_(member_ids))
              .group_by(AssetOwner.asset_id).subquery())
    holdings = db.execute(select(Asset, shares.c.share_pct).join(shares, shares.c.asset_id == Asset.id)
                          .where(Asset.cost_basis_kind.in_(['purchase', 'estimated_from_rate']),
                                 Asset.entry_precision == 'exact')).all()
    combined = []
    for asset, share_pct in holdings:
        terminal = None
        if asset.status == 'active':
            valuation = latest(db, asset.id)
            if valuation is None:
                return None  # Missing value must not silently turn into a total loss.
            terminal = (valuation.as_of, valuation.value)
        flows = list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id)
                                .order_by(AssetCashFlow.flow_date, AssetCashFlow.id)))
        if terminal is not None and any(flow.flow_date > terminal[0] for flow in flows):
            return None  # A valuation before the latest transaction cannot close the series.
        converted = to_cashflows(flows, terminal)
        if asset.cost_basis_kind == 'purchase':
            outflow_dates = [on for on, amount in converted if amount < 0]
            if not outflow_dates or (max(on for on, _ in converted) - min(outflow_dates)).days < 365:
                return None
        fraction = share_pct / Decimal('100')
        combined.extend((on, amount * fraction) for on, amount in converted)
    return xirr(combined)
