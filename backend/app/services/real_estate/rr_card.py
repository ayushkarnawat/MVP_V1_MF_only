"""Stamp-duty references stay separate from accepted property valuations."""
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import AssetValuation, PropertyDetail, PropertyReferenceValue
from app.models.real_estate_ref import RrRate
from app.services.assets.valuations import ValuationIn, append
from app.services.real_estate.units import FACTORS, from_sqft

LABEL = 'Reference rate for stamp duty, not market value'
PORTALS = {'MH': 'https://igrmaharashtra.gov.in/Home/asr_about', 'DL': 'https://revenue.delhi.gov.in/'}


def _positive(value: Decimal) -> None:
    if not isinstance(value, Decimal):
        raise TypeError('Use Decimal values')
    if not value.is_finite() or value <= 0:
        raise ValueError('Use positive finite values')


def reference_value(*, rate_per_sqm: Decimal, carpet_sqft: Decimal,
                    built_up_factor: Decimal = Decimal(1)) -> Decimal:
    for value in (rate_per_sqm, carpet_sqft, built_up_factor):
        _positive(value)
    return rate_per_sqm * from_sqft(carpet_sqft * built_up_factor, 'sqm')


class ReferenceCard(BaseModel):
    model_config = ConfigDict(frozen=True)

    label: str = LABEL
    disclaimer: str = 'Not a valuation; not for tax, loan, legal or sale purposes'
    rate: Decimal | None = None
    unit: str | None = None
    area_basis: str | None = None
    reference_value: Decimal | None = None
    difference_pct: Decimal | None = None
    source_url: str | None = None
    source_note: str | None = None
    zone_ref: UUID | None = None


def zone_picker(db: Session, *, pin: str | None = None,
                zone_hints: Mapping[str, Sequence[str]] | None = None) -> list[str]:
    # The present PIN directory has no zone hint column. Callers may supply verified hints.
    hints = zone_hints.get(pin, ()) if zone_hints and pin else ()
    narrowed = sorted(set(hints) & set('ABCDEFGH'))
    return narrowed or list('ABCDEFGH')


def difference_pct(current_value: Decimal | None, value: Decimal | None) -> Decimal | None:
    # A zero or missing current value has no meaningful difference (not -100%).
    return (current_value / value - 1) * 100 if value and current_value is not None and current_value > 0 else None


def typed_value(*, rate: Decimal, unit: str, area_sqft: Decimal,
                area_basis: str, reference_basis: str) -> Decimal | None:
    _positive(rate)
    _positive(area_sqft)
    if area_basis == reference_basis:
        return rate * from_sqft(area_sqft, unit)
    if area_basis == 'carpet' and reference_basis == 'built_up':
        return reference_value(rate_per_sqm=rate * FACTORS['sqm'] / FACTORS[unit],
            carpet_sqft=area_sqft, built_up_factor=Decimal('1.2'))
    return None


def card(db: Session, *, state_code: str, zone_code: str | None = None,
         property_kind: str = 'residential', fy: str = '2026-27',
         area_sqft: Decimal | None = None, area_basis: str | None = None,
         current_value: Decimal | None = None) -> ReferenceCard:
    portal = PORTALS.get(state_code)
    if state_code != 'DL' or zone_code is None:
        return ReferenceCard(source_url=portal)
    row = db.scalar(select(RrRate).where(RrRate.state_code == 'DL', RrRate.fy == fy,
        RrRate.zone_code == zone_code, RrRate.property_kind == property_kind,
        RrRate.district == 'Delhi'))
    if row is None:
        return ReferenceCard(source_url=portal)
    value = None
    if area_sqft is not None and area_basis == row.area_basis:
        _positive(area_sqft)
        value = typed_value(rate=row.rate, unit=row.unit, area_sqft=area_sqft,
            area_basis=area_basis, reference_basis=row.area_basis)
    if current_value is not None:
        _positive(current_value)
    return ReferenceCard(rate=row.rate, unit=row.unit, area_basis=row.area_basis,
        reference_value=value, difference_pct=difference_pct(current_value, value),
        source_url=row.source_url, source_note=row.source_note, zone_ref=row.id)


def save_typed_rate(db: Session, asset_id: UUID, *, rate: Decimal, unit: str,
                    area_basis: str, year: int, zone_label: str | None = None,
                    source_label: str | None = None, update_current: bool = False) -> PropertyReferenceValue:
    _positive(rate)
    if db.get(PropertyDetail, asset_id) is None:
        raise ValueError('Property not found')
    if unit not in FACTORS or area_basis not in {'carpet', 'built_up', 'super_built_up', 'plot'} or not 1900 <= year <= 9999:
        raise ValueError('Use a supported unit, area basis and year')
    # update_current keeps ONE current typed rate: it overwrites the latest row (no rate history by design).
    row = (db.scalar(select(PropertyReferenceValue).where(PropertyReferenceValue.asset_id == asset_id)
        .order_by(PropertyReferenceValue.year.desc(), PropertyReferenceValue.id.desc()).limit(1))
        if update_current else None)
    if row is None:
        row = PropertyReferenceValue(asset_id=asset_id)
        db.add(row)
    row.rate, row.unit, row.area_basis = rate, unit, area_basis
    row.year, row.zone_label, row.source_label = year, zone_label, source_label
    db.flush()
    return row


def use_as_current_value(db: Session, asset_id: UUID, *, value: Decimal, on: date):
    _positive(value)
    if db.get(PropertyDetail, asset_id) is None:
        raise ValueError('Property not found')
    # Re-posting the same value on the same day is a no-op, not a duplicate valuation.
    existing = db.scalar(select(AssetValuation).where(AssetValuation.asset_id == asset_id,
        AssetValuation.as_of == on, AssetValuation.value == value, AssetValuation.source == 'ready_reckoner').limit(1))
    if existing is not None:
        return existing
    return append(db, asset_id, ValuationIn(as_of=on, value=value, source='ready_reckoner', note=LABEL))
