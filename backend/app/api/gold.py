"""Gold contracts over the shared asset spine and pure gold engines."""
import asyncio
from dataclasses import replace
import datetime as dt
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, model_validator
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.assets import Asset, AssetCashFlow, AssetOwner, GoldDetail
from app.models.metals import SgbSeries, SchemeCorporateAction
from app.models.folio import Folio
from app.models.reference import Scheme, NavHistory
from app.models.user import HouseholdMember, User
from app.services.settings import get_setting
from app.services.assets import flag_gate
from app.services.auth.session import get_asset_user
from app.services.assets.cash_flows import Money, Quantity, FlowIn, add_flow
from app.services.assets.owners import OwnerShare, set_owners
from app.services.assets import reminders as asset_reminders
from app.services.assets.xirr_adapter import to_cashflows
from app.services.assets.valuations import ValuationIn, append, today_ist
from app.services.fund_page.scope import resolve_scope
from app.services.gold import (allocation, benchmark, cost_basis, fine_grams, locker,
    performance, pledge, quick_capture, redemption, rough_entry, same_money, sgb_schedule, splits, valuation)
from app.services.fund_classification import AssetClass, classify_fund
from app.services.gold.fine_grams import GoldHolding, GoldType
from app.services.gold.holdings_reader import (EtfDerivedProvider, load_holdings,
    selected_assets, quantity, purity_factor, not_mf_covered)
from app.services.metals.provider import RateQuote

router = APIRouter(dependencies=[Depends(flag_gate.require_gold)])


@router.delete('/gold/holdings/{holding_id}', status_code=204)
def delete_holding(holding_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_asset_user)):
    from app.services.gold.remove import remove_holding
    try:
        remove_holding(db, user_id=user.id, holding_id=holding_id)
    except ValueError:
        raise HTTPException(status_code=404, detail='Holding not found') from None
    db.commit()
    return Response(status_code=204)


ZERO = Decimal('0')
RATE_COPY = ("Unifolio's estimate of the 24K (999) gold price, before GST and making charges. "
             "Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ.")


def _decimal_string(value: Decimal) -> str:
    text = format(value, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


Number = Annotated[Decimal, PlainSerializer(_decimal_string, return_type=str, when_used='json')]


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid')


class QuantityTotal(Contract):
    quantity: Quantity
    amount: Money


class PurchaseIn(Contract):
    date: dt.date
    units: Quantity
    amount: Annotated[Money, Field(gt=0)]


class HoldingIn(Contract):
    gold_type: Literal['sgb', 'etf', 'fund', 'physical']
    name: Annotated[str, Field(min_length=1, max_length=200)]
    member_id: UUID | None = None
    quantity: Quantity | None = None
    acquired_on: date | None = None
    purchases: Annotated[list[PurchaseIn], Field(min_length=1, max_length=200)] | None = None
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
        if self.purchases is not None:
            if self.gold_type not in {'etf', 'fund'} or self.cost_basis_kind != 'purchase':
                raise ValueError('Several purchases are supported for paid ETF and fund holdings only')
            if self.model_fields_set & {'quantity', 'acquired_on', 'amount_paid'}:
                raise ValueError('Use purchases or the single purchase fields')
            self.quantity = sum((p.units for p in self.purchases), ZERO)
            self.amount_paid = sum((p.amount for p in self.purchases), ZERO)
            self.acquired_on = min(p.date for p in self.purchases)
            # Validate aggregate limits as well as each individual purchase.
            QuantityTotal(quantity=self.quantity, amount=self.amount_paid)
        elif self.quantity is None or self.acquired_on is None:
            raise ValueError('Provide quantity and purchase date')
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


# Where each gold type can actually be held. SGBs are legitimately held in demat, with RBI Retail Direct or at a bank,
# so only the folio and the home locker are refused for them.
ALLOWED_HELD_IN = {
    'sgb': {'demat', 'rbi_retail_direct', 'bank'},
    'etf': {'demat'},
    'fund': {'mf_folio'},
    'physical': {'locker_home', 'bank_locker'},
}


def _check_held_in(gold_type: str, held_in: str | None) -> None:
    if gold_type in {'etf', 'fund'}:
        return  # the create route reports these with its own message
    if held_in is not None and held_in not in ALLOWED_HELD_IN.get(gold_type, set()):
        raise HTTPException(422, 'This holding location does not fit the type of gold')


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
    source: Literal['manual_override','jeweller_quote'] = 'manual_override'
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
    scheme_id: UUID | None = None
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
    making_charge_pct: Number | None = None
    xirr_hint: Literal['needs_year'] | None = None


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
    notices: list[Literal['duplicate_of_mf_folio']] = Field(default_factory=list)
    duplicate_holding_names: list[str] = Field(default_factory=list)


class ScheduleRow(Contract):
    date: date
    amount: Number
    source: str
    received: bool


class HoldingResponse(Contract):
    scheme_id: UUID | None = None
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


class ReminderIn(Contract):
    kind: Literal['snooze','redemption_asked','sgb_early_exit_opt_in']
    date: dt.date | None = None
    held: bool | None = None

    @model_validator(mode='after')
    def answer_required(self):
        if self.kind == 'snooze':
            if self.date is None or self.held is not None:
                raise ValueError('Provide a snooze date')
        elif self.held is None or self.date is not None:
            raise ValueError('Provide a yes or no answer')
        return self


class PaymentCorrectionIn(Contract):
    amount_paid: Annotated[Money, Field(gt=0)]
    as_of: date


class SameMoneyView(Contract):
    invested: Number
    fine_grams: Number
    value: Number
    xirr: Number | None
    excluded_count: int
    direction: Literal['up', 'down', 'flat'] | None = None
    amount_rupees: int | None = None
    rate_change_pct: float | None = None
    rate_direction: Literal['up', 'down', 'flat'] | None = None
    history_days: int | None = None
    history_since: date | None = None
    one_year_pct: float | None = None


class MonthView(Contract):
    gain: Number
    rate_change_pct: Number
    direction: Literal['up', 'down', 'flat'] = 'up'
    amount: Number = ZERO


class BenchmarkResponse(Contract):
    returns: dict[Literal['1Y','3Y','5Y','10Y'], Number]
    same_money: SameMoneyView | None = None
    family_xirr: Number | None = None
    this_month: MonthView | None = None
    excluded_count: int = 0


class QuickCaptureIn(Contract):
    member_id: UUID
    grams: Annotated[str, Field(min_length=1, max_length=40)]


class RoughPromptView(Contract):
    asset_id: UUID
    fine_grams: Number
    text: str


class RoughPromptsResponse(Contract):
    prompts: list[RoughPromptView] = Field(default_factory=list)


class RoughRefineIn(Contract):
    member_id: UUID
    fine_grams: Quantity
    part_of_rough: bool


class LockerIn(Contract):
    pieces: Annotated[list[locker.PieceIn], Field(min_length=1, max_length=200)]
    refinement: dict[UUID, bool] = Field(default_factory=dict)


class LockerResponse(Contract):
    holdings: list[HoldingResponse]


class SchemeView(Contract):
    scheme_id: UUID
    name: str
    gram_factor: Number | None = None
    nav: Number | None = None
    nav_date: date | None = None


class SchemesResponse(Contract):
    schemes: list[SchemeView]


class SplitProposalView(Contract):
    id: UUID
    date: dt.date
    ratio_num: int
    ratio_den: int
    confirmed: bool


class SplitRowView(Contract):
    date: dt.date
    label: str
    units: Number
    price: Number | None = None
    amount: Number | None = None
    note: str | None = None


class SplitsResponse(Contract):
    banner: str
    rows: list[SplitRowView]
    total_units: Number
    average_price: Number
    total_amount: Number
    proposals: list[SplitProposalView] = Field(default_factory=list)


class SplitConfirmIn(Contract):
    action_id: UUID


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
        owners=_owners(db, asset, member_ids), quantity=qty, scheme_id=detail.scheme_id if detail else None,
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
        invested_label=visible.invested_label, return_label=visible.return_label, chip=visible.chip,
        making_charge_pct=Decimal(str(get_setting(db, 'gold.making_pct.' + detail.form,
            {'jewellery': 12, 'coin': 3, 'bar': 1}[detail.form],
            on=date(asset.acquired_on.year, 7, 1) if asset.acquired_on_precision == 'year' else asset.acquired_on)))
            if asset.cost_basis_kind == 'estimated_from_rate' and detail and detail.form in {'jewellery', 'coin', 'bar'}
            and asset.acquired_on is not None else None,
        xirr_hint=result.xirr_hint if result else None)


def _share_of_tracked_wealth(db: Session, user_id: UUID, member_ids: list[UUID], on: date) -> Decimal | None:
    """Gold class value over the Home tracked wealth, as a percent number (46.7 means 46.7%).

    Uses the same net worth aggregator as the Home allocation, so the tile and Home agree.
    """
    from app.services.networth.aggregator import compute_networth
    try:
        result = asyncio.run(compute_networth(db, member_ids, on, user_id=user_id, trusted_members=True))
    except RuntimeError:  # already inside an event loop: leave the tile as a dash rather than guess
        return None
    if result.tracked_wealth <= ZERO:
        return None
    gold = result.classes.get('gold')
    value = gold.net_value if gold else ZERO
    return (value * 100 / result.tracked_wealth).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)


def build_dashboard(db: Session, user_id: UUID, scope: str, on: date) -> Dashboard:
    context = resolve_scope(db, user_id, scope)
    duplicates = list(db.scalars(select(Asset).join(AssetOwner, AssetOwner.asset_id == Asset.id).where(
        Asset.user_id == user_id, Asset.asset_class == 'gold', Asset.status == 'active',
        AssetOwner.household_member_id.in_(context.member_ids),
        Asset.acquired_on.is_(None) | (Asset.acquired_on <= on),
        ~not_mf_covered(context.member_ids)).distinct().order_by(Asset.name, Asset.id)))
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
            sgb_interest_received=coupons,
            share_of_tracked_wealth=_share_of_tracked_wealth(db, user_id, context.member_ids, on),
            next_sgb_maturity=min(maturities) if maturities else None,
            excluded_count=excluded_count, excluded_value=excluded_value),
        type_split=[TypeSplit(**vars(r)) for r in allocation.by_type(holdings,on)] if complete else [],
        holdings=rows, excluded_count=excluded_count, excluded_value=excluded_value, footnote=footnote,
        notices=['duplicate_of_mf_folio'] if duplicates else [],
        duplicate_holding_names=[a.name for a in duplicates])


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
        scheme_id=detail.scheme_id if detail else None,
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
    if body.acquired_on > on or any(p.date > on for p in body.purchases or []):
        raise HTTPException(422,'Purchase date cannot be in the future')
    _check_held_in(body.gold_type, body.held_in)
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
        if body.gold_type == 'fund':
            # A gold fund in a CAS-imported folio is already counted through the mutual fund holdings;
            # the aggregator only excludes source='mf_link', so a manual copy would double count.
            held = db.scalar(select(Folio.id).where(Folio.scheme_id == body.scheme_id,
                Folio.household_member_id.in_(members)).limit(1))
            if held is not None:
                raise HTTPException(409,'This fund is already in your mutual fund holdings.')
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
        if body.purchases is not None:
            for purchase in sorted(body.purchases, key=lambda p: p.date):
                add_flow(db,asset.id,cost_basis.purchase_flow(kind='purchase',
                    on=purchase.date,quantity=purchase.units,amount=purchase.amount))
        elif body.cost_basis_kind != 'unknown':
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
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409,'This holding conflicts with an existing record') from exc
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.patch('/gold/holdings/{id}', response_model=HoldingResponse)
def patch_holding(id: UUID, body: HoldingPatch, user: User = Depends(get_asset_user),
                  db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    detail = db.get(GoldDetail,asset.id)
    if detail is None:
        raise HTTPException(404,'Gold holding not found')
    _check_held_in(detail.gold_type, body.held_in)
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
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.post('/gold/holdings/{id}/price-override', response_model=HoldingResponse, status_code=201)
def price_override(id: UUID, body: PriceOverrideIn, user: User = Depends(get_asset_user),
                   db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    if body.as_of > on or (asset.acquired_on and body.as_of < asset.acquired_on):
        raise HTTPException(422,'Value date must be between purchase and today')
    try:
        append(db,asset.id,ValuationIn(**body.model_dump(),entered_by=user.id))
        response = _holding_response(db,asset,on)
        db.commit()
        return response
    except (ValueError, ArithmeticError) as exc:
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
        maturity_notice = series.maturity_date - timedelta(days=max(0, get_setting(db, 'reminders.sgb_maturity_days', 60, on=on)))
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


@router.post('/gold/holdings/{id}/reminders', response_model=RemindersResponse)
def update_reminders(id: UUID, body: ReminderIn, user: User = Depends(get_asset_user),
                     db: Session = Depends(get_db), on: date = Depends(today_ist)):
    _asset(db,user.id,id)
    try:
        if body.kind == 'snooze':
            if body.date <= on:
                raise ValueError('Snooze date must be after today')
            if body.date > on + timedelta(days=365):
                raise ValueError('Snooze date cannot be more than a year away')
            asset_reminders.snooze(db,user.id,id,body.date)
        elif body.kind == 'sgb_early_exit_opt_in':
            asset_reminders.set_early_exit_opt_in(db,user.id,id,body.held)
        else:
            asset = asset_reminders._owned(db,user.id,id)
            state = asset_reminders._state(db,id,'redemption_asked')
            if state is None or state.value_date is not None:
                # A no answer records nothing against the holding, so it never needs a redemption price.
                if body.held:
                    proposal = redemption.propose(db,id,proposed_on=state.value_date if state else on)
                    if proposal is None:
                        raise ValueError('Redemption price is not available')
                    redemption.confirm(db,proposal,body.held,on)
                if state is None:
                    asset_reminders._put(db,asset,'redemption_asked',on)
                asset_reminders.mark_redemption_answered(db,user.id,id)
        response = reminders(id,user,db,on)
        db.commit()
        return response
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.post('/gold/holdings/{id}/payment-correction', response_model=HoldingResponse)
def payment_correction(id: UUID, body: PaymentCorrectionIn, user: User = Depends(get_asset_user),
                       db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    if body.as_of > on or asset.acquired_on is None or body.as_of < asset.acquired_on:
        raise HTTPException(422,'Payment date must be between purchase and today')
    try:
        cost_basis.correct_payment(db,id,amount_paid=body.amount_paid,as_of=body.as_of)
        response = _holding_response(db,asset,on)
        db.commit()
        return response
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.get('/gold/benchmark', response_model=BenchmarkResponse)
def gold_benchmark(scope: str = 'combined', user: User = Depends(get_asset_user),
                   db: Session = Depends(get_db), on: date = Depends(today_ist)):
    context = resolve_scope(db,user.id,scope)
    selected = selected_assets(db,user.id,context.member_ids,on)
    holdings = load_holdings(db,user.id,context.member_ids,on)
    excluded = sum(a.cost_basis_kind != 'purchase' or a.entry_precision == 'rough' for a,_ in selected)
    result = BenchmarkResponse(returns=benchmark.gold_returns(db,on),excluded_count=excluded)
    # Missing NAVs or rates must not silently turn a partial portfolio into a comparison.
    if len(holdings) != len(selected):
        return result
    family = performance.family_performance(holdings,on)
    result.family_xirr = family.xirr * 100 if family.xirr is not None else None
    current_rate = benchmark._rate(db,on)
    if current_rate is None:
        return result
    eligible = [h for h in holdings if h.cost_basis_kind == 'purchase' and h.entry_precision == 'exact']
    def rate_on(day: date) -> Decimal:
        rate = benchmark._rate(db,day)
        if rate is None:
            raise ValueError('Historical gold price is not available')
        return rate
    try:
        comparison = same_money.compare(holdings,on=on,current_rate=current_rate,rate_on=rate_on)
        if eligible and comparison.invested > ZERO:
            result.same_money = SameMoneyView(**{**vars(comparison),
                'xirr':comparison.xirr * 100 if comparison.xirr is not None else None,
                'excluded_count':excluded})
    except ValueError:
        pass
    opening_day = on.replace(day=1) - timedelta(days=1)
    opening_selected = selected_assets(db,user.id,context.member_ids,opening_day)
    opening = load_holdings(db,user.id,context.member_ids,opening_day)
    opening_rate = benchmark._rate(db,on.replace(day=1))
    if any(h.cost_basis_kind in {'purchase','estimated_from_rate'} and h.entry_precision == 'exact'
           for h in holdings) and len(opening) == len(opening_selected) and opening_rate is not None:
        month_flows = [f for h in holdings if h.cost_basis_kind in {'purchase','estimated_from_rate'}
            and h.entry_precision == 'exact' for f in h.flows if opening_day < f.flow_date <= on]
        capital = [f for f in month_flows if f.kind != 'income']
        contributions = -sum((amount for _,amount in to_cashflows(capital,None)),ZERO)
        income = sum((f.amount for f in month_flows if f.kind == 'income'),ZERO)
        change = same_money.this_month(
            opening_value=performance.family_performance(opening,opening_day).performance_value,
            closing_value=family.performance_value + income,net_contributions=contributions,
            opening_rate=opening_rate,closing_rate=current_rate)
        result.this_month = MonthView(**vars(change))
        payload = same_money.gold_payload(db, on=on, change=change)
        if result.same_money is not None and payload is not None:
            result.same_money = SameMoneyView(**{
                **result.same_money.model_dump(), **payload.model_dump()})
    return result


def _require_member(db: Session, user_id: UUID, member_id: UUID) -> None:
    if member_id not in _members(db,user_id):
        raise HTTPException(404,'Household member not found')


def _rough_prompts(db: Session, user_id: UUID, member_id: UUID) -> RoughPromptsResponse:
    return RoughPromptsResponse(prompts=[RoughPromptView(**vars(p))
        for p in rough_entry.prompts(db,user_id=user_id,member_id=member_id)])


@router.post('/gold/quick-capture', response_model=HoldingResponse, status_code=201)
def capture_gold(body: QuickCaptureIn, user: User = Depends(get_asset_user),
                 db: Session = Depends(get_db), on: date = Depends(today_ist)):
    _require_member(db,user.id,body.member_id)
    try:
        asset = quick_capture.capture(db,user_id=user.id,member_id=body.member_id,grams=body.grams)
        db.flush()
        response = _holding_response(db,asset,on)
        db.commit()
        return response
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.get('/gold/rough-prompts', response_model=RoughPromptsResponse)
def rough_prompts(member_id: UUID, user: User = Depends(get_asset_user), db: Session = Depends(get_db)):
    _require_member(db,user.id,member_id)
    return _rough_prompts(db,user.id,member_id)


@router.post('/gold/rough-refine', response_model=RoughPromptsResponse)
def refine_rough(body: RoughRefineIn, user: User = Depends(get_asset_user), db: Session = Depends(get_db)):
    _require_member(db,user.id,body.member_id)
    try:
        rough_entry.refine(db,user_id=user.id,**body.model_dump())
        response = _rough_prompts(db,user.id,body.member_id)
        db.commit()
        return response
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.post('/gold/locker', response_model=LockerResponse, status_code=201)
def save_locker(body: LockerIn, user: User = Depends(get_asset_user),
                db: Session = Depends(get_db), on: date = Depends(today_ist)):
    for member_id in {p.member_id for p in body.pieces} | body.refinement.keys():
        _require_member(db,user.id,member_id)
    if any(p.acquired_on is not None and p.acquired_on > on for p in body.pieces):
        raise HTTPException(422,'Purchase date cannot be in the future')
    try:
        assets = locker.save_bulk(db,user_id=user.id,**body.model_dump(exclude={'pieces'}),pieces=body.pieces)
        db.flush()
        response = LockerResponse(holdings=[_holding_response(db,a,on) for a in assets])
        db.commit()
        return response
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.get('/gold/schemes', response_model=SchemesResponse)
def scheme_search(q: Annotated[str, Query(max_length=100)] = '', user: User = Depends(get_asset_user),
                  db: Session = Depends(get_db), on: date = Depends(today_ist)):
    query = q.strip().casefold()
    # Cheap SQL superset of the gold rules (a gold category or the word gold in the name), so the
    # Python classifier only sees plausible rows instead of every scheme.
    schemes = db.scalars(select(Scheme).where(or_(Scheme.name.ilike('%gold%'),
        Scheme.sebi_category.ilike('%gold%'))).order_by(Scheme.name,Scheme.id))
    quote = EtfDerivedProvider(db).rate('gold','24k',on)
    rows = []
    for scheme in schemes:
        if query not in scheme.name.casefold() or classify_fund(scheme.sebi_category,scheme.name).asset_class != AssetClass.GOLD:
            continue
        nav = db.scalar(select(NavHistory).where(NavHistory.scheme_id == scheme.id,NavHistory.date <= on)
            .order_by(NavHistory.date.desc()).limit(1))
        rows.append(SchemeView(scheme_id=scheme.id,name=scheme.name,
            nav=nav.nav if nav else None,nav_date=nav.date if nav else None,
            gram_factor=nav.nav / quote.price_per_g if nav and quote and quote.price_per_g > ZERO else None))
        if len(rows) == 20:
            break
    return SchemesResponse(schemes=rows)


def _split_detail(db: Session, asset: Asset) -> GoldDetail:
    detail = db.get(GoldDetail,asset.id)
    if detail is None or detail.gold_type not in {'etf','fund'} or detail.scheme_id is None:
        raise HTTPException(422,'An ETF or gold fund holding is required')
    return detail


def _split_view(db: Session, asset: Asset, detail: GoldDetail, on: date) -> SplitsResponse:
    actions = list(db.scalars(select(SchemeCorporateAction).where(
        SchemeCorporateAction.scheme_id == detail.scheme_id,SchemeCorporateAction.action_date <= on)
        .order_by(SchemeCorporateAction.action_date,SchemeCorporateAction.id)))
    flows = _flows(db,asset,on)
    # Only actions with a visible adjustment row actually touched this holding.
    adjusted = {a.action_date:a for a in actions if a.confirmed_at is not None
        and any(f.flow_date == a.action_date and f.item_label and
                f.item_label.startswith('Units adjusted for ') for f in flows)}
    def later_factor(day: date, *, include_day: bool = False) -> Decimal:
        factor = Decimal('1')
        for action_day, action in adjusted.items():
            if action_day > day or (include_day and action_day == day):
                factor *= Decimal(action.ratio_num) / action.ratio_den
        return factor
    rows = []
    for flow in flows:
        action = adjusted.get(flow.flow_date)
        if action and flow.item_label and flow.item_label.startswith('Units adjusted for '):
            prior_units = sum(((f.quantity or ZERO) *
                (-1 if f.kind in {'sale','redemption','exchange_out'} else 1)
                for f in flows if f.flow_date < action.action_date and f.quantity is not None),ZERO)
            prior_units /= later_factor(action.action_date,include_day=True)
            added = prior_units * (Decimal(action.ratio_num) / action.ratio_den - 1)
            rows.append(SplitRowView(date=flow.flow_date,label=flow.item_label,units=added,
                note='added by Unifolio, not by you'))
        elif flow.quantity is not None:
            units = flow.quantity / later_factor(flow.flow_date)
            rows.append(SplitRowView(date=flow.flow_date,label=flow.item_label or flow.kind.capitalize(),
                units=units,price=flow.amount / units if units else None,amount=flow.amount))
    units = quantity(detail,flows)
    invested = performance.cost_totals(flows)[0]
    banner = ''
    if adjusted:
        latest = adjusted[max(adjusted)]
        scheme = db.get(Scheme,detail.scheme_id)
        day = latest.action_date
        banner = (f'{scheme.name} changed its unit size {latest.ratio_num} for {latest.ratio_den} on '
            f'{day.day} {day:%b %Y}. We adjusted the units you typed so your value stays right. '
            'Your invested amount did not change.')
    return SplitsResponse(banner=banner,rows=rows,total_units=units,average_price=invested / units if units else ZERO,
        total_amount=invested,proposals=[SplitProposalView(id=a.id,date=a.action_date,ratio_num=a.ratio_num,
            ratio_den=a.ratio_den,confirmed=a.confirmed_at is not None) for a in actions])


@router.get('/gold/holdings/{id}/splits', response_model=SplitsResponse)
def holding_splits(id: UUID, user: User = Depends(get_asset_user),
                   db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    detail = _split_detail(db,asset)
    try:
        splits.propose(db,scheme_id=detail.scheme_id,on=on)
        response = _split_view(db,asset,detail,on)
        # A GET never writes: the detected proposal is shown from this transaction and then discarded.
        db.rollback()
        return response
    except (ValueError, ArithmeticError) as exc:
        db.rollback()
        raise HTTPException(422,str(exc)) from exc


@router.post('/gold/holdings/{id}/splits/confirm', response_model=SplitsResponse)
def confirm_holding_split(id: UUID, body: SplitConfirmIn, user: User = Depends(get_asset_user),
                          db: Session = Depends(get_db), on: date = Depends(today_ist)):
    asset = _asset(db,user.id,id)
    detail = _split_detail(db,asset)
    action = db.scalar(select(SchemeCorporateAction).where(SchemeCorporateAction.id == body.action_id,
        SchemeCorporateAction.scheme_id == detail.scheme_id,SchemeCorporateAction.action_date <= on))
    if action is None:
        raise HTTPException(404,'Split proposal not found')
    # Spec 12.B.1: only a separate admin session may confirm a global corporate action.
    if action.confirmed_at is None:
        raise HTTPException(403,'Split confirmation requires the admin site')
    return _split_view(db,asset,detail,on)
