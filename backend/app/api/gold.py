"""Gold contracts over the shared asset spine and pure gold engines."""
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.assets import Asset, AssetCashFlow, AssetOwner, GoldDetail
from app.models.metals import SgbSeries
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_asset_user
from app.services.assets.cash_flows import Money, Quantity, FlowIn, add_flow
from app.services.assets.owners import OwnerShare, set_owners
from app.services.assets.valuations import ValuationIn, append, today_ist
from app.services.fund_page.scope import resolve_scope
from app.services.gold import allocation, cost_basis, fine_grams, performance, pledge, sgb_schedule, valuation
from app.services.fund_classification import AssetClass, classify_fund
from app.services.gold.fine_grams import GoldHolding, GoldType
from app.services.gold.holdings_reader import (EtfDerivedProvider, load_holdings,
    selected_assets, quantity, purity_factor)
from app.services.metals.provider import RateQuote

router = APIRouter()
ZERO = Decimal('0')
RATE_COPY = ("Unifolio's estimate of the 24K (999) gold price, before GST and making charges. "
             "Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ.")


def _decimal_string(value: Decimal) -> str:
    text = format(value, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


Number = Annotated[Decimal, PlainSerializer(_decimal_string, return_type=str, when_used='json')]


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid')


class HoldingIn(Contract):
    gold_type: Literal['sgb', 'etf', 'fund', 'physical']
    name: Annotated[str, Field(min_length=1, max_length=200)]
    member_id: UUID | None = None
    quantity: Quantity
    acquired_on: date
    amount_paid: Money | None = None
    cost_basis_kind: Literal['purchase','estimated_from_rate','gift_or_inheritance','unknown'] = 'purchase'
    sgb_series_id: UUID | None = None
    scheme_id: UUID | None = None
    held_in: Literal['demat','rbi_retail_direct','bank','mf_folio','locker_home','bank_locker'] | None = None
    form: Literal['jewellery','coin','bar','mixed'] | None = None
    purity_code: Literal['24k','22k','18k','14k'] = '24k'
    making_charges: Money | None = None
    bought_online_discount: bool = False

    @model_validator(mode='after')
    def required_details(self):
        if self.gold_type == 'sgb' and self.sgb_series_id is None:
            raise ValueError('Choose an SGB series')
        if self.gold_type in {'etf', 'fund'}:
            if self.scheme_id is None:
                raise ValueError('Choose a gold scheme')
        if self.cost_basis_kind != 'unknown' and (self.amount_paid is None or self.amount_paid <= 0):
            raise ValueError('Provide the paid, estimated or received value')
        if self.gold_type != 'physical' and self.cost_basis_kind == 'unknown':
            raise ValueError('Unknown cost is supported for physical gold only')
        if self.gold_type != 'physical' and self.amount_paid is None:
            raise ValueError('Provide the amount paid')
        return self


class HoldingPatch(Contract):
    name: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    held_in: Literal['demat','rbi_retail_direct','bank','mf_folio','locker_home','bank_locker'] | None = None
    pledged: bool | None = None
    joint_note: Annotated[str, Field(max_length=2000)] | None = None

    @model_validator(mode='after')
    def no_null_changes(self):
        if any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError('Updated fields cannot be null')
        return self


class PriceOverrideIn(Contract):
    value: Money
    as_of: date
    note: Annotated[str, Field(max_length=2000)] | None = None


class OwnerView(Contract):
    member_id: UUID
    name: str
    share_pct: Number


class PriceView(Contract):
    price_per_g: Number
    as_of: date
    method: str
    label: str
    low_confidence: bool
    stale_business_days: int
    anchor_warning: bool = False
    label_blocked: bool = False
    inputs_count: int = 0
    spread_pct: Number = ZERO
    description: str = RATE_COPY


class HoldingView(Contract):
    id: UUID
    name: str
    gold_type: GoldType
    owners: list[OwnerView] = Field(default_factory=list)
    quantity: Number
    fine_grams: Number | None = None
    invested: Number | None = None
    value: Number | None = None
    gain: Number | None = None
    return_pct: Number | None = None
    xirr: Number | None = None
    status: Literal['current','stale','unavailable','past']
    as_of: date | None = None
    source: str
    cost_basis_kind: str
    entry_precision: str
    invested_label: str
    return_label: str | None = None
    chip: str | None = None


class Tiles(Contract):
    total_value: Number | None = None
    invested: Number = ZERO
    profit_loss: Number | None = None
    realised_gain: Number = ZERO
    xirr: Number | None = None
    gold_quantity: Number | None = None
    sgb_interest_received: Number = ZERO
    share_of_tracked_wealth: Number | None = None
    next_sgb_maturity: date | None = None
    excluded_count: int = 0
    excluded_value: Number | None = ZERO


class TypeSplit(Contract):
    gold_type: GoldType
    value: Number
    share: Number


class Dashboard(Contract):
    as_of: date
    scope: str
    status: Literal['current','stale','unavailable']
    price: PriceView | None = None
    tiles: Tiles
    type_split: list[TypeSplit] = Field(default_factory=list)
    holdings: list[HoldingView] = Field(default_factory=list)
    excluded_count: int = 0
    excluded_value: Number | None = ZERO
    footnote: str | None = None


class ScheduleRow(Contract):
    date: date
    amount: Number
    source: str
    received: bool


class HoldingResponse(Contract):
    holding: HoldingView
    gross_weight_g: Number | None = None
    purity_code: str | None = None
    purity_factor: Number | None = None
    honest_number: Number | None = None
    pledged: bool = False
    schedule: list[ScheduleRow] = Field(default_factory=list)
    early_exit_date: date | None = None
    maturity_date: date | None = None


class PastResponse(Contract):
    as_of: date
    scope: str
    holdings: list[HoldingView] = Field(default_factory=list)


class ReminderView(Contract):
    kind: Literal['sgb_maturity','sgb_early_exit','sgb_interest']
    date: date
    message: str
    opt_in_required: bool = False


class RemindersResponse(Contract):
    holding_id: UUID
    reminders: list[ReminderView] = Field(default_factory=list)


class SeriesView(Contract):
    id: UUID
    name: str
    isin: str
    issue_date: date
    issue_date_derived: bool = False
    issue_price: Number
    online_price: Number | None = None
    rate_pct: Number
    maturity_date: date
    first_premature_date: date


class SeriesResponse(Contract):
    series: list[SeriesView] = Field(default_factory=list)


class ErrorResponse(Contract):
    detail: str


def _members(db: Session, user_id: UUID) -> list[UUID]:
    return list(db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == user_id)
        .order_by(HouseholdMember.is_head.desc(), HouseholdMember.id)))


def _asset(db: Session, user_id: UUID, id: UUID) -> Asset:
    asset = db.scalar(select(Asset).where(Asset.id == id, Asset.user_id == user_id, Asset.asset_class == 'gold'))
    if asset is None:
        raise HTTPException(404, 'Gold holding not found')
    return asset


def _flows(db: Session, asset: Asset, on: date) -> list[AssetCashFlow]:
    return list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id,
        AssetCashFlow.flow_date <= on).order_by(AssetCashFlow.flow_date, AssetCashFlow.id)))


def _owners(db: Session, asset: Asset, member_ids: list[UUID]) -> list[OwnerView]:
    return [OwnerView(member_id=member.id, name=member.name, share_pct=owner.share_pct)
        for owner, member in db.execute(select(AssetOwner, HouseholdMember)
            .join(HouseholdMember, HouseholdMember.id == AssetOwner.household_member_id)
            .where(AssetOwner.asset_id == asset.id, HouseholdMember.user_id == asset.user_id,
                   HouseholdMember.id.in_(member_ids)).order_by(HouseholdMember.id))]


def holding_view(db: Session, asset: Asset, share: Decimal, member_ids: list[UUID],
                 holding: GoldHolding | None, on: date) -> HoldingView:
    detail = db.get(GoldDetail, asset.id)
    visible = cost_basis.visibility(asset.cost_basis_kind, asset.entry_precision)
    flows = _flows(db, asset, on)
    fraction = share / 100
    qty = holding.quantity if holding else quantity(detail, flows) * fraction if detail else ZERO
    current = valuation.view(holding, holding.quote, on) if holding and asset.status == 'active' else None
    result = performance.holding_performance(holding, on) if holding else None
    price_result = performance.holding_performance(
        replace(holding, flows=tuple(f for f in holding.flows if f.kind != 'income')), on) if holding else None
    # Cost and received income remain readable even when price or NAV is missing.
    invested, realised = performance.cost_totals(flows) if visible.show_return else (ZERO, ZERO)
    if asset.status == 'past' and visible.show_return:
        # Past rows describe the completed investment; dashboard tiles use active cost.
        invested = sum((f.amount + (f.charges or ZERO) for f in flows
            if f.kind in {'purchase','exchange_in','capital_cost','charge'}), ZERO)
    invested *= fraction
    realised *= fraction
    return HoldingView(id=asset.id, name=asset.name, gold_type=detail.gold_type if detail else asset.subtype,
        owners=_owners(db, asset, member_ids), quantity=qty,
        fine_grams=fine_grams.of(holding) if holding else None,
        invested=invested if visible.show_return else None,
        value=current.value if current else (ZERO if asset.status == 'past' else None),
        gain=(price_result.gain - realised if asset.status == 'active' else price_result.gain)
            if price_result and visible.show_return else None,
        return_pct=price_result.return_pct if price_result and visible.show_return else None,
        xirr=result.xirr * 100 if result and result.xirr is not None and visible.show_xirr else None,
        status='past' if asset.status == 'past' else current.status if current else 'unavailable',
        as_of=current.as_of if current else None, source=asset.source,
        cost_basis_kind=asset.cost_basis_kind, entry_precision=asset.entry_precision,
        invested_label=visible.invested_label, return_label=visible.return_label, chip=visible.chip)


def build_dashboard(db: Session, user_id: UUID, scope: str, on: date) -> Dashboard:
    context = resolve_scope(db, user_id, scope)
    selected = selected_assets(db, user_id, context.member_ids, on)
    assets = [(a, s) for a, s in selected if a.status == 'active']
    resolved = {h.id:h for h in load_holdings(db, user_id, context.member_ids, on)}
    holdings = [resolved[a.id] for a, _ in assets if a.id in resolved]
    rows = [holding_view(db, a, s, context.member_ids, resolved.get(a.id), on) for a, s in assets]
    quote = EtfDerivedProvider(db).rate('gold','24k',on)
    complete = len(holdings) == len(assets)
    performance_holdings = list(resolved.values())
    result = performance.family_performance(performance_holdings, on)
    price_result = performance.family_performance([replace(h, flows=tuple(
        f for f in h.flows if f.kind != 'income')) for h in performance_holdings], on)
    excluded = [r for r in rows if r.cost_basis_kind not in {'purchase','estimated_from_rate'} or r.entry_precision == 'rough']
    excluded_count = sum(1 for a, _ in selected
        if a.cost_basis_kind not in {'purchase','estimated_from_rate'} or a.entry_precision == 'rough')
    excluded_value = sum((r.value for r in excluded if r.value is not None), ZERO)  # unpriced rows still count in the footnote's N, only their value is unknown
    invested = sum((r.invested or ZERO for r in rows if r not in excluded), ZERO)
    realised = sum((performance.cost_totals(_flows(db, a, on))[1] * share / 100
        for a, share in selected if a.cost_basis_kind in {'purchase','estimated_from_rate'}
        and a.entry_precision != 'rough'), ZERO)
    coupons = ZERO
    maturities = []
    for asset, share in selected:
        detail = db.get(GoldDetail, asset.id)
        if detail is not None and detail.gold_type == 'sgb':
            coupons += sum((f.amount for f in _flows(db,asset,on) if f.kind == 'income'), ZERO) * share / 100
            series = db.get(SgbSeries, detail.sgb_series_id) if detail.sgb_series_id else None
            if asset.status == 'active' and series and series.maturity_date >= on:
                maturities.append(series.maturity_date)
    footnote = performance.exclusion_footnote(excluded_count, excluded_value)
    return Dashboard(as_of=on, scope=context.scope_key,
        status='unavailable' if quote is None or not complete else 'stale' if any(r.status == 'stale' for r in rows) else 'current',
        price=PriceView(**vars(quote)) if quote else None,
        tiles=Tiles(total_value=result.total_value if complete else None, invested=invested,
            profit_loss=price_result.gain if complete else None, realised_gain=realised,
            xirr=result.xirr * 100 if complete and result.xirr is not None else None,
            gold_quantity=sum((fine_grams.of(h) for h in holdings), ZERO) if complete else None,
            sgb_interest_received=coupons, next_sgb_maturity=min(maturities) if maturities else None,
            excluded_count=excluded_count, excluded_value=excluded_value),
        type_split=[TypeSplit(**vars(r)) for r in allocation.by_type(holdings,on)] if complete else [],
        holdings=rows, excluded_count=excluded_count, excluded_value=excluded_value, footnote=footnote)


def _holding_response(db: Session, asset: Asset, on: date) -> HoldingResponse:
    members = _members(db, asset.user_id)
    selected = dict((a.id,s) for a,s in selected_assets(db,asset.user_id,members,on))
    if asset.id not in selected:
        raise HTTPException(404, 'Gold holding not found')
    share = selected[asset.id]
    holding = next((h for h in load_holdings(db,asset.user_id,members,on) if h.id == asset.id),None)
    detail = db.get(GoldDetail,asset.id)
    series = db.get(SgbSeries,detail.sgb_series_id) if detail and detail.sgb_series_id else None
    schedule = [ScheduleRow(date=f.flow_date,amount=f.amount * share / 100,source=f.source,received=f.flow_date <= on)
        for f in db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id,
            AssetCashFlow.kind == 'income').order_by(AssetCashFlow.flow_date,AssetCashFlow.id))] if series else []
    return HoldingResponse(holding=holding_view(db,asset,share,members,holding,on),
        gross_weight_g=detail.gross_weight_g * share / 100 if detail and detail.gross_weight_g is not None else None,
        purity_code=detail.purity_code if detail else None,
        purity_factor=purity_factor(db,detail,on) if detail and detail.gold_type == 'physical' else None,
        honest_number=valuation.value(holding,holding.quote,on) if holding and holding.gold_type == 'physical' else None,
        pledged=detail.pledged if detail else False, schedule=schedule,
        early_exit_date=series.first_premature_date if series else None,
        maturity_date=series.maturity_date if series else None)


@router.get('/gold/dashboard', response_model=Dashboard)
def dashboard(scope: str = 'combined', user: User = Depends(get_asset_user),
              db: Session = Depends(get_db), on: date = Depends(today_ist)):
    return build_dashboard(db,user.id,scope,on)


@router.get('/gold/holdings/{id}', response_model=HoldingResponse)
def holding_detail(id: UUID, user: User = Depends(get_asset_user),
                   db: Session = Depends(get_db), on: date = Depends(today_ist)):
    return _holding_response(db,_asset(db,user.id,id),on)


@router.post('/gold/holdings', response_model=HoldingResponse, status_code=201)
def add_holding(body: HoldingIn, user: User = Depends(get_asset_user),
                db: Session = Depends(get_db), on: date = Depends(today_ist)):
    if body.acquired_on > on:
        raise HTTPException(422,'Purchase date cannot be in the future')
    members = _members(db,user.id)
    member_id = body.member_id or (members[0] if members else None)
    if member_id not in members:
        raise HTTPException(404,'Household member not found')
    series = db.get(SgbSeries,body.sgb_series_id) if body.gold_type == 'sgb' else None
    if body.gold_type == 'sgb' and series is None:
        raise HTTPException(404,'SGB series not found')
    if series and not series.issue_date <= body.acquired_on < series.maturity_date:
        raise HTTPException(422,'Purchase date must be within the SGB term')
    if body.gold_type in {'etf', 'fund'}:
        expected = 'demat' if body.gold_type == 'etf' else 'mf_folio'
        if body.held_in is not None and body.held_in != expected:
            raise HTTPException(422,'Choose demat for an ETF or a mutual fund folio for a gold fund')
        body.held_in = expected
        scheme = db.get(Scheme,body.scheme_id)
        if scheme is None:
            raise HTTPException(404,'Scheme not found')
        if classify_fund(scheme.sebi_category, scheme.name).asset_class != AssetClass.GOLD:
            raise HTTPException(422,'Choose a gold scheme')
    try:
        asset = Asset(user_id=user.id, asset_class='gold', subtype=body.gold_type, name=body.name,
            status='active', acquired_on=body.acquired_on, acquired_on_precision='day',
            cost_basis_kind=body.cost_basis_kind, entry_precision='exact', source='manual')
        db.add(asset)
        db.flush()
        detail = GoldDetail(asset_id=asset.id,gold_type=body.gold_type,
            scheme_id=body.scheme_id if body.gold_type in {'etf', 'fund'} else None,
            sgb_series_id=series.id if series else None, isin=series.isin if series else None,
            held_in=body.held_in, form=body.form if body.gold_type == 'physical' else None,
            purity_code=body.purity_code if body.gold_type == 'physical' else None,
            gross_weight_g=body.quantity if body.gold_type == 'physical' else None,
            making_charges=body.making_charges, bought_online_discount=body.bought_online_discount)
        db.add(detail)
        set_owners(db,asset.id,[OwnerShare(member_id,None,Decimal('100'))])
        if body.cost_basis_kind != 'unknown':
            add_flow(db,asset.id,cost_basis.purchase_flow(kind=body.cost_basis_kind,
                on=body.acquired_on,quantity=body.quantity,amount=body.amount_paid))
        if series:
            for day, amount in sgb_schedule.interest_flows(body.quantity,series.issue_price,
                series.rate_pct,series.issue_date,series.maturity_date,body.acquired_on):
                add_flow(db,asset.id,FlowIn(flow_date=day,kind='income',amount=amount,source='schedule'))
        db.flush()
        response = _holding_response(db,asset,on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.patch('/gold/holdings/{id}', response_model=HoldingResponse)
def patch_holding(id: UUID, body: HoldingPatch, user: User = Depends(get_asset_user),
                  db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    detail = db.get(GoldDetail,asset.id)
    if detail is None:
        raise HTTPException(404,'Gold holding not found')
    try:
        for key, value in body.model_dump(exclude_unset=True).items():
            if key == 'pledged':
                pledge.set_pledged(db,asset.id,pledged=value,on=on)
            else:
                setattr(asset if key == 'name' else detail,key,value)
        db.flush()
        response = _holding_response(db,asset,on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.post('/gold/holdings/{id}/price-override', response_model=HoldingResponse, status_code=201)
def price_override(id: UUID, body: PriceOverrideIn, user: User = Depends(get_asset_user),
                   db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    if body.as_of > on or (asset.acquired_on and body.as_of < asset.acquired_on):
        raise HTTPException(422,'Value date must be between purchase and today')
    try:
        append(db,asset.id,ValuationIn(**body.model_dump(),source='manual_override',entered_by=user.id))
        response = _holding_response(db,asset,on)
        db.commit()
        return response
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.get('/gold/holdings/{id}/reminders', response_model=RemindersResponse)
def reminders(id: UUID, user: User = Depends(get_asset_user),
              db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    detail = db.get(GoldDetail,asset.id)
    series = db.get(SgbSeries,detail.sgb_series_id) if detail and detail.sgb_series_id else None
    rows = []
    if series and asset.status == 'active':
        maturity_notice = series.maturity_date - timedelta(days=60)
        if series.maturity_date >= on:
            rows.append(ReminderView(kind='sgb_maturity',date=maturity_notice,
                message='SGB maturity on ' + series.maturity_date.strftime('%d %b %Y').lstrip('0')))
        if series.first_premature_date >= on:
            rows.append(ReminderView(kind='sgb_early_exit',date=series.first_premature_date,
                message='Early redemption window opens ' + series.first_premature_date.strftime('%d %b').lstrip('0'),
                opt_in_required=True))
        future = [d for d in sgb_schedule.interest_dates(series.issue_date,series.maturity_date)
                  if d >= on and (asset.acquired_on is None or d >= asset.acquired_on)]
        if future:
            rows.append(ReminderView(kind='sgb_interest',date=future[0],
                message='Next interest on ' + future[0].strftime('%d %b').lstrip('0')))
    return RemindersResponse(holding_id=id,reminders=sorted(rows,key=lambda r:(r.date,r.kind)))


@router.get('/gold/past', response_model=PastResponse)
def past(scope: str = 'combined', user: User = Depends(get_asset_user),
         db: Session = Depends(get_db), on: date = Depends(today_ist)):
    context = resolve_scope(db,user.id,scope)
    resolved = {h.id:h for h in load_holdings(db,user.id,context.member_ids,on)}
    return PastResponse(as_of=on,scope=context.scope_key,holdings=[
        holding_view(db,a,s,context.member_ids,resolved.get(a.id),on)
        for a,s in selected_assets(db,user.id,context.member_ids,on) if a.status == 'past'])


@router.get('/gold/sgb-series', response_model=SeriesResponse)
def series_search(q: Annotated[str, Query(max_length=100)] = '', user: User = Depends(get_asset_user),
                  db: Session = Depends(get_db)):
    query = q.strip().casefold()
    rows = db.scalars(select(SgbSeries).order_by(SgbSeries.issue_date,SgbSeries.id)).all()
    return SeriesResponse(series=[SeriesView(**{key:getattr(s,key) for key in SeriesView.model_fields})
        for s in rows if not query or query in ' '.join((s.name,s.isin,s.issue_date.isoformat(),
            s.issue_date.strftime('%b %Y'),s.issue_date.strftime('%B %Y'))).casefold()][:100])
