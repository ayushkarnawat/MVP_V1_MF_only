"""Shared net wealth contract over the existing Home allocation reader."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.qa_fixes import ContractBWealth, MarketChange, WealthClass
from app.services.assets.flag_gate import enabled_classes
from app.services.assets.valuations import today_ist
from app.services.home.allocation import Allocation, load_allocation
from app.services.home.context import HomeInputs, ScopeContext, load_home_inputs

ZERO = Decimal('0')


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
                          inputs: HomeInputs | None = None) -> ContractBWealth:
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
    enabled = enabled_classes(db, user_id)
    return ContractBWealth(total_rupees=total, classes=[WealthClass(
        key=key, value_rupees=value,
        share_pct=(Decimal(value) * 100 / Decimal(total)).quantize(
            Decimal('0.1'), rounding=ROUND_HALF_UP) if total else ZERO,
        tracked=key == 'mutual_funds' or value != 0 or ('real_estate' if key == 'real_estate_net' else key) in enabled,
    ) for key, value in rupees.items()], untracked=['direct_stocks', 'fds_bonds', 'us_stocks'],
        market_change=MarketChange(
            amount_rupees=int(inputs.movers.net_change.quantize(Decimal('1'), rounding=ROUND_HALF_UP)),
            pct=(inputs.movers.net_pct or ZERO).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            basis='market_priced_assets'))
