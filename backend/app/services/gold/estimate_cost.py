"""Cost estimate service; H-G5 wires GET /gold/estimate-cost to estimate()."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, GoldDetail
from app.models.metals import MetalRate, MetalRateAnchor
from app.services.assets.cash_flows import add_flow
from app.services.gold.cost_basis import purchase_flow
from app.services.settings import get_setting


@dataclass(frozen=True)
class CostEstimate:
    rate_per_g: Decimal
    making_pct: Decimal
    amount: Decimal
    label: str
    source_label: str


def estimate(db: Session, *, fine_grams: Decimal, form: str, on: date, precision: str) -> CostEstimate:
    if not isinstance(fine_grams, Decimal) or not fine_grams.is_finite() or fine_grams <= 0:
        raise ValueError('Fine grams must be a positive Decimal')
    if precision not in {'day', 'month', 'year'} or form not in {'jewellery', 'coin', 'bar'}:
        raise ValueError('Unsupported precision or form')
    if on.year < 2007:
        anchor = db.scalar(select(MetalRateAnchor).where(MetalRateAnchor.metal == 'gold',
            MetalRateAnchor.kind == 'rbi_statistics', MetalRateAnchor.window_start <= on,
            MetalRateAnchor.window_end >= on).order_by(MetalRateAnchor.anchor_date.desc()).limit(1))
        if anchor is None:
            raise ValueError('No RBI annual rate for this date')
        rate, label, source = anchor.price_per_g_999, 'annual average', 'RBI'
    else:
        start = date(on.year, on.month if precision != 'year' else 1, on.day if precision == 'day' else 1)
        end = (date(on.year + 1, 1, 1) if precision == 'year' or (precision == 'month' and on.month == 12)
               else date(on.year, on.month + 1, 1) if precision == 'month' else on)
        query = select(MetalRate.price_per_g).where(MetalRate.metal == 'gold',
            MetalRate.purity_code == '24k', MetalRate.method == 'etf_nav_derived', MetalRate.rate_date >= start)
        query = query.where(MetalRate.rate_date <= end) if precision == 'day' else query.where(MetalRate.rate_date < end)
        prices = list(db.scalars(query))
        if not prices:
            raise ValueError('No gold rate for this period')
        rate = sum(prices, Decimal('0')) / len(prices)
        label = {'day': 'daily rate', 'month': 'monthly average', 'year': 'annual average'}[precision]
        source = 'Unifolio gold rate'
    making = Decimal(get_setting(db, 'gold.making_pct.' + form, {'jewellery': 12, 'coin': 3, 'bar': 1}[form], on=on))
    if not making.is_finite() or making < 0:
        raise ValueError('Invalid making percentage')
    return CostEstimate(rate, making, fine_grams * rate * (1 + making / 100), label, source)


def save(db: Session, asset_id: UUID) -> AssetCashFlow:
    """Persist only to the spine's paise precision; preview keeps full precision."""
    with db.begin_nested():
        asset = db.scalar(select(Asset).where(Asset.id == asset_id).with_for_update())
        detail = db.get(GoldDetail, asset_id)
        if asset is None or detail is None or asset.entry_precision != 'exact' or asset.acquired_on is None:
            raise ValueError('A dated exact gold holding is required')
        if asset.cost_basis_kind not in {'unknown', 'estimated_from_rate'}:
            raise ValueError('Only unknown or estimated cost can be estimated')
        if db.scalar(select(AssetCashFlow.id).where(AssetCashFlow.asset_id == asset_id,
                AssetCashFlow.kind.in_(['purchase', 'exchange_in']))) is not None:
            raise ValueError('A purchase cost already exists')
        result = estimate(db, fine_grams=detail.fine_weight_g, form=detail.form,
                          on=asset.acquired_on, precision=asset.acquired_on_precision)
        row = add_flow(db, asset_id, purchase_flow(kind='estimated_from_rate', on=asset.acquired_on,
            quantity=detail.gross_weight_g, amount=result.amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)))
        row.note = result.source_label + ' · ' + result.label
        asset.cost_basis_kind = 'estimated_from_rate'
        db.flush()
    return row
