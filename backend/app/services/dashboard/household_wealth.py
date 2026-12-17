"""Shared net wealth contract over the existing Home allocation reader."""
import asyncio
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from typing import TypeVar
from uuid import UUID

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.qa_fixes import ContractBWealth, MarketChange, WealthClass
from app.models.assets import Asset, AssetOwner
from app.services.assets.flag_gate import enabled_classes
from app.services.assets.valuations import today_ist
from app.services.home.allocation import Allocation, load_allocation
from app.services.home.context import HomeInputs, ScopeContext, load_home_inputs
from app.services.real_estate.cost import total_invested
from app.services.real_estate.value_feed import gross_value

ZERO = Decimal('0')
T = TypeVar('T')


class HouseholdWealth(ContractBWealth):
    property_invested: Decimal | None = Field(default=None, exclude=True)
    property_gain: Decimal | None = Field(default=None, exclude=True)


def rounded_shares(values: dict[str, Decimal]) -> dict[str, Decimal]:
    shares = dict.fromkeys(values, Decimal('0.0'))
    positive = {key: max(value, ZERO) for key, value in values.items()}
    total = sum(positive.values(), ZERO)
    if not total or sum(values.values(), ZERO) <= 0:
        return shares
    quotas = {key: value * 1000 / total for key, value in positive.items()}
    tenths = {key: quota.to_integral_value(rounding=ROUND_DOWN) for key, quota in quotas.items()}
    remaining = 1000 - int(sum(tenths.values(), ZERO))
    for key in sorted(values, key=lambda key: quotas[key] - tenths[key], reverse=True)[:remaining]:
        tenths[key] += 1
    return {key: (value / 10).quantize(Decimal('0.1')) for key, value in tenths.items()}


def _property_totals(db: Session, user_id: UUID, ctx: ScopeContext, on: date
                     ) -> tuple[Decimal | None, Decimal | None]:
    rows = db.execute(select(Asset, AssetOwner.share_pct).join(AssetOwner).where(
        Asset.user_id == user_id, Asset.asset_class == 'real_estate', Asset.status == 'active',
        AssetOwner.household_member_id.in_(ctx.member_ids),
        Asset.acquired_on.is_(None) | (Asset.acquired_on <= on))).all()
    if not rows:
        return None, None
    invested, gain = ZERO, ZERO
    missing_value = False
    for asset, share in rows:
        fraction = share / 100
        cost = total_invested(db, asset, on)
        invested += cost * fraction
        value = gross_value(db, asset, on)
        if value is None:
            missing_value = True
        else:
            gain += (value - cost) * fraction
    return invested, None if missing_value else gain


def run_coro_sync(coro: Coroutine[None, None, T]) -> T:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coro).result()


def wealth_amounts(allocation: Allocation) -> dict[str, Decimal]:
    values = {row.key: row.value or ZERO for row in allocation.classes if row.status == 'live'}
    gold = values.get('gold', ZERO) - allocation.by_source.get('gold', {}).get('gold_inside_other_funds', ZERO)
    property_funds = allocation.by_source.get('real_estate', {}).get('mutual_funds', ZERO)
    property_gross = values.get('real_estate', ZERO) - property_funds
    property_net = (allocation.real_estate_net if allocation.real_estate_net is not None
                    else values.get('real_estate', ZERO)) - property_funds
    return {
        'mutual_funds': allocation.total_value - gold - property_gross,
        'gold': gold,
        'real_estate_net': property_net,
    }


async def household_wealth(db: Session, user_id: UUID, ctx: ScopeContext, *,
                          on: date | None = None, allocation: Allocation | None = None,
                          inputs: HomeInputs | None = None) -> HouseholdWealth:
    on = on or today_ist()
    if allocation is None:
        allocation = await load_allocation(db, user_id, scope=ctx.scope,
            household_member_ids=ctx.member_ids,
            members=[(UUID(m.id), m.name) for m in ctx.members] if ctx.scope == 'aggregate' else [], on=on)
    if inputs is None:
        inputs = await load_home_inputs(db, ctx, on, nav_start=on - timedelta(days=15), view='fund')
    amounts = wealth_amounts(allocation)
    rupees = {key: int(value.quantize(Decimal('1'), rounding=ROUND_HALF_UP)) for key, value in amounts.items()}
    total = sum(rupees.values())
    shares = rounded_shares({key: Decimal(value) for key, value in rupees.items()})
    enabled = enabled_classes(db, user_id)
    invested, gain = _property_totals(db, user_id, ctx, on) if 'real_estate' in enabled else (None, None)
    return HouseholdWealth(property_invested=invested, property_gain=gain, total_rupees=total, classes=[WealthClass(
        key=key, value_rupees=value,
        share_pct=shares[key],
        tracked=key == 'mutual_funds' or value != 0 or ('real_estate' if key == 'real_estate_net' else key) in enabled,
    ) for key, value in rupees.items()], untracked=['direct_stocks', 'fds_bonds', 'us_stocks'],
        market_change=MarketChange(
            amount_rupees=int(inputs.movers.net_change.quantize(Decimal('1'), rounding=ROUND_HALF_UP)),
            pct=(inputs.movers.net_pct or ZERO).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            basis='market_priced_assets'))
