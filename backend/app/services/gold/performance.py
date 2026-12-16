"""Family performance excludes rough, unknown and gift cost bases on both sides."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID

from app.services.analytics.xirr import xirr
from app.models.assets import AssetCashFlow
from app.services.assets.lots import Lot, fifo_consume
from app.services.assets.xirr_adapter import to_cashflows
from app.services.gold.cost_basis import visibility
from app.services.gold.fine_grams import GoldHolding
from app.services.gold.valuation import view

ZERO = Decimal('0')


@dataclass(frozen=True)
class Performance:
    total_value: Decimal
    performance_value: Decimal
    invested: Decimal
    gain: Decimal
    return_pct: Decimal | None
    xirr: Decimal | None
    excluded_count: int
    excluded_value: Decimal
    footnote: str | None
    stale_holdings: tuple[UUID, ...] = ()
    xirr_hint: Literal['needs_year'] | None = None


def exclusion_footnote(count: int, value: Decimal) -> str | None:
    if not count:
        return None
    # Display rounding only; calculations retain the original Decimal amounts.
    lakh = (value / Decimal('100000')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    amount = format(lakh, 'f').rstrip('0').rstrip('.')
    noun = 'holding' if count == 1 else 'holdings'
    return f'Returns exclude {count} {noun} without a cost (₹{amount} L)'


def _performance(holdings: Sequence[GoldHolding], on: date, *, include_gifts: bool) -> Performance:
    total = eligible_value = invested = receipts = excluded_value = ZERO
    excluded_count = 0
    combined: list[tuple[date, Decimal]] = []
    stale: list[UUID] = []
    needs_year = False
    for holding in holdings:
        if holding.acquired_on is not None and holding.acquired_on > on:
            continue
        current = view(holding, holding.quote, on) if holding.status == 'active' else None
        amount = current.value if current is not None else ZERO
        total += amount
        if current is not None and current.status == 'stale':
            stale.append(holding.id)
        visible = visibility(holding.cost_basis_kind, holding.entry_precision)
        eligible = visible.show_return and (include_gifts or holding.cost_basis_kind != 'gift_or_inheritance')
        if not eligible:
            excluded_count += 1
            excluded_value += amount
            continue
        eligible_value += amount
        flows = [flow for flow in holding.flows if flow.flow_date <= on]
        terminal = (on, amount) if current is not None else None
        converted = to_cashflows(flows, terminal)
        cash = to_cashflows(flows, None)
        invested += sum((-value for _, value in cash if value < 0), ZERO)
        receipts += sum((value for _, value in cash if value > 0), ZERO)
        outflow_dates = [day for day, value in cash if value < 0]
        end = on if current is not None else max((day for day, _ in cash), default=on)
        # Paid and estimated costs use the same minimum history.
        if holding.cost_basis_kind in {'purchase', 'estimated_from_rate'} and (
                not outflow_dates or (end - min(outflow_dates)).days < 365):
            needs_year = True
            continue
        if holding.status == 'past' and not any(flow.kind in {'sale', 'redemption', 'exchange_out'}
                                                 for flow in flows):
            continue
        combined.extend(converted)
    gain = eligible_value + receipts - invested
    return Performance(total, eligible_value, invested, gain,
                       gain / invested * 100 if invested else None,
                       xirr(combined) if combined else None, excluded_count, excluded_value,
                       exclusion_footnote(excluded_count, excluded_value), tuple(stale),
                       'needs_year' if needs_year and not combined else None)


def family_performance(holdings: Sequence[GoldHolding], on: date) -> Performance:
    return _performance(holdings, on, include_gifts=False)


def holding_performance(holding: GoldHolding, on: date) -> Performance:
    """Gift rows use the same receipt flow, labelled since received by visibility()."""
    return _performance([holding], on, include_gifts=True)


def cost_totals(flows: Sequence[AssetCashFlow]) -> tuple[Decimal, Decimal]:
    """Remaining FIFO cost and realised price gain; call only for visible costs."""
    lots: list[Lot] = []
    costs: dict[UUID, Decimal] = {}
    realised = ZERO
    for flow in sorted(flows, key=lambda f: (
            f.flow_date, f.kind not in {'purchase', 'exchange_in'}, f.id)):
        charges = flow.charges or ZERO
        if flow.kind in {'purchase', 'exchange_in'}:
            if flow.quantity is None or flow.quantity <= 0:
                raise ValueError('Purchase quantity is required for FIFO cost')
            lots.append(Lot(flow.id, flow.flow_date, flow.quantity))
            costs[flow.id] = flow.amount + charges
        elif flow.kind in {'capital_cost', 'charge'}:
            quantity = sum((lot.quantity for lot in lots), ZERO)
            if quantity:
                for lot in lots:
                    costs[lot.id] += (flow.amount + charges) * lot.quantity / quantity
        elif flow.kind in {'sale', 'redemption', 'exchange_out'}:
            if flow.quantity is None or flow.quantity <= 0:
                raise ValueError('Disposal quantity is required for FIFO cost')
            uses = {use.lot_id: use.quantity for use in fifo_consume(lots, flow.quantity)}
            basis = ZERO
            remaining = []
            for lot in lots:
                used = uses.get(lot.id, ZERO)
                allocated = costs[lot.id] * used / lot.quantity
                basis += allocated
                costs[lot.id] -= allocated
                if used < lot.quantity:
                    remaining.append(Lot(lot.id, lot.purchased_on, lot.quantity - used))
            lots = remaining
            realised += flow.amount - charges - basis
    return sum(costs.values(), ZERO), realised
