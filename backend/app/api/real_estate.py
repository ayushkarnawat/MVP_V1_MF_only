from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_asset_user
from app.services.real_estate.stamp_duty import AreaKind, BuyerKind, PropertyKind, StampDutyEstimate, estimate

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator, model_validator
from sqlalchemy import select

from app.models.assets import (Asset, AssetCashFlow, AssetLiability, AssetOwner,
    AssetValuation, LiabilityBalance, PropertyDetail, PropertyRecurringItem)
from app.models.real_estate_ref import PinDirectory
from app.services.assets.cash_flows import Money, Quantity, FlowIn, add_flow
from app.services.assets.liabilities import latest_balance
from app.services.assets.owners import OwnerShare, set_owners
from app.services.assets.valuations import ValuationIn, append, today_ist
from app.services.fund_page.scope import resolve_scope
from app.services.real_estate import appreciation, cost, duplicates, ownership, value_feed
from app.services.real_estate.index_estimate import estimate_if_enabled
from app.services.real_estate.rent import RecurringItem, monthly_amount


router = APIRouter()


@router.get("/real-estate/stamp-duty", response_model=StampDutyEstimate | None)
def stamp_duty_estimate(
    state_code: Annotated[str, Query(pattern=r"^[A-Z]{2}$")],
    property_kind: PropertyKind,
    area_kind: AreaKind,
    buyer_kind: BuyerKind,
    price: Annotated[Decimal, Query(ge=0, allow_inf_nan=False)],
    rr_value: Annotated[Decimal | None, Query(ge=0, allow_inf_nan=False)] = None,
    on: date | None = None,
    user: User = Depends(get_asset_user),
    db: Session = Depends(get_db),
) -> StampDutyEstimate | None:
    return estimate(db, state_code=state_code, property_kind=property_kind, area_kind=area_kind,
                    buyer_kind=buyer_kind, price=price, rr_value=rr_value,
                    on=on if on is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date())



def _decimal_string(value: Decimal) -> str:
    text = format(value, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


Number = Annotated[Decimal, PlainSerializer(_decimal_string, return_type=str, when_used='json')]
PropertyType = Literal['flat', 'house', 'plot', 'office', 'shop', 'commercial_other',
                       'agricultural', 'non_agricultural', 'land_other', 'residential_other']


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid')


class OwnerIn(Contract):
    member_id: UUID | None = None
    external_label: str | None = None
    share_pct: Annotated[Quantity, Field(le=100)]


class PropertyIn(Contract):
    type: PropertyType
    pin: Annotated[str, Field(pattern=r'^[1-9][0-9]{5}$')]
    purchase_price: Annotated[Money, Field(gt=0)]
    purchase_month: date
    member_id: UUID | None = None
    name: Annotated[str | None, Field(min_length=1, max_length=200)] = None
    locality: Annotated[str | None, Field(max_length=200)] = None
    owners: list[OwnerIn] | None = None
    worth_about_today: Money | None = None
    value_mode: Literal['fixed', 'follow_index'] | None = None
    occupancy: Literal['self_occupied', 'rented', 'vacant'] = 'self_occupied'
    possession_status: Literal['ready', 'under_construction'] = 'ready'

    @field_validator('purchase_month', mode='before')
    @classmethod
    def month(cls, value):
        if isinstance(value, str) and len(value) == 7:
            return value + '-01'
        return value


class PropertyPatch(Contract):
    name: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    locality: Annotated[str, Field(max_length=200)] | None = None
    occupancy: Literal['self_occupied', 'rented', 'vacant'] | None = None
    possession_status: Literal['ready', 'under_construction'] | None = None
    value_mode: Literal['fixed', 'follow_index'] | None = None
    owners: list[OwnerIn] | None = None

    @model_validator(mode='after')
    def no_null_changes(self):
        if any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError('Updated fields cannot be null')
        return self


class PropertyValueIn(Contract):
    value: Money
    as_of: date
    source: Literal['purchase', 'self', 'broker', 'valuation_report', 'ready_reckoner',
                    'index_estimate_accepted', 'rate_per_sqft', 'manual_override']
    note: Annotated[str | None, Field(max_length=2000)] = None


class EstimateView(Contract):
    value: Number
    source_label: str
    as_of: date
    revised: bool = False
    lower_confidence: bool = False
    residential_index_guide: bool = False
    disclaimer: str = 'Not a valuation; not for tax, loan, legal or sale purposes'


class EstimateResponse(Contract):
    estimate: EstimateView | None = None


class PropertyView(Contract):
    id: UUID
    name: str
    group: str | None = None
    type: str | None = None
    pin: str | None = None
    locality: str | None = None
    occupancy: str | None = None
    possession_status: str | None = None
    value_mode: Literal['fixed', 'follow_index'] = 'fixed'
    share_pct: Number
    current_value: Number | None = None
    invested: Number
    loans: Number | None = None
    net_value: Number | None = None
    annual_rent: Number
    appreciation_pct: Number | None = None
    source_label: str | None = None
    as_of: date | None = None
    revised: bool = False
    lower_confidence: bool = False
    needs_worth_about_today: bool = False
    performance_eligible: bool = False


class Tiles(Contract):
    current_value: Number | None = None
    invested: Number = Decimal(0)
    loans: Number | None = None
    net_value: Number | None = None
    annual_rent: Number = Decimal(0)
    appreciation_pct: Number | None = None
    excluded_count: int = 0
    excluded_value: Number = Decimal(0)


class Dashboard(Contract):
    as_of: date
    scope: str
    tiles: Tiles
    properties: list[PropertyView] = Field(default_factory=list)


class ValuationView(Contract):
    value: Number
    as_of: date
    source: str
    note: str | None = None


class ReadyReckonerReference(Contract):
    rr_source: Literal['placeholder']
    value: Number
    difference_percent: Number
    label: str = 'Reference rate for stamp duty, not market value'


class PropertyResponse(Contract):
    property: PropertyView
    valuations: list[ValuationView] = Field(default_factory=list)
    estimate_preview: EstimateView | None = None
    possible_duplicate_of: list[UUID] = Field(default_factory=list)
    ready_reckoner: ReadyReckonerReference | None = None


class GrowthPoint(Contract):
    date: date
    gross_value: Number | None = None
    net_value: Number | None = None
    invested: Number
    estimated: bool = False


class GrowthResponse(Contract):
    property_id: UUID
    points: list[GrowthPoint] = Field(default_factory=list)


def _asset(db: Session, user_id: UUID, asset_id: UUID) -> Asset:
    asset = db.scalar(select(Asset).where(Asset.id == asset_id, Asset.user_id == user_id,
                                        Asset.asset_class == 'real_estate'))
    if asset is None:
        raise HTTPException(404, 'Property not found')
    return asset


def _member_ids(db: Session, user_id: UUID) -> list[UUID]:
    return list(db.scalars(select(HouseholdMember.id).where(
        HouseholdMember.user_id == user_id).order_by(HouseholdMember.is_head.desc(), HouseholdMember.id)))


def _estimate(db: Session, pin: str | None, type_: str | None,
              anchor_value: Decimal, anchor_date: date, on: date) -> EstimateView | None:
    if type_ not in {'flat', 'house', 'plot', 'office', 'shop', 'commercial_other', 'non_agricultural'}:
        return None
    geo = db.scalar(select(PinDirectory.index_geo_code).where(PinDirectory.pin == pin,
        PinDirectory.index_geo_code.is_not(None)).order_by(PinDirectory.office_name).limit(1))
    result = estimate_if_enabled(db, geo_code=geo, anchor_value=anchor_value,
                                 anchor_date=anchor_date, on=on) if geo else None
    if result is None:
        return None
    return EstimateView(value=result.value, source_label=result.quarter_label, as_of=on,
        revised=result.revised, lower_confidence=result.lower_confidence,
        residential_index_guide=type_ not in {'flat', 'house'})


def property_view(db: Session, asset: Asset, member_ids: list[UUID], on: date) -> PropertyView:
    detail = db.get(PropertyDetail, asset.id)
    owners = db.scalars(select(AssetOwner).where(AssetOwner.asset_id == asset.id)).all()
    share = sum((o.share_pct for o in owners if o.household_member_id in member_ids), Decimal(0))
    fraction = share / 100
    view = value_feed.current_value(db, asset, on)
    invested = cost.total_invested(db, asset, on)
    construction = detail is not None and detail.possession_status == 'under_construction'
    gross = invested if construction else view.value
    debt = Decimal(0)
    loan_views = []
    for loan in db.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id,
        (AssetLiability.start_date.is_(None) | (AssetLiability.start_date <= on)),
        (AssetLiability.closed_on.is_(None) | (AssetLiability.closed_on > on)))):
        balance = latest_balance(db, loan.id, on)
        if balance is None:
            debt = None
            break
        debt += balance.outstanding
        loan_views.append((balance.outstanding, ownership.LoanOwnership()))
    annual = Decimal(0)
    if not construction:
        for item in db.scalars(select(PropertyRecurringItem).where(
                PropertyRecurringItem.asset_id == asset.id, PropertyRecurringItem.kind == 'rent')):
            annual += monthly_amount(RecurringItem(kind='rent', amount=item.amount,
                from_date=item.from_date, to_date=item.to_date, frequency=item.frequency,
                deposit=item.deposit or Decimal(0), escalation_pct=item.escalation_pct or Decimal(0),
                renewal_months=item.renewal_months, vacancy_months_per_year=item.vacancy_months_per_year), on) * 12
    performance = None if construction else appreciation.calculate(db, asset, on)
    eligible = (not construction and asset.entry_precision == 'exact'
                and asset.cost_basis_kind in {'purchase', 'estimated_from_rate'} and performance is not None)
    return PropertyView(id=asset.id, name=asset.name, group=detail.group if detail else None,
        type=detail.type if detail else None, pin=detail.pin if detail else None,
        locality=detail.locality if detail else None, occupancy=detail.occupancy if detail else None,
        possession_status=detail.possession_status if detail else None, value_mode=view.mode,
        share_pct=share, current_value=gross * fraction if gross is not None else None,
        invested=invested * fraction, loans=debt * fraction if debt is not None else None,
        net_value=ownership.net_value(ownership.Ownership(tuple(o for o in owners
            if o.household_member_id in member_ids)), gross, loan_views)
            if gross is not None and debt is not None else None,
        annual_rent=annual * fraction, appreciation_pct=performance.appreciation_pct if performance else None,
        source_label='payments_so_far' if construction else view.source_label, as_of=view.as_of,
        revised=view.revised, lower_confidence=view.lower_confidence,
        needs_worth_about_today=view.needs_worth_about_today, performance_eligible=eligible)


def build_dashboard(db: Session, user_id: UUID, scope: str, on: date) -> Dashboard:
    members = resolve_scope(db, user_id, scope).member_ids
    assets = db.scalars(select(Asset).join(AssetOwner, AssetOwner.asset_id == Asset.id).where(
        Asset.user_id == user_id, Asset.asset_class == 'real_estate', Asset.status == 'active',
        AssetOwner.household_member_id.in_(members),
        (Asset.acquired_on.is_(None) | (Asset.acquired_on <= on))).distinct().order_by(Asset.id)).all()
    rows = [property_view(db, asset, members, on) for asset in assets]
    rows.sort(key=lambda row: (row.current_value is not None, row.current_value or Decimal(0)), reverse=True)
    def total(field: str) -> Decimal | None:
        values = [getattr(row, field) for row in rows]
        return None if None in values else sum(values, Decimal(0))
    eligible = [r for r in rows if r.performance_eligible and r.current_value is not None]
    cost_sum = sum((r.invested for r in eligible), Decimal(0))
    value_sum = sum((r.current_value for r in eligible), Decimal(0))
    excluded = [r for r in rows if not r.performance_eligible]
    return Dashboard(as_of=on, scope=scope, properties=rows, tiles=Tiles(
        current_value=total('current_value'), invested=total('invested'), loans=total('loans'),
        net_value=total('net_value'), annual_rent=total('annual_rent'),
        appreciation_pct=(value_sum / cost_sum - 1) * 100 if cost_sum else None,
        excluded_count=len(excluded), excluded_value=sum((r.current_value or Decimal(0) for r in excluded), Decimal(0))))


def _property_response(db: Session, asset: Asset, on: date,
                       possible_duplicates: list[UUID] | None = None) -> PropertyResponse:
    members = _member_ids(db, asset.user_id)
    detail = db.get(PropertyDetail, asset.id)
    valuations = db.scalars(select(AssetValuation).where(AssetValuation.asset_id == asset.id,
        AssetValuation.as_of <= on).order_by(AssetValuation.as_of, AssetValuation.created_at, AssetValuation.id)).all()
    anchor = value_feed.latest_on(db, asset, on)
    preview = (_estimate(db, detail.pin, detail.type, anchor.value, anchor.as_of, on)
               if detail is not None and anchor is not None and detail.possession_status != 'under_construction' else None)
    return PropertyResponse(property=property_view(db, asset, members, on),
        valuations=[ValuationView(value=v.value, as_of=v.as_of, source=v.source, note=v.note) for v in valuations],
        estimate_preview=preview, possible_duplicate_of=possible_duplicates or [])


@router.get('/real-estate/dashboard', response_model=Dashboard)
def dashboard(scope: str = 'combined', user: User = Depends(get_asset_user),
              db: Session = Depends(get_db), on: date = Depends(today_ist)):
    return build_dashboard(db, user.id, scope, on)


@router.get('/real-estate/estimate', response_model=EstimateResponse)
def estimate_preview(pin: Annotated[str, Query(pattern=r'^[1-9][0-9]{5}$')], type: PropertyType,
    anchor_value: Annotated[Decimal, Query(gt=0, allow_inf_nan=False)], anchor_date: date,
    user: User = Depends(get_asset_user), db: Session = Depends(get_db), on: date = Depends(today_ist)):
    if anchor_date > on:
        raise HTTPException(422, 'Value date cannot be in the future')
    return EstimateResponse(estimate=_estimate(db, pin, type, anchor_value, anchor_date, on))


@router.get('/real-estate/properties/{id}', response_model=PropertyResponse)
def property_detail(id: UUID, user: User = Depends(get_asset_user),
                    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    return _property_response(db, _asset(db, user.id, id), on)


@router.post('/real-estate/properties', response_model=PropertyResponse, status_code=201)
def add_property(body: PropertyIn, user: User = Depends(get_asset_user),
                 db: Session = Depends(get_db), on: date = Depends(today_ist)):
    if body.purchase_month > on:
        raise HTTPException(422, 'Purchase date cannot be in the future')
    members = _member_ids(db, user.id)
    member = body.member_id or (members[0] if members else None)
    if member not in members:
        raise HTTPException(404, 'Household member not found')
    owner_rows = body.owners if body.owners is not None else [OwnerIn(member_id=member, share_pct=Decimal(100))]
    if any(o.member_id is not None and o.member_id not in members for o in owner_rows):
        raise HTTPException(404, 'Household member not found')
    if not any(o.member_id is not None for o in owner_rows):
        raise HTTPException(422, 'At least one family owner is required')
    possible = duplicates.find(db, members, body.pin, body.type, body.purchase_price,
        adding_member_ids=[o.member_id for o in owner_rows if o.member_id is not None])
    place = db.scalar(select(PinDirectory).where(PinDirectory.pin == body.pin)
                      .order_by(PinDirectory.office_name).limit(1))
    locality = body.locality or (place.office_name if place else None)
    group = ('residential' if body.type in {'flat','house','plot','residential_other'} else
             'commercial' if body.type in {'office','shop','commercial_other'} else 'land')
    try:
        asset = Asset(user_id=user.id, asset_class='real_estate', subtype=body.type,
            name=body.name or body.type.replace('_', ' ').title() + (' · ' + locality if locality else ''),
            status='active', acquired_on=body.purchase_month,
            acquired_on_precision='month' if body.purchase_month.day == 1 else 'day',
            cost_basis_kind='purchase', entry_precision='exact', source='manual')
        db.add(asset)
        db.flush()
        detail = PropertyDetail(asset_id=asset.id, group=group, type=body.type, pin=body.pin,
            locality=locality, district=place.district if place else None,
            state_code=place.state_code if place else None, occupancy=body.occupancy,
            possession_status=body.possession_status, value_mode=body.value_mode)
        db.add(detail)
        set_owners(db, asset.id, [OwnerShare(o.member_id, o.external_label, o.share_pct) for o in owner_rows])
        add_flow(db, asset.id, FlowIn(flow_date=body.purchase_month, kind='purchase', amount=body.purchase_price))
        append(db, asset.id, ValuationIn(value=body.purchase_price, as_of=body.purchase_month,
                                        source='purchase', entered_by=user.id))
        if body.worth_about_today is not None:
            append(db, asset.id, ValuationIn(value=body.worth_about_today, as_of=on, source='self', entered_by=user.id))
        value_feed.set_default_mode(db, asset, detail, on)
        db.flush()
        response = _property_response(db, asset, on, possible)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


@router.patch('/real-estate/properties/{id}', response_model=PropertyResponse)
def patch_property(id: UUID, body: PropertyPatch, user: User = Depends(get_asset_user),
                   db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db, user.id, id)
    detail = db.get(PropertyDetail, asset.id)
    if detail is None:
        raise HTTPException(404, 'Property details not found')
    try:
        for field in body.model_fields_set - {'owners'}:
            setattr(asset if field == 'name' else detail, field, getattr(body, field))
        if body.owners is not None:
            if not any(o.member_id is not None for o in body.owners):
                raise ValueError('At least one family owner is required')
            set_owners(db, asset.id, [OwnerShare(o.member_id, o.external_label, o.share_pct) for o in body.owners])
        db.flush()
        response = _property_response(db, asset, on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


@router.post('/real-estate/properties/{id}/valuations', response_model=PropertyResponse, status_code=201)
def add_valuation(id: UUID, body: PropertyValueIn, user: User = Depends(get_asset_user),
                  db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db, user.id, id)
    if body.as_of > on:
        raise HTTPException(422, 'Valuation date cannot be in the future')
    try:
        append(db, id, ValuationIn(**body.model_dump(), entered_by=user.id))
        response = _property_response(db, asset, on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


@router.get('/real-estate/properties/{id}/growth', response_model=GrowthResponse)
def property_growth(id: UUID, user: User = Depends(get_asset_user),
                    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db, user.id, id)
    members = _member_ids(db, user.id)
    detail = db.get(PropertyDetail, id)
    if detail is not None and detail.possession_status == 'under_construction':
        return GrowthResponse(property_id=id)
    dates = {on}
    for model, column in ((AssetValuation, AssetValuation.as_of), (AssetCashFlow, AssetCashFlow.flow_date)):
        dates.update(db.scalars(select(column).where(model.asset_id == id, column <= on)))
    dates.update(db.scalars(select(LiabilityBalance.as_on).join(AssetLiability,
        AssetLiability.id == LiabilityBalance.liability_id).where(AssetLiability.asset_id == id,
        LiabilityBalance.as_on <= on)))
    points = []
    for day in sorted(dates):
        if asset.acquired_on is not None and day < asset.acquired_on:
            continue
        view = property_view(db, asset, members, day)
        points.append(GrowthPoint(date=day, gross_value=view.current_value, net_value=view.net_value,
            invested=view.invested, estimated=view.value_mode == 'follow_index' and (view.source_label or '').startswith('NHB RESIDEX')))
    return GrowthResponse(property_id=id, points=points)
