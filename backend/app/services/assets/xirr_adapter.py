"""Translate the shared asset spine to the existing Decimal XIRR solver."""
from calendar import monthrange
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, AssetOwner
from app.services.analytics.xirr import xirr
from app.services.assets.valuations import latest, today_ist
from app.services.settings import get_setting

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
        charges = flow.charges if flow.charges is not None else Decimal('0')
        if not isinstance(charges, Decimal) or not charges.is_finite() or charges < 0:
            raise ValueError('Charges must be finite non-negative Decimals')
        amount = -(flow.amount + charges) if flow.kind in _OUTFLOWS else flow.amount - charges
        result.append((flow.flow_date, amount))
    if terminal is not None:
        if not isinstance(terminal[1], Decimal) or not terminal[1].is_finite() or terminal[1] < 0:
            raise ValueError('Terminal value must be a finite non-negative Decimal')
        result.append(terminal)
    return result


ExclusionReason = Literal['no_valuation', 'flow_after_valuation', 'purchase_span_under_365_days',
                          'valuation_stale', 'past_without_exit', 'owner_shares_invalid',
                          'cost_basis_ineligible', 'rough_entry', 'xirr_unavailable']


@dataclass(frozen=True)
class ExcludedAsset:
    asset_id: UUID
    reason: ExclusionReason


@dataclass(frozen=True)
class FamilyXirrResult:
    value: Decimal | None = None
    excluded: tuple[ExcludedAsset, ...] = ()


def family_xirr(db: Session, member_ids: Sequence[UUID], *, on: date | None = None,
                live_gold_values: Mapping[UUID, tuple[date, Decimal]] | None = None) -> Decimal | None:
    return family_xirr_details(db, member_ids, on=on, live_gold_values=live_gold_values).value


def family_xirr_details(db: Session, member_ids: Sequence[UUID], *, on: date | None = None,
                        live_gold_values: Mapping[UUID, tuple[date, Decimal]] | None = None
                        ) -> FamilyXirrResult:
    """Live gold terminals must be supplied by the rate caller for the XIRR date."""
    if not member_ids:
        return FamilyXirrResult()
    on = on if on is not None else today_ist()
    max_age = get_setting(db, 'assets.xirr_valuation_max_age_months', 12, on=on)
    shares = (select(AssetOwner.asset_id, func.sum(AssetOwner.share_pct).label('share_pct'))
              .where(AssetOwner.household_member_id.in_(member_ids))
              .group_by(AssetOwner.asset_id).subquery())
    holdings = db.execute(select(Asset, shares.c.share_pct).join(shares, shares.c.asset_id == Asset.id)
                          .order_by(Asset.id)).all()
    combined: list[tuple[date, Decimal]] = []
    excluded: list[ExcludedAsset] = []
    for asset, share_pct in holdings:
        reason: ExclusionReason | None = None
        owner_rows = list(db.scalars(select(AssetOwner).where(AssetOwner.asset_id == asset.id)))
        if (any(not row.share_pct.is_finite() or row.share_pct <= 0 or row.share_pct > 100
                for row in owner_rows)
                or sum((row.share_pct for row in owner_rows), Decimal('0')) != Decimal('100')):
            reason = 'owner_shares_invalid'
        elif asset.cost_basis_kind not in {'purchase', 'estimated_from_rate'}:
            reason = 'cost_basis_ineligible'
        elif asset.entry_precision != 'exact':
            reason = 'rough_entry'
        terminal = None
        if reason is None and asset.status == 'active':
            live = (live_gold_values or {}).get(asset.id) if asset.asset_class == 'gold' else None
            if live is not None:
                if live[0] != on:
                    raise ValueError('Live gold value must be dated on the XIRR date')
                terminal = live
            else:
                valuation = latest(db, asset.id, on=on)
                if valuation is None:
                    reason = 'no_valuation'
                else:
                    terminal = (valuation.as_of, valuation.value)
                    month_index = valuation.as_of.year * 12 + valuation.as_of.month - 1 + max_age
                    year, month = divmod(month_index, 12)
                    expiry = date(year, month + 1, min(valuation.as_of.day, monthrange(year, month + 1)[1]))
                    if on > expiry:
                        reason = 'valuation_stale'
        if reason is not None:
            excluded.append(ExcludedAsset(asset.id, reason))
            continue
        flows = list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id)
                                .order_by(AssetCashFlow.flow_date, AssetCashFlow.id)))
        if asset.status == 'past' and not any(flow.kind in {'sale', 'redemption', 'exchange_out'}
                                              and flow.flow_date <= on for flow in flows):
            reason = 'past_without_exit'
        elif any(flow.flow_date > (terminal[0] if terminal else on) for flow in flows):
            reason = 'flow_after_valuation'
        converted = to_cashflows(flows, terminal)
        outflow_dates = [day for day, amount in converted if amount < 0]
        if reason is None and asset.cost_basis_kind == 'purchase':
            if not outflow_dates or (max(day for day, _ in converted) - min(outflow_dates)).days < 365:
                reason = 'purchase_span_under_365_days'
        if reason is None and xirr(converted) is None:
            reason = 'xirr_unavailable'
        if reason is not None:
            excluded.append(ExcludedAsset(asset.id, reason))
            continue
        fraction = share_pct / Decimal('100')
        combined.extend((day, amount * fraction) for day, amount in converted)
    return FamilyXirrResult(xirr(combined) if combined else None, tuple(excluded))
