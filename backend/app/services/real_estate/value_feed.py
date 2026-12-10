"""Read a dated property value, optionally moving it with the covered city index."""
import calendar
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetValuation, PropertyDetail
from app.models.real_estate_ref import PinDirectory
from app.services.real_estate.index_estimate import estimate_if_enabled


class ValueView(BaseModel):
    model_config = ConfigDict(frozen=True)

    value: Decimal | None
    source_label: str | None
    as_of: date | None
    mode: Literal['fixed', 'follow_index']
    revised: bool = False
    lower_confidence: bool = False
    needs_worth_about_today: bool = False


def older_than_five_years(day: date, on: date) -> bool:
    anniversary = date(day.year + 5, day.month,
                       min(day.day, calendar.monthrange(day.year + 5, day.month)[1]))
    return on > anniversary


def latest_on(db: Session, asset: Asset, on: date) -> AssetValuation | None:
    return db.scalar(select(AssetValuation).where(AssetValuation.asset_id == asset.id,
        AssetValuation.as_of <= on).order_by(AssetValuation.as_of.desc(),
        AssetValuation.created_at.desc(), AssetValuation.id.desc()).limit(1))


def _geo(db: Session, detail: PropertyDetail) -> str | None:
    return db.scalar(select(PinDirectory.index_geo_code).where(
        PinDirectory.pin == detail.pin, PinDirectory.index_geo_code.is_not(None))
        .order_by(PinDirectory.office_name).limit(1))


def default_mode(db: Session, asset: Asset, detail: PropertyDetail, on: date) -> Literal['fixed', 'follow_index']:
    if asset.entry_precision == 'rough' or (detail.group or '').lower() != 'residential' or (detail.type or '').lower() not in {'flat', 'house'}:
        return 'fixed'
    geo = _geo(db, detail)
    if geo and estimate_if_enabled(db, geo_code=geo, anchor_value=Decimal(1), anchor_date=on, on=on):
        return 'follow_index'
    return 'fixed'


def set_default_mode(db: Session, asset: Asset, detail: PropertyDetail, on: date) -> str:
    detail.value_mode = ('fixed' if asset.entry_precision == 'rough' else
                         detail.value_mode or default_mode(db, asset, detail, on))
    return detail.value_mode


def current_value(db: Session, asset: Asset, on: date) -> ValueView:
    detail = db.get(PropertyDetail, asset.id)
    mode = ('fixed' if detail is None or asset.entry_precision == 'rough' else
            detail.value_mode or default_mode(db, asset, detail, on))
    anchor = latest_on(db, asset, on)
    if anchor is None:
        return ValueView(value=None, source_label=None, as_of=None, mode=mode)
    estimate = None
    if detail is not None and (mode == 'follow_index' or anchor.source == 'purchase'):
        geo = _geo(db, detail)
        if geo:
            estimate = estimate_if_enabled(db, geo_code=geo, anchor_value=anchor.value,
                                          anchor_date=anchor.as_of, on=on)
    old_purchase = anchor.source == 'purchase' and older_than_five_years(anchor.as_of, on)
    if estimate is not None and mode == 'follow_index':
        return ValueView(value=estimate.value, source_label=estimate.quarter_label, as_of=on,
                         mode=mode, revised=estimate.revised, lower_confidence=estimate.lower_confidence,
                         needs_worth_about_today=old_purchase)
    return ValueView(value=anchor.value, source_label=anchor.source, as_of=anchor.as_of, mode=mode,
                     needs_worth_about_today=(anchor.source == 'purchase' and (old_purchase or estimate is None)))


def gross_value(db: Session, asset: Asset, on: date) -> Decimal | None:
    """Property page and net worth share the construction and index rules."""
    from app.services.real_estate.cost import total_invested

    detail = db.get(PropertyDetail, asset.id)
    if detail is not None and detail.possession_status == 'under_construction':
        return total_invested(db, asset, on)
    return current_value(db, asset, on).value
