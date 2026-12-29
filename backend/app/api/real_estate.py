from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import HouseholdMember, User
from app.services.assets import flag_gate
from app.services.auth.session import get_asset_user
from app.services.real_estate.stamp_duty import AreaKind, BuyerKind, PropertyKind, StampDutyEstimate, estimate

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, BeforeValidator, field_validator, model_validator
from sqlalchemy import select

from app.models.assets import (Asset, AssetCashFlow, AssetLiability, AssetOwner,
    AssetValuation, LiabilityBalance, PropertyDetail, PropertyRecurringItem, PropertyReferenceValue, AssetReminderState)
from app.models.real_estate_ref import PinDirectory, RrRate
from app.services.assets.cash_flows import Money, Quantity, FlowIn, add_flow, _reject_float
from app.services.assets.owners import OwnerShare, set_owners
from app.services.assets.valuations import ValuationIn, append, today_ist
from app.services.fund_page.scope import resolve_scope
from app.services.real_estate.units import from_sqft
from app.services.real_estate import appreciation, cost, duplicates, ownership, value_feed, loans, returns, rr_card, one_tap
from app.services.real_estate.index_estimate import estimate_if_enabled
from app.services.assets import reminders
from app.services.notifications import preferences
from app.services.notifications.templates import _LINES
from app.services.settings import get_setting
from app.services.dashboard.household_wealth import household_wealth, run_coro_sync
from app.services.home.context import resolve_scope as resolve_home_scope
from app.services.real_estate.rent import RecurringItem, monthly_amount


router = APIRouter(dependencies=[Depends(flag_gate.require_real_estate)])


@router.delete('/real-estate/properties/{property_id}', status_code=204)
def delete_property(property_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_asset_user)):
    from app.services.real_estate.remove import remove_property
    try:
        remove_property(db, user_id=user.id, property_id=property_id)
    except ValueError:
        raise HTTPException(status_code=404, detail='Property not found') from None
    db.commit()
    return Response(status_code=204)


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


class CapitalItemIn(Contract):
    amount: Annotated[Money, Field(gt=0)]
    flow_date: date
    note: Annotated[str | None, Field(max_length=2000)] = None


class PropertyIn(Contract):
    type: PropertyType
    pin: Annotated[str, Field(pattern=r'^[1-9][0-9]{5}$')]
    purchase_price: Annotated[Money, Field(gt=0)]
    purchase_month: date
    stamp_duty: Money | None = None
    area_sqft: Quantity | None = None
    capital_items: list[CapitalItemIn] = Field(default_factory=list, max_length=50)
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
    share_of_tracked_wealth_pct: Number | None = None
    oldest_valuation_date: date | None = None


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


Rate = Annotated[Decimal, BeforeValidator(_reject_float), Field(ge=0, le=30, allow_inf_nan=False)]
Percent = Annotated[Decimal, BeforeValidator(_reject_float),
                    Field(ge=0, le=100, allow_inf_nan=False, max_digits=7, decimal_places=4)]


class LoanSolveIn(Contract):
    amount: Annotated[Money, Field(gt=0)] | None = None
    emi: Annotated[Money, Field(gt=0)] | None = None
    rate: Rate | None = None
    months: Annotated[int, Field(gt=0, le=1200, strict=True)] | None = None


class LoanTermsView(Contract):
    amount: Number
    emi: Number
    rate: Number
    months: int


class LoanIn(LoanSolveIn):
    first_emi_date: date
    lender: Annotated[str | None, Field(max_length=200)] = None
    kind: Literal['home_loan', 'top_up', 'lap'] = 'home_loan'
    borrower_share_pct: Percent | None = None
    outstanding: Money | None = None
    as_on: date | None = None
    source: Literal['manual', 'certificate'] = 'manual'

    @model_validator(mode='after')
    def balance_date(self):
        if self.as_on is not None and self.outstanding is None:
            raise ValueError('A balance is required with its date')
        return self


class LoanView(LoanTermsView):
    amount: Number | None = None
    emi: Number | None = None
    rate: Number | None = None
    months: int | None = None
    id: UUID
    first_emi_date: date | None = None
    borrower_share_pct: Number | None = None
    outstanding: Number | None = None
    as_on: date
    source: str
    source_label: str
    ltv: Number | None = None



class RentIn(Contract):
    kind: Literal['rent', 'maintenance', 'property_tax', 'insurance', 'repairs'] = 'rent'
    amount: Money
    from_date: date
    to_date: date | None = None
    frequency: Literal['monthly', 'annual'] = 'monthly'
    deposit: Money = Decimal(0)
    escalation_pct: Annotated[Decimal, BeforeValidator(_reject_float),
        Field(ge=0, allow_inf_nan=False, max_digits=9, decimal_places=6)] = Decimal(5)
    renewal_months: Annotated[int, Field(gt=0, strict=True)] = 11
    vacancy_months_per_year: Annotated[int, Field(ge=0, le=12, strict=True)] = 0

    @model_validator(mode='after')
    def valid_period(self):
        if self.to_date is not None and self.to_date < self.from_date:
            raise ValueError('End date cannot precede start date')
        return self


class RentCheckIn(Contract):
    action: Literal['same', 'changed', 'vacant']
    from_date: date
    amount: Money | None = None

    @model_validator(mode='after')
    def changed_amount(self):
        if (self.action == 'changed') != (self.amount is not None):
            raise ValueError('Supply an amount only when rent changed')
        return self


class RentItemView(Contract):
    kind: str
    amount: Number
    from_date: date
    to_date: date | None = None
    frequency: str
    deposit: Number
    escalation_pct: Number
    renewal_months: int
    vacancy_months_per_year: int


class RentResponse(Contract):
    as_of: date
    items: list[RentItemView] = Field(default_factory=list)
    annual_rent: Number
    annual_net_rent: Number
    total_return_with_rent_pct: Number | None = None
    gross_yield: Number | None = None
    yield_on_cost: Number | None = None
    net_yield: Number | None = None



class ReadyReckonerReference(Contract):
    rr_source: Literal['placeholder', 'delhi_circle_rates', 'typed']
    value: Number | None = None
    difference_percent: Number | None = None
    label: str = 'Reference rate for stamp duty, not market value'


class OwnerView(Contract):
    member_id: UUID | None = None
    name: str | None = None
    share_pct: Number
    relation: str | None = None


class PropertyResponse(Contract):
    property: PropertyView
    loans: list[LoanView] = Field(default_factory=list)
    rent: RentResponse | None = None
    owners: list[OwnerView] = Field(default_factory=list)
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
    gross = value_feed.gross_value(db, asset, on)
    debt = Decimal(0)
    for loan in db.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id,
        (AssetLiability.start_date.is_(None) | (AssetLiability.start_date <= on)),
        (AssetLiability.closed_on.is_(None) | (AssetLiability.closed_on > on)))):
        balance, _, _ = _loan_balance(db, loan, on)
        if balance is None:
            debt = None
            break
        scoped_fraction = ownership.selected_loan_share(ownership.Ownership(owners),
            ownership.LoanOwnership(loan.borrower_share_pct), member_ids)
        debt += balance * scoped_fraction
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
        invested=invested * fraction, loans=debt,
        net_value=gross * fraction - debt if gross is not None and debt is not None else None,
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
    ctx = resolve_home_scope(db, db.get(User, user_id), None if scope == 'combined' else UUID(scope))
    wealth = run_coro_sync(household_wealth(db, user_id, ctx, on=on))
    net = total('net_value')
    share = (net * 100 / Decimal(wealth.total_rupees)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) \
        if net is not None and wealth.total_rupees > 0 else None
    return Dashboard(as_of=on, scope=scope, properties=rows, tiles=Tiles(
        current_value=total('current_value'), invested=total('invested'), loans=total('loans'),
        net_value=total('net_value'), annual_rent=total('annual_rent'),
        appreciation_pct=(value_sum / cost_sum - 1) * 100 if cost_sum else None,
        share_of_tracked_wealth_pct=share,
        oldest_valuation_date=min((r.as_of for r in rows if r.current_value is not None and r.as_of is not None), default=None),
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
    owner_views = []
    for owner in db.scalars(select(AssetOwner).where(AssetOwner.asset_id == asset.id)
            .order_by(AssetOwner.household_member_id.is_(None), AssetOwner.household_member_id, AssetOwner.id)):
        member = db.get(HouseholdMember, owner.household_member_id) if owner.household_member_id else None
        owner_views.append(OwnerView(member_id=owner.household_member_id,
            name=member.name if member else None, share_pct=owner.share_pct,
            relation=(member.relationship.value if hasattr(member.relationship, 'value') else member.relationship)
                     if member else owner.external_label))
    reference = _ready_reckoner(db, asset, on)
    return PropertyResponse(property=property_view(db, asset, members, on),
        loans=[_loan_view(db, asset, loan, on) for loan in db.scalars(select(AssetLiability).where(
            AssetLiability.asset_id == asset.id,
            (AssetLiability.start_date.is_(None) | (AssetLiability.start_date <= on)),
            (AssetLiability.closed_on.is_(None) | (AssetLiability.closed_on > on))).order_by(AssetLiability.id))],
        rent=_rent_response(db, asset, on) if detail else None, owners=owner_views,
        ready_reckoner=ReadyReckonerReference(rr_source=reference.rr_source, value=reference.value,
            difference_percent=reference.difference_percent) if reference.rr_source is not None else None,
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


class DuplicatePropertyView(Contract):
    id: UUID
    name: str
    type: str
    pin: str | None = None
    invested: Number


class DuplicatePropertiesResponse(Contract):
    properties: list[DuplicatePropertyView] = Field(default_factory=list)


@router.get('/real-estate/properties/duplicates', response_model=DuplicatePropertiesResponse)
def duplicate_properties(pin: Annotated[str, Query(pattern=r'^[1-9][0-9]{5}$')],
    type: PropertyType, price: Annotated[Decimal, Query(gt=0, allow_inf_nan=False)],
    member_ids: str = '', user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    members = _member_ids(db, user.id)
    try:
        adding = [UUID(value.strip()) for value in member_ids.split(',') if value.strip()]
    except ValueError as exc:
        raise HTTPException(422, 'Use comma-separated member IDs') from exc
    if not set(adding).issubset(members):
        raise HTTPException(404, 'Household member not found')
    ids = duplicates.find(db, members, pin, type, price, adding_member_ids=adding)
    properties = []
    for aid in ids:
        asset = _asset(db, user.id, aid)
        detail = db.get(PropertyDetail, aid)
        properties.append(DuplicatePropertyView(id=aid, name=asset.name, type=detail.type,
            pin=detail.pin, invested=cost.total_invested(db, asset, on)))
    return DuplicatePropertiesResponse(properties=properties)


@router.get('/real-estate/properties/{id}', response_model=PropertyResponse)
def property_detail(id: UUID, user: User = Depends(get_asset_user),
                    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    return _property_response(db, _asset(db, user.id, id), on)


@router.post('/real-estate/properties', response_model=PropertyResponse, status_code=201)
def add_property(body: PropertyIn, user: User = Depends(get_asset_user),
                 db: Session = Depends(get_db), on: date = Depends(today_ist)):
    if any(item.flow_date > on for item in body.capital_items):
        raise HTTPException(422, 'Capital cost date cannot be in the future')
    if any(item.flow_date < body.purchase_month for item in body.capital_items):
        raise HTTPException(422, 'Capital cost date cannot be before the purchase month')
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
            possession_status=body.possession_status, value_mode=body.value_mode, area_sqft=body.area_sqft)
        db.add(detail)
        set_owners(db, asset.id, [OwnerShare(o.member_id, o.external_label, o.share_pct) for o in owner_rows])
        add_flow(db, asset.id, FlowIn(flow_date=body.purchase_month, kind='purchase',
            amount=body.purchase_price, charges=body.stamp_duty))
        for item in body.capital_items:
            add_flow(db, asset.id, FlowIn(flow_date=item.flow_date, kind='capital_cost',
                amount=item.amount, note=item.note))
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




def _loan_balance(db: Session, loan: AssetLiability, on: date) -> tuple[Decimal | None, date, str]:
    return loans.current_balance(db, loan, on)


def _active_property(db: Session, user: User, id: UUID) -> tuple[Asset, PropertyDetail]:
    asset = _asset(db, user.id, id)
    db.refresh(asset, with_for_update=True)
    detail = db.get(PropertyDetail, id)
    if detail is None:
        raise HTTPException(404, 'Property details not found')
    if asset.status != 'active':
        raise HTTPException(422, 'Property is no longer active')
    return asset, detail


@router.post('/loans/solve', response_model=LoanTermsView)
def solve_loan(body: LoanSolveIn, user: User = Depends(get_asset_user)):
    try:
        terms = loans.solve(**body.model_dump())
        return LoanTermsView(amount=terms.amount, emi=terms.emi, rate=terms.rate, months=terms.months)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post('/real-estate/properties/{id}/loan', response_model=LoanView, status_code=201)
def add_property_loan(id: UUID, body: LoanIn, user: User = Depends(get_asset_user),
                      db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset, detail = _active_property(db, user, id)
    if body.first_emi_date > on:
        raise HTTPException(422, 'First EMI date cannot be in the future')
    if body.as_on is not None and (body.as_on > on or body.as_on < body.first_emi_date):
        raise HTTPException(422, 'Balance date must be between the first EMI date and today')
    try:
        values = {key: getattr(body, key) for key in ('amount', 'emi', 'rate', 'months')}
        terms = loans.solve(**values) if None in values.values() else loans.LoanTerms(**values)
        loan = AssetLiability(asset_id=id, lender=body.lender, kind=body.kind,
            original_amount=terms.amount, emi=terms.emi, rate_pct=terms.rate,
            tenure_months=terms.months, start_date=body.first_emi_date,
            borrower_share_pct=body.borrower_share_pct)
        db.add(loan)
        db.flush()
        # Read the stored terms so the response and later projections use the same schedule.
        db.refresh(loan)
        balance_date = body.as_on or on
        if body.outstanding is not None:
            db.add(LiabilityBalance(liability_id=loan.id, outstanding=body.outstanding,
                as_on=balance_date, source=body.source))
            db.flush()
        outstanding, as_on, source = _loan_balance(db, loan, on)
        gross = value_feed.gross_value(db, asset, on)
        response = LoanView(id=loan.id, amount=loan.original_amount, emi=loan.emi,
            rate=loan.rate_pct, months=loan.tenure_months, first_emi_date=loan.start_date,
            borrower_share_pct=loan.borrower_share_pct, outstanding=outstanding, as_on=as_on,
            source=source, source_label='Estimated from EMI schedule' if source == 'estimate' else source,
            ltv=loans.ltv(outstanding, gross) if gross is not None else None)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc




def _recurring(row: PropertyRecurringItem) -> RecurringItem:
    return RecurringItem(kind=row.kind, amount=row.amount, from_date=row.from_date,
        to_date=row.to_date, frequency=row.frequency, deposit=row.deposit or Decimal(0),
        escalation_pct=row.escalation_pct or Decimal(0), renewal_months=row.renewal_months,
        vacancy_months_per_year=row.vacancy_months_per_year)


def _rent_response(db: Session, asset: Asset, on: date) -> RentResponse:
    rows = db.scalars(select(PropertyRecurringItem).where(PropertyRecurringItem.asset_id == asset.id)
        .order_by(PropertyRecurringItem.from_date, PropertyRecurringItem.kind, PropertyRecurringItem.id)).all()
    items = [_recurring(row) for row in rows]
    value = value_feed.current_value(db, asset, on).value
    yields = returns.rental_yields(returns.RentalProperty(value=value or Decimal(0),
        cost=cost.total_invested(db, asset, on) if asset.cost_basis_kind in
             {'purchase', 'estimated_from_rate'} and asset.entry_precision == 'exact' else None,
        items=items), on)
    construction = db.get(PropertyDetail, asset.id).possession_status == 'under_construction'
    actual = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id,
        AssetCashFlow.flow_date <= on,
        AssetCashFlow.kind.in_(['purchase', 'capital_cost', 'charge', 'income']))).all()
    return_fraction = None
    if (not construction and value is not None and asset.entry_precision == 'exact'
            and asset.cost_basis_kind in {'purchase', 'estimated_from_rate'}
            and any(flow.kind == 'income' for flow in actual)):
        flows = [(flow.flow_date, flow.amount - (flow.charges or Decimal(0))
                  if flow.kind == 'income' else -flow.amount - (flow.charges or Decimal(0)))
                 for flow in actual]
        return_fraction = returns.total_return_with_rent(flows, value, on)
    return RentResponse(as_of=on, items=[RentItemView(**item.__dict__) for item in items],
        annual_rent=Decimal(0) if construction else yields.annual_rent,
        annual_net_rent=Decimal(0) if construction else yields.annual_net_rent,
        total_return_with_rent_pct=return_fraction * 100 if return_fraction is not None else None,
        gross_yield=None if construction else yields.gross_yield,
        yield_on_cost=None if construction else yields.yield_on_cost,
        net_yield=None if construction else yields.net_yield)


@router.post('/real-estate/properties/{id}/rent', response_model=RentResponse, status_code=201)
def add_property_rent(id: UUID, body: RentIn, user: User = Depends(get_asset_user),
                      db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset, detail = _active_property(db, user, id)
    if body.from_date > on or (asset.acquired_on is not None and body.from_date < asset.acquired_on):
        raise HTTPException(422, 'Rent start must be between acquisition and today')
    if body.kind == 'rent':
        overlap = select(PropertyRecurringItem.id).where(PropertyRecurringItem.asset_id == id,
            PropertyRecurringItem.kind == 'rent',
            (PropertyRecurringItem.to_date.is_(None) | (PropertyRecurringItem.to_date >= body.from_date)))
        if body.to_date is not None:
            overlap = overlap.where(PropertyRecurringItem.from_date <= body.to_date)
        if db.scalar(overlap.limit(1)) is not None:
            raise HTTPException(422, 'Rent periods cannot overlap; use rent check')
    db.add(PropertyRecurringItem(asset_id=id, **body.model_dump()))
    if body.kind == 'rent' and (body.to_date is None or body.to_date >= on):
        detail.occupancy = 'rented'
    db.flush()
    response = _rent_response(db, asset, on)
    db.commit()
    return response


@router.post('/real-estate/properties/{id}/rent-check', response_model=RentResponse)
def check_property_rent(id: UUID, body: RentCheckIn, user: User = Depends(get_asset_user),
                        db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset, detail = _active_property(db, user, id)
    if body.from_date > on:
        raise HTTPException(422, 'Rent check date cannot be in the future')
    rows = db.scalars(select(PropertyRecurringItem).where(PropertyRecurringItem.asset_id == id,
        PropertyRecurringItem.kind == 'rent').order_by(PropertyRecurringItem.from_date)).all()
    current = [row for row in rows if row.from_date < body.from_date and
               (row.to_date is None or row.to_date >= body.from_date)]
    if len(current) != 1 or any(row.from_date >= body.from_date for row in rows):
        raise HTTPException(422, 'Rent check must follow the latest rent period')
    row = current[0]
    old_end = row.to_date
    row.to_date = body.from_date - timedelta(days=1)
    if body.action != 'vacant':
        # A confirmation resets the renewal clock at the contractual amount, before vacancy.
        item = _recurring(row)
        contractual = RecurringItem(**{**item.__dict__, 'to_date':None, 'vacancy_months_per_year':0})
        amount = body.amount if body.action == 'changed' else monthly_amount(contractual, body.from_date)
        db.add(PropertyRecurringItem(asset_id=id, kind='rent', amount=amount,
            frequency='monthly', from_date=body.from_date, to_date=old_end,
            deposit=row.deposit, escalation_pct=row.escalation_pct,
            renewal_months=row.renewal_months, vacancy_months_per_year=row.vacancy_months_per_year))
    detail.occupancy = 'vacant' if body.action == 'vacant' else 'rented'
    db.flush()
    response = _rent_response(db, asset, on)
    db.commit()
    return response


class PastPropertyView(Contract):
    id: UUID
    name: str
    share_pct: Number
    sold_on: date | None = None
    proceeds: Number | None = None
    invested: Number
    realised_gain: Number | None = None


class PastResponse(Contract):
    as_of: date
    scope: str
    properties: list[PastPropertyView] = Field(default_factory=list)


@router.get('/real-estate/past', response_model=PastResponse)
def past_properties(scope: str = 'combined', user: User = Depends(get_asset_user),
                    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    members = resolve_scope(db, user.id, scope).member_ids
    assets = db.scalars(select(Asset).join(AssetOwner, AssetOwner.asset_id == Asset.id).where(
        Asset.user_id == user.id, Asset.asset_class == 'real_estate', Asset.status == 'past',
        AssetOwner.household_member_id.in_(members)).distinct().order_by(Asset.id)).all()
    properties = []
    for asset in assets:
        owners = db.scalars(select(AssetOwner).where(AssetOwner.asset_id == asset.id)).all()
        share = sum((owner.share_pct for owner in owners if owner.household_member_id in members), Decimal(0))
        sales = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id,
            AssetCashFlow.kind == 'sale', AssetCashFlow.flow_date <= on)).all()
        proceeds = sum((row.amount - (row.charges or Decimal(0)) for row in sales), Decimal(0)) if sales else None
        invested = cost.total_invested(db, asset, on)
        eligible = asset.cost_basis_kind in {'purchase', 'estimated_from_rate'} and asset.entry_precision == 'exact'
        properties.append(PastPropertyView(id=asset.id, name=asset.name, share_pct=share,
            sold_on=max((row.flow_date for row in sales), default=None),
            proceeds=proceeds * share / 100 if proceeds is not None else None,
            invested=invested * share / 100,
            realised_gain=(proceeds - invested) * share / 100 if proceeds is not None and eligible else None))
    return PastResponse(as_of=on, scope=scope, properties=properties)


class QuickCaptureIn(Contract):
    type: PropertyType
    city: Annotated[str, Field(min_length=1, max_length=200)]
    area_sqft: Quantity | None = None
    value: Money | None = None
    member_id: UUID | None = None

    @model_validator(mode='after')
    def area_or_value(self):
        if self.area_sqft is None and self.value is None:
            raise ValueError('Supply an area or an approximate value')
        if not self.city.strip():
            raise ValueError('City cannot be blank')
        return self


@router.post('/assets/quick-capture', response_model=PropertyResponse, status_code=201)
def quick_capture_property(body: QuickCaptureIn, user: User = Depends(get_asset_user),
                           db: Session = Depends(get_db), on: date = Depends(today_ist)):
    members = _member_ids(db, user.id)
    member = body.member_id or (members[0] if members else None)
    if member not in members:
        raise HTTPException(404, 'Household member not found')
    group = ('residential' if body.type in {'flat', 'house', 'plot', 'residential_other'} else
             'commercial' if body.type in {'office', 'shop', 'commercial_other'} else 'land')
    asset = Asset(user_id=user.id, asset_class='real_estate', subtype=body.type,
        name=body.type.replace('_', ' ').title() + ' · ' + body.city.strip(), status='active',
        acquired_on=None, acquired_on_precision='day', cost_basis_kind='unknown',
        entry_precision='rough', source='quick_capture')
    db.add(asset)
    db.flush()
    db.add(PropertyDetail(asset_id=asset.id, group=group, type=body.type,
        city=body.city.strip(), area_sqft=body.area_sqft, value_mode='fixed',
        possession_status='ready', occupancy='self_occupied'))
    set_owners(db, asset.id, [OwnerShare(member, None, Decimal(100))])
    if body.value is not None:
        append(db, asset.id, ValuationIn(value=body.value, as_of=on, source='self', entered_by=user.id))
    db.flush()
    response = _property_response(db, asset, on)
    db.commit()
    return response


class ReadyReckonerIn(Contract):
    rate: Annotated[Money, Field(gt=0)]
    unit: Literal['sqft', 'sqm', 'sqyd', 'acre', 'guntha']
    area_basis: Literal['carpet', 'built_up', 'super_built_up', 'plot'] | None = None
    zone: Annotated[str | None, Field(max_length=200)] = None


class ReadyReckonerUseIn(Contract):
    value: Annotated[Money, Field(gt=0)]
    on: date


class ReadyReckonerResponse(Contract):
    rr_source: Literal['delhi_circle_rates', 'typed'] | None = None
    label: str = rr_card.LABEL
    disclaimer: str = 'Not a valuation; not for tax, loan, legal or sale purposes'
    rate: Number | None = None
    unit: str | None = None
    area_basis: str | None = None
    reference_value: Number | None = None
    difference_pct: Number | None = None
    value: Number | None = None
    difference_percent: Number | None = None
    source_url: str | None = None
    source_note: str | None = None
    zone_ref: UUID | None = None
    categories: list[str] = Field(default_factory=list)
    # Additive: the card shows the area it computed on, the stored typed-rate year
    # and zone label, and the Delhi category the figures belong to.
    area_sqft: Number | None = None
    area_sqm: Number | None = None
    year: int | None = None
    zone_label: str | None = None
    category: str | None = None


def _paise(value: Decimal | None) -> Decimal | None:
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if value is not None else None


def _ready_reckoner(db: Session, asset: Asset, on: date,
                    zone_code: str | None = None) -> ReadyReckonerResponse:
    detail = db.get(PropertyDetail, asset.id)
    if detail is None:
        return ReadyReckonerResponse()
    categories = rr_card.zone_picker(db, pin=detail.pin)
    area_sqft = detail.area_sqft
    area_sqm = _paise(from_sqft(area_sqft, 'sqm')) if area_sqft is not None and area_sqft > 0 else None
    current = value_feed.current_value(db, asset, on).value
    # An explicit category previews the Delhi table; otherwise prefer the latest typed rate.
    typed = db.scalar(select(PropertyReferenceValue).where(PropertyReferenceValue.asset_id == asset.id)
        .order_by(PropertyReferenceValue.year.desc(), PropertyReferenceValue.id.desc()).limit(1))
    if typed is not None and zone_code is None:
        value = None
        basis = detail.area_basis or 'carpet'
        if detail.area_sqft is not None:
            value = rr_card.typed_value(rate=typed.rate, unit=typed.unit, area_sqft=detail.area_sqft,
                area_basis=basis, reference_basis=typed.area_basis)
        difference = rr_card.difference_pct(current, value)
        return ReadyReckonerResponse(rr_source='typed', rate=typed.rate, unit=typed.unit,
            area_basis=typed.area_basis, reference_value=_paise(value), value=_paise(value),
            difference_pct=_paise(difference), difference_percent=_paise(difference),
            source_note=typed.source_label, categories=categories, area_sqft=area_sqft,
            area_sqm=area_sqm, year=typed.year, zone_label=typed.zone_label)
    stored = db.get(RrRate, detail.rr_zone_ref) if detail.rr_zone_ref else None
    result = rr_card.card(db, state_code=detail.state_code or '',
        zone_code=zone_code or (stored.zone_code if stored else None),
        property_kind=detail.group or 'residential', fy=stored.fy if stored else '2026-27',
        area_sqft=detail.area_sqft, area_basis=detail.area_basis,
        current_value=current if current and current > 0 else None)
    data = result.model_dump()
    data.update(reference_value=_paise(result.reference_value), difference_pct=_paise(result.difference_pct))
    chosen = zone_code or (stored.zone_code if stored else None)
    return ReadyReckonerResponse(**data, categories=categories, area_sqft=area_sqft, area_sqm=area_sqm,
        category=chosen if result.rate is not None else None,
        rr_source='delhi_circle_rates' if result.rate is not None else None,
        value=data['reference_value'], difference_percent=data['difference_pct'])


@router.get('/real-estate/properties/{id}/ready-reckoner', response_model=ReadyReckonerResponse)
def get_ready_reckoner(id: UUID, zone_code: Annotated[str | None, Query(pattern=r'^[A-H]$')] = None,
    user: User = Depends(get_asset_user), db: Session = Depends(get_db), on: date = Depends(today_ist)):
    return _ready_reckoner(db, _asset(db, user.id, id), on, zone_code)


@router.post('/real-estate/properties/{id}/ready-reckoner', response_model=ReadyReckonerResponse)
def save_ready_reckoner(id: UUID, body: ReadyReckonerIn, user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset, detail = _active_property(db, user, id)
    try:
        rr_card.save_typed_rate(db, id, rate=body.rate, unit=body.unit,
            area_basis=body.area_basis or detail.area_basis or 'carpet', year=on.year, zone_label=body.zone, update_current=True)
        response = _ready_reckoner(db, asset, on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


@router.post('/real-estate/properties/{id}/ready-reckoner/use', response_model=PropertyResponse)
def use_ready_reckoner(id: UUID, body: ReadyReckonerUseIn, user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset, _ = _active_property(db, user, id)
    if body.on > on or (asset.acquired_on is not None and body.on < asset.acquired_on):
        raise HTTPException(422, 'Value date must be between acquisition and today')
    try:
        rr_card.use_as_current_value(db, id, value=body.value, on=body.on)
        response = _property_response(db, asset, on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


class LoanPatch(Contract):
    amount: Annotated[Money, Field(gt=0)] | None = None
    emi: Annotated[Money, Field(gt=0)] | None = None
    rate: Rate | None = None
    months: Annotated[int, Field(gt=0, le=1200, strict=True)] | None = None
    first_emi_date: date | None = None
    lender: Annotated[str, Field(max_length=200)] | None = None
    borrower_share_pct: Percent | None = None
    outstanding: Money | None = None
    as_on: date | None = None
    source: Literal['manual', 'certificate'] = 'manual'

    @model_validator(mode='after')
    def valid_changes(self):
        if any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError('Updated fields cannot be null')
        if self.outstanding is None and self.model_fields_set & {'as_on', 'source'}:
            raise ValueError('A balance is required with its date and source')
        return self


def _loan_view(db: Session, asset: Asset, loan: AssetLiability, on: date) -> LoanView:
    outstanding, as_on, source = _loan_balance(db, loan, on)
    gross = value_feed.gross_value(db, asset, on)
    return LoanView(id=loan.id, amount=loan.original_amount, emi=loan.emi, rate=loan.rate_pct,
        months=loan.tenure_months, first_emi_date=loan.start_date, borrower_share_pct=loan.borrower_share_pct,
        outstanding=_paise(outstanding), as_on=as_on, source=source,
        source_label='Estimated from EMI schedule' if source == 'estimate' else source,
        ltv=loans.ltv(outstanding, gross) if gross is not None and outstanding is not None else None)


def _property_loan(db: Session, asset_id: UUID, loan_id: UUID) -> AssetLiability:
    loan = db.scalar(select(AssetLiability).where(AssetLiability.id == loan_id,
        AssetLiability.asset_id == asset_id).with_for_update())
    if loan is None:
        raise HTTPException(404, 'Loan not found')
    return loan


@router.patch('/real-estate/properties/{id}/loan/{loan_id}', response_model=LoanView)
def patch_property_loan(id: UUID, loan_id: UUID, body: LoanPatch, user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset, _ = _active_property(db, user, id)
    loan = _property_loan(db, id, loan_id)
    try:
        loans.edit(db, loan, body.model_dump(exclude_unset=True), on=on)
        response = _loan_view(db, asset, loan, on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


@router.delete('/real-estate/properties/{id}/loan/{loan_id}', status_code=204)
def delete_property_loan(id: UUID, loan_id: UUID, user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    _active_property(db, user, id)
    loan = _property_loan(db, id, loan_id)
    try:
        loans.close(db, loan, on=on)
        db.commit()
        return Response(status_code=204)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc


class DueReminderView(Contract):
    kind: str
    due: date
    dates: list[str]
    message: str


class PropertyRemindersResponse(Contract):
    property_name: str
    value_used: Number | None = None
    typed_value: Number | None = None
    net_value: Number | None = None
    source_label: str | None = None
    message: str | None = None
    reminders: list[DueReminderView] = Field(default_factory=list)


@router.get('/real-estate/properties/{id}/reminders', response_model=PropertyRemindersResponse)
def property_reminders(id: UUID, user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db, user.id, id)
    # Unknown kinds (no template line yet) are skipped rather than failing the whole card.
    due = [DueReminderView(kind=item.kind, due=item.due, dates=list(item.dates), message=_LINES[item.kind])
           for item in reminders._candidates(db, user.id, on, digest=False)
           if item.asset_id == id and _LINES.get(item.kind) is not None]
    view = property_view(db, asset, _member_ids(db, user.id), on)
    typed = one_tap.check(db, asset, on)
    return PropertyRemindersResponse(property_name=asset.name, value_used=_paise(view.current_value),
        typed_value=typed.typed_value, net_value=_paise(view.net_value), source_label=view.source_label,
        message=due[0].message if due else None, reminders=due)


ReminderKind = Literal['sgb_maturity', 'asset_value_stale', 'rent_renewal', 'loan_balance_stale']


class ReminderKindView(Contract):
    kind: ReminderKind
    in_app: bool | None = None
    email: bool | None = None


class ReminderSettingsIn(Contract):
    kinds: list[ReminderKindView] = Field(default_factory=list)


class ReminderSettingsResponse(ReminderSettingsIn):
    family_weekly_cap: int
    family_limit: str
    property_value: str
    loan_balance: str
    sgb_maturity: str
    early_redemption_enabled: bool = False
    privacy_note: str = ('Quiet hours and the weekly limit follow your notification settings. '
        'Locker items are never named in a notification or email.')


def _reminder_settings(db: Session, user_id: UUID, on: date) -> ReminderSettingsResponse:
    stored = preferences.read_preferences(db, user_id)
    cap = get_setting(db, 'reminders.family_weekly_cap', 1, on=on)
    nudge = get_setting(db, 're.value_nudge_months', 12, on=on)
    repeat = get_setting(db, 're.reminder_repeat_months', 6, on=on)
    loan = get_setting(db, 'reminders.loan_balance_months', 6, on=on)
    lead = get_setting(db, 'reminders.sgb_maturity_days', 60, on=on)
    early = db.scalar(select(AssetReminderState.id).where(AssetReminderState.user_id == user_id,
        AssetReminderState.kind == 'sgb_early_exit_opt_in').limit(1)) is not None
    return ReminderSettingsResponse(family_weekly_cap=cap,
        family_limit='one prompt a week, plus a monthly digest' if cap == 1 else
                     f'{cap} prompts a week, plus a monthly digest',
        property_value=f'at {nudge} months, then every {repeat} months',
        loan_balance=f'every {loan} months', sgb_maturity=f'{lead} days before',
        early_redemption_enabled=early, kinds=[ReminderKindView(kind=kind.kind,
            in_app=kind.in_app.on if kind.in_app else None, email=kind.email.on if kind.email else None)
            for kind in stored.kinds if kind.kind in reminders.KINDS])


@router.get('/assets/reminder-settings', response_model=ReminderSettingsResponse)
def get_reminder_settings(user: User = Depends(get_asset_user), db: Session = Depends(get_db),
    on: date = Depends(today_ist)):
    return _reminder_settings(db, user.id, on)


@router.put('/assets/reminder-settings', response_model=ReminderSettingsResponse)
def put_reminder_settings(body: ReminderSettingsIn, user: User = Depends(get_asset_user),
    db: Session = Depends(get_db), on: date = Depends(today_ist)):
    items = [preferences.PreferenceItem(kind=kind.kind, channel=channel, on=getattr(kind, channel))
             for kind in body.kinds for channel in ('in_app', 'email') if getattr(kind, channel) is not None]
    try:
        preferences.write_preferences(db, user.id, preferences.PreferencesIn(items=items))
        response = _reminder_settings(db, user.id, on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc
