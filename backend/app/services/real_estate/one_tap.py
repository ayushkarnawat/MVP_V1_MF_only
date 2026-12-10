"""A one-tap check compares the city estimate with the last person-entered value."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetValuation, PropertyDetail
from app.services.assets.valuations import ValuationIn, append, latest
from app.services.real_estate.index_estimate import estimate_if_enabled
from app.services.real_estate.value_feed import _geo


class Check(BaseModel):
    model_config = ConfigDict(frozen=True)

    disclaimer: str = 'Not a valuation; not for tax, loan, legal or sale purposes'

    typed_value: Decimal | None = None
    typed_on: date | None = None
    estimate_value: Decimal | None = None
    difference_pct: Decimal | None = None
    quarter_label: str | None = None
    last_confirmed_on: date | None = None
    lower_confidence: bool = False
    revised: bool = False


def _typed(db: Session, asset: Asset, on: date) -> AssetValuation | None:
    return db.scalar(select(AssetValuation).where(AssetValuation.asset_id == asset.id,
        AssetValuation.as_of <= on, AssetValuation.source != 'index_estimate_accepted')
        .order_by(AssetValuation.as_of.desc(), AssetValuation.created_at.desc(), AssetValuation.id.desc()).limit(1))


def check(db: Session, asset: Asset, on: date) -> Check:
    anchor = _typed(db, asset, on)
    confirmed = latest(db, asset.id, on)
    if anchor is None:
        return Check(last_confirmed_on=confirmed.as_of if confirmed else None)
    detail = db.get(PropertyDetail, asset.id)
    geo = _geo(db, detail) if detail else None
    estimate = (estimate_if_enabled(db, geo_code=geo, anchor_value=anchor.value,
        anchor_date=anchor.as_of, on=on) if geo and asset.entry_precision != 'rough'
        and (detail.group or '').lower() not in {'agricultural', 'agricultural_land'}
        and (detail.type or '').lower() not in {'agricultural', 'agricultural_land'} else None)
    return Check(typed_value=anchor.value, typed_on=anchor.as_of,
        estimate_value=estimate.value if estimate else None,
        difference_pct=(estimate.value / anchor.value - 1) * 100 if estimate and anchor.value else None,
        quarter_label=estimate.quarter_label if estimate else None,
        last_confirmed_on=confirmed.as_of if confirmed else None,
        lower_confidence=estimate.lower_confidence if estimate else False,
        revised=estimate.revised if estimate else False)


def keep(db: Session, asset: Asset, on: date) -> AssetValuation:
    anchor = _typed(db, asset, on)
    if anchor is None:
        raise ValueError('No typed value to keep')
    return append(db, asset.id, ValuationIn(as_of=on, value=anchor.value, source=anchor.source, note=anchor.note))


def use_estimate(db: Session, asset: Asset, on: date) -> AssetValuation:
    result = check(db, asset, on)
    if result.estimate_value is None:
        raise ValueError('No covered index estimate is available')
    return append(db, asset.id, ValuationIn(as_of=on, value=result.estimate_value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),  # stored to paise
        source='index_estimate_accepted', note=result.quarter_label))
