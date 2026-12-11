"""Read-time MF and module totals; donuts use gross, tracked wealth uses net."""
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability, AssetOwner, PropertyDetail
from app.models.user import HouseholdMember
from app.core.decimal_utils import quantize_amount
from app.services.gold import valuation
from app.services.gold.holdings_reader import load_holdings, not_mf_covered
from app.services.networth.classify import class_of
from app.services.real_estate import loans, ownership, value_feed

if TYPE_CHECKING:
    from app.services.home.allocation import Allocation

ZERO = Decimal('0')


class ClassTotal(BaseModel):
    gross_value: Decimal = ZERO
    liability_value: Decimal = ZERO
    net_value: Decimal = ZERO
    allocation_share: Decimal = ZERO
    share_of_tracked_wealth: Decimal = ZERO


class NetWorth(BaseModel):
    classes: dict[str, ClassTotal]
    tracked_wealth: Decimal
    by_source: dict[str, dict[str, Decimal]]
    footnotes: list[str]
    rough_entry_count: int = 0
    performance_value: Decimal = ZERO
    performance_excluded_value: Decimal = ZERO
    member_values: dict[UUID, Decimal] = Field(default_factory=dict)
    has_assets: bool = False


async def compute_networth(db: Session, member_ids: Sequence[UUID], on: date, *,
                           user_id: UUID, _mf_allocation: 'Allocation | None' = None,
                           trusted_members: bool = False) -> NetWorth:
    from app.services.home.allocation import _load_mf_allocation, bucket_class
    from app.services.home.movers import spread_cents

    allowed = list(dict.fromkeys(member_ids)) if trusted_members else list(db.scalars(select(HouseholdMember.id).where(
        HouseholdMember.user_id == user_id, HouseholdMember.id.in_(set(member_ids))).order_by(HouseholdMember.id)))
    classes = {key: ClassTotal() for key in ('gold', 'real_estate')}
    by_source: dict[str, dict[str, Decimal]] = {key: {} for key in classes}
    footnotes: set[str] = set()
    member_values = dict.fromkeys(allowed, ZERO)
    if not allowed:
        return NetWorth(classes=classes, tracked_wealth=ZERO, by_source=by_source, footnotes=[])
    if _mf_allocation is None or set(allowed) != set(member_ids):
        mf = await _load_mf_allocation(db, user_id,
            scope='member' if len(allowed) == 1 else 'aggregate', household_member_ids=allowed,
            members=[(m.id, m.name) for m in db.scalars(select(HouseholdMember).where(HouseholdMember.id.in_(allowed)))])
    else:
        mf = _mf_allocation
    mf_values = {r.key: r.value or ZERO for r in mf.classes if r.status == 'live'}
    for key, amount in mf_values.items():
        if amount:
            classes[key] = ClassTotal(gross_value=amount, net_value=amount)
            by_source[key] = {'mutual_funds': amount}
    gold_row = next((r for r in mf.classes if r.key == 'gold'), None)
    gold = mf_values.get('gold', ZERO)
    # Stored per-fund exposure is the only read-time source; never replay FIFO.
    direct_gold = sum((f.value for f in gold_row.funds
                       if bucket_class('', f.name) == 'gold'), ZERO) if gold_row else ZERO
    if mf.source == 'dashboard_buckets' and gold_row and not gold_row.funds:
        direct_gold = gold
    direct_gold = min(max(quantize_amount(direct_gold), ZERO), gold)
    if gold:
        by_source['gold'] = {'mf_folios': direct_gold, 'gold_inside_other_funds': gold - direct_gold}
    if mf.members is not None:
        for member in mf.members:
            if member.member_id in member_values:
                member_values[member.member_id] += member.value
    elif len(allowed) == 1:
        member_values[allowed[0]] += mf.total_value
    performance = mf.total_value
    excluded = ZERO
    rough_count = 0
    from app.services.assets.flag_gate import enabled_classes
    switched_on = enabled_classes(db, user_id)  # flag-off account: no tracked assets, MF-only Home as before
    selected_assets = select(AssetOwner.asset_id).where(AssetOwner.household_member_id.in_(allowed))
    asset_filter = (
        Asset.user_id == user_id, Asset.id.in_(selected_assets), Asset.asset_class.in_(switched_on), Asset.status == 'active',
        or_(Asset.acquired_on.is_(None), Asset.acquired_on <= on),
        ~((Asset.asset_class == 'gold') & (Asset.source == 'mf_link')),
        not_mf_covered(allowed))
    has_assets = db.scalar(select(Asset.id).where(*asset_filter).limit(1)) is not None
    if not has_assets:
        gross_total = sum(mf_values.values(), ZERO)
        for total in classes.values():
            total.allocation_share = total.gross_value / gross_total if gross_total else ZERO
            total.share_of_tracked_wealth = total.allocation_share
        return NetWorth(classes=classes, tracked_wealth=mf.total_value, by_source=by_source,
            footnotes=[], member_values=member_values, performance_value=mf.total_value)
    assets = list(db.scalars(select(Asset).where(*asset_filter)))
    gold_holdings = {h.id: h for h in load_holdings(db, user_id, allowed, on)} if any(
        a.asset_class == 'gold' for a in assets) else {}
    for asset in assets:
        if asset.entry_precision == 'rough':
            rough_count += 1
        owned = ownership.load(db, asset)
        shares = {m: sum((o.share_pct for o in owned.owners if o.household_member_id == m), ZERO)
                  for m in allowed}
        fraction = sum(shares.values(), ZERO) / 100
        if asset.asset_class == 'gold':
            holding = gold_holdings.get(asset.id)
            gross = valuation.value(holding, holding.quote, on) if holding is not None else None
        else:
            value = value_feed.gross_value(db, asset, on)
            gross = value * fraction if value is not None else None
        if gross is None:
            footnotes.add('missing_valuations')
            continue
        gross = quantize_amount(gross)
        debt = ZERO
        for loan in db.scalars(select(AssetLiability).where(
            AssetLiability.asset_id == asset.id,
            or_(AssetLiability.start_date.is_(None), AssetLiability.start_date <= on),
            or_(AssetLiability.closed_on.is_(None), AssetLiability.closed_on > on))):
            balance, _, _ = loans.current_balance(db, loan, on)
            if balance is None:
                footnotes.add('missing_loan_balance')
                continue
            debt += quantize_amount(balance * ownership.selected_loan_share(owned,
                ownership.LoanOwnership(loan.borrower_share_pct), allowed))
        key = class_of(asset)
        total = classes.setdefault(key, ClassTotal())
        total.gross_value += gross
        total.liability_value += debt
        total.net_value += gross - debt
        sources = by_source.setdefault(key, {})
        sources[asset.source] = sources.get(asset.source, ZERO) + gross - debt
        for member, amount in spread_cents(gross, shares).items():
            member_values[member] += amount
        detail = db.get(PropertyDetail, asset.id) if key == 'real_estate' else None
        eligible = (asset.entry_precision == 'exact' and asset.cost_basis_kind in {'purchase', 'estimated_from_rate'}
                    and (detail is None or detail.possession_status != 'under_construction'))
        if eligible:
            performance += gross
        else:
            excluded += gross
    if rough_count:
        footnotes.add('rough_entries')
        footnotes.add(f'includes {rough_count} rough ' + ('entry' if rough_count == 1 else 'entries'))
    gross_total = sum((c.gross_value for c in classes.values()), ZERO)
    tracked = sum((c.net_value for c in classes.values()), ZERO)
    for total in classes.values():
        total.allocation_share = total.gross_value / gross_total if gross_total else ZERO
        total.share_of_tracked_wealth = total.allocation_share
    return NetWorth(classes=classes, tracked_wealth=tracked, by_source=by_source,
        footnotes=sorted(footnotes), rough_entry_count=rough_count, member_values=member_values, has_assets=True,
        performance_value=performance, performance_excluded_value=excluded)
