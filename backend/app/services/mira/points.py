"""Circle to ask (C9): explain a circled range on one of the five time-series charts."""
from __future__ import annotations

import asyncio
import calendar
import time as clock
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.real_estate import property_view
from app.core.decimal_utils import quantize_amount
from app.models.assets import (
    Asset,
    AssetCashFlow,
    AssetLiability,
    AssetOwner,
    AssetValuation,
    LiabilityBalance,
    PropertyDetail,
)
from app.models.enums import BenchmarkIndex, Relationship, TransactionType
from app.models.folio import Folio
from app.models.mira import MiraThread, MiraTurn
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.snapshots import _prepare_months, _walk_months
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES, net_signed_flows
from app.services.explore.growth import growth as explore_growth_series
from app.services.fund_page.peers import category_series
from app.services.fund_page.performance import period_series
from app.services.home.context import HomeInputs, ScopeContext, load_home_inputs
from app.services.home.movers import load_sector_weights
from app.services.home.series import build_value_series
from app.services.home.wealth import _period_flows, build_wealth_series
from app.services.mira.errors import MiraError
from app.services.mira.money_map import build_map, touches
from app.services.mira.money_text import day, percent, rupees
from app.services.mira.receipts import save_receipt
from app.services.mira.schemas import (
    ChartBlock,
    Chip,
    FigureBlock,
    Next,
    NextBlock,
    Point,
    ReceiptAction,
    Row,
    RowsBlock,
    SentenceBlock,
    Tone,
    Turn,
)
from app.services.mira.skills.base import Figure, MemberIn, SkillContext, SkillResult, scope_for
from app.services.mira.templates.common import TEXTS as COMMON_TEXTS
from app.services.mira.templates.doing import TEXTS as DOING_TEXTS
from app.services.mira.world.events import IST, WorldEvent, events_since
from app.services.news.normalise import sector_key
from app.services.real_estate import ownership
from app.services.settings import flag_enabled

_MAX_YEARS = 40
_SWITCHES = (TransactionType.SWITCH_IN, TransactionType.SWITCH_OUT)
_ALL_TEXTS = {**COMMON_TEXTS, **DOING_TEXTS}

_HOME_PERIODS = ('1D', '1W', '1M', '1Y', 'custom')
_ALL_PERIODS = ('all', 'All')
_FUND_PERIODS = ('1M', '3M', '6M', '1Y', '3Y', '5Y', 'All')
_EXPLORE_PERIODS = ('1M', '3M', '6M', '1Y', '3Y', '5Y', '10Y', 'max')


@dataclass(frozen=True)
class ChartSource:
    key: str
    series: tuple[str, ...]
    date_granularity: Literal['day', 'month']
    requires_scheme: bool = False
    allows_unheld: bool = False


CHARTS: dict[str, ChartSource] = {
    'home_wealth': ChartSource('home_wealth', ('value',), 'day'),
    'performance': ChartSource('performance', ('value',), 'month'),
    'property_growth': ChartSource('property_growth', ('gross', 'net'), 'day', requires_scheme=True),
    'fund_growth': ChartSource('fund_growth', ('fund', 'benchmark', 'category', 'peer_median'), 'day', requires_scheme=True),
    'explore_growth': ChartSource('explore_growth', ('fund', 'benchmark'), 'day', requires_scheme=True, allows_unheld=True),
}


@dataclass(frozen=True)
class _SeriesData:
    points: tuple[tuple[date, Decimal], ...]
    unit: Literal['inr', 'pct']
    parts: tuple[tuple[str, Decimal], ...]
    flows: Decimal | None
    is_own_money: bool
    scheme_id: UUID | None = None
    is_property: bool = False


def _text(ctx: SkillContext, key: str, **slots) -> str:
    entry = _ALL_TEXTS.get(key)
    if not entry or ctx.language not in entry:
        raise KeyError(f'Missing template key: {key} ({ctx.language})')
    return entry[ctx.language][0].format(**slots)


def _tone(value: Decimal) -> Tone:
    if value > 0:
        return 'up'
    if value < 0:
        return 'down'
    return 'plain'


def _parse_date(raw: date | str, granularity: Literal['day', 'month'], language: str) -> date:
    if isinstance(raw, date):
        return raw
    text = raw.strip()
    try:
        if len(text) == 7:
            year_s, month_s = text.split('-')
            year, month = int(year_s), int(month_s)
            last_day = calendar.monthrange(year, month)[1]
            return date(year, month, last_day if granularity == 'month' else 1)
        parsed = date.fromisoformat(text)
        if granularity == 'month':
            return date(parsed.year, parsed.month, calendar.monthrange(parsed.year, parsed.month)[1])
        return parsed
    except (ValueError, TypeError):
        raise MiraError('not_found', language) from None


def _validate_range(start: date, end: date, language: str) -> None:
    if start > end:
        raise MiraError('not_found', language)
    if (end - start).days > _MAX_YEARS * 365 + 10:
        raise MiraError('not_found', language)


def _trim_to_data(
    points: tuple[tuple[date, Decimal], ...],
    start: date,
    end: date,
    language: str,
) -> tuple[date, date, date | None, date | None]:
    if not points:
        raise MiraError('not_found', language)
    data_start, data_end = points[0][0], points[-1][0]
    if start > data_end or end < data_start:
        raise MiraError('not_found', language)
    if start < data_start and end > data_end:
        raise MiraError('not_found', language)
    starts_date = data_start if start < data_start else None
    trimmed_date = data_end if end > data_end else None
    eff_start = max(start, data_start)
    eff_end = min(end, data_end)
    return eff_start, eff_end, starts_date, trimmed_date


def _pick_point(points: tuple[tuple[date, Decimal], ...], target: date, *, at_or_before: bool) -> tuple[date, Decimal]:
    if at_or_before:
        return next((pt for pt in reversed(points) if pt[0] <= target), points[0])
    return next((pt for pt in points if pt[0] >= target), points[-1])


def _switches_on_the_way(db: Session, scope: ScopeContext, start_eff: date, end_eff: date) -> Decimal:
    rows = db.scalars(
        select(Transaction)
        .join(Folio, Folio.id == Transaction.folio_id)
        .where(
            Folio.household_member_id.in_(scope.member_ids),
            Transaction.type.in_(_SWITCHES),
            Transaction.date > start_eff,
            Transaction.date <= end_eff,
        )
    ).all()
    return -sum(
        (signed for _, signed in net_signed_flows(list(rows), frozenset({TransactionType.SWITCH_IN}))),
        Decimal('0'),
    )


def _has_unknown_mf_flows(db: Session, scope: ScopeContext, start_eff: date, end_eff: date) -> bool:
    rows = db.scalars(
        select(Transaction)
        .join(Folio, Folio.id == Transaction.folio_id)
        .where(
            Folio.household_member_id.in_(scope.member_ids),
            Transaction.type.in_(_FUND_RELEVANT_TYPES | {TransactionType.OPENING_BALANCE}),
            Transaction.date > start_eff,
            Transaction.date <= end_eff,
        )
    ).all()
    for row in rows:
        if row.amount is None:
            return True
        if row.type == TransactionType.OPENING_BALANCE and row.units > 0 and row.amount == 0:
            return True
    return False


def _fund_parts_home(
    ctx: SkillContext,
    inputs: HomeInputs,
    start_pt: date,
    end_pt: date,
    total_change: Decimal,
) -> tuple[tuple[str, Decimal], ...]:
    other_label = _text(ctx, 'circle.other')
    parts: list[tuple[str, Decimal]] = []
    for fund in inputs.funds:
        series = build_value_series(
            {fund.scheme_id: fund.units_timeline},
            {fund.scheme_id: fund.navs},
            [start_pt, end_pt],
        )
        if not series.points:
            continue
        start_val = series.points[0].value if series.points[0].date == start_pt else Decimal('0')
        end_val = series.points[-1].value if series.points[-1].date == end_pt else Decimal('0')
        diff = quantize_amount(end_val - start_val)
        if diff != 0:
            parts.append((fund.name, diff))
    parts.sort(key=lambda item: abs(item[1]), reverse=True)
    if len(parts) > 5:
        kept = parts[:5]
        rest = quantize_amount(total_change - sum((val for _, val in kept), Decimal('0')))
        if rest != 0:
            kept.append((other_label, rest))
        return tuple(kept)
    remainder = quantize_amount(total_change - sum((val for _, val in parts), Decimal('0')))
    if remainder != 0 and parts:
        parts.append((other_label, remainder))
    return tuple(parts)


def _load_home_wealth(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
    period: str,
) -> tuple[_SeriesData, date, date, date | None, date | None]:
    if period not in _HOME_PERIODS:
        raise MiraError('failed', ctx.language)
    if period == 'custom':
        nav_start = min(start, ctx.today) - timedelta(days=15)
    elif period == '1Y':
        nav_start = ctx.today - timedelta(days=373)
    elif period == '1M':
        nav_start = ctx.today - timedelta(days=38)
    else:
        nav_start = ctx.today - timedelta(days=15)

    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=nav_start, view='fund'))

    bench_index: BenchmarkIndex | None = None
    if series != 'value':
        try:
            bench_index = BenchmarkIndex(series)
        except ValueError:
            raise MiraError('not_found', ctx.language) from None

    max_end = inputs.nav_as_of or ctx.today
    custom = None
    if period == 'custom':
        probe_end = min(end, max_end)
        if start > probe_end:
            raise MiraError('not_found', ctx.language)
        custom = (start, probe_end)

    wealth = build_wealth_series(
        ctx.db,
        scope,
        inputs,
        today=ctx.today,
        period=period,
        custom=custom,
        benchmarks=(bench_index,) if bench_index else (),
    )
    if bench_index is not None:
        if not wealth.benchmark_series or not wealth.benchmark_series[0].available:
            raise MiraError('not_found', ctx.language)
        raw_pts = tuple(wealth.benchmark_series[0].points)
        eff_start, eff_end, starts_date, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
        s_pt = _pick_point(raw_pts, eff_start, at_or_before=True)
        e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
        return (
            _SeriesData(raw_pts, 'pct', (), None, False),
            s_pt[0],
            e_pt[0],
            starts_date,
            trimmed,
        )

    raw_pts = tuple((pt.date, pt.value) for pt in wealth.points)
    eff_start, eff_end, starts_date, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=True)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)

    if s_pt[0] == e_pt[0]:
        return (
            _SeriesData(raw_pts, 'inr', (), Decimal('0'), True),
            s_pt[0],
            e_pt[0],
            starts_date,
            trimmed,
        )

    if _has_unknown_mf_flows(ctx.db, scope, s_pt[0], e_pt[0]):
        new_money: Decimal | None = None
    else:
        ranged = build_wealth_series(
            ctx.db,
            scope,
            inputs,
            today=ctx.today,
            period='custom',
            custom=(s_pt[0], e_pt[0]),
        )
        moving = _switches_on_the_way(ctx.db, scope, s_pt[0], e_pt[0])
        new_money = quantize_amount(ranged.net_contributions - moving)

    total_change = quantize_amount(e_pt[1] - s_pt[1])
    parts = _fund_parts_home(ctx, inputs, s_pt[0], e_pt[0], total_change)
    return (
        _SeriesData(raw_pts, 'inr', parts, new_money, True),
        s_pt[0],
        e_pt[0],
        starts_date,
        trimmed,
    )


def _load_performance(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
    period: str,
) -> tuple[_SeriesData, date, date, date | None, date | None]:
    if period not in _ALL_PERIODS:
        raise MiraError('failed', ctx.language)
    if series != 'value':
        raise MiraError('not_found', ctx.language)
    last_month = ctx.today.replace(day=1) - timedelta(days=1)
    by_month: dict[date, Decimal] = {}
    fund_month_vals: dict[date, dict[str, Decimal]] = {}
    for member_id in scope.member_ids:
        prepared = asyncio.run(_prepare_months(ctx.db, member_id, warm=False, through=last_month))
        if prepared is None:
            continue
        for month_end, valued, _ in _walk_months(prepared, last_month):
            month_total = quantize_amount(sum((row.value for _, row in valued), Decimal('0')))
            by_month[month_end] = by_month.get(month_end, Decimal('0')) + month_total
            fmap = fund_month_vals.setdefault(month_end, {})
            for _, row in valued:
                fmap[row.scheme_name] = fmap.get(row.scheme_name, Decimal('0')) + quantize_amount(row.value)

    raw_pts = tuple(sorted(by_month.items()))
    eff_start, eff_end, starts_date, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    if s_pt[0] == e_pt[0]:
        flows: Decimal | None = Decimal('0')
    elif _has_unknown_mf_flows(ctx.db, scope, s_pt[0], e_pt[0]):
        flows = None
    else:
        rows = [tuple(row) for row in ctx.db.execute(
            select(Transaction, Folio.scheme_id)
            .join(Folio, Folio.id == Transaction.folio_id)
            .where(
                Folio.household_member_id.in_(scope.member_ids),
                Transaction.type.in_(_FUND_RELEVANT_TYPES | {TransactionType.OPENING_BALANCE}),
                Transaction.date > s_pt[0],
                Transaction.date <= e_pt[0],
            )
        )]
        # An opening balance comes in at that day's price, by the same rule as Home, never at its old cost.
        opening = {scheme for row, scheme in rows if row.type == TransactionType.OPENING_BALANCE}
        prices: dict[UUID, list[tuple[date, Decimal]]] = {}
        for scheme, on, nav in ctx.db.execute(
            select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav)
            .where(NavHistory.scheme_id.in_(opening), NavHistory.date <= e_pt[0])
            .order_by(NavHistory.date)
        ):
            prices.setdefault(scheme, []).append((on, nav))
        flows = quantize_amount(sum((amount for _, amount in _period_flows(rows, prices)), Decimal('0')))

    total_change = quantize_amount(e_pt[1] - s_pt[1])
    s_funds = fund_month_vals.get(s_pt[0], {})
    e_funds = fund_month_vals.get(e_pt[0], {})
    parts_list: list[tuple[str, Decimal]] = []
    for name in sorted(s_funds.keys() | e_funds.keys()):
        diff = quantize_amount(e_funds.get(name, Decimal('0')) - s_funds.get(name, Decimal('0')))
        if diff != 0:
            parts_list.append((name, diff))
    parts_list.sort(key=lambda item: abs(item[1]), reverse=True)
    remainder = quantize_amount(total_change - sum((val for _, val in parts_list), Decimal('0')))
    if remainder != 0 and parts_list:
        parts_list.append((_text(ctx, 'circle.other'), remainder))

    return (
        _SeriesData(raw_pts, 'inr', tuple(parts_list), flows, True),
        s_pt[0],
        e_pt[0],
        starts_date,
        trimmed,
    )


def _load_property_growth(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
    period: str,
    scheme_id: UUID | None,
) -> tuple[_SeriesData, date, date, date | None, date | None]:
    if period not in _ALL_PERIODS:
        raise MiraError('failed', ctx.language)
    if not flag_enabled(ctx.db, 'real_estate', account_id=ctx.user.id):
        raise MiraError('not_found', ctx.language)
    if scheme_id is None or series not in ('gross', 'net'):
        raise MiraError('not_found', ctx.language)
    asset = ctx.db.scalar(
        select(Asset)
        .join(AssetOwner, AssetOwner.asset_id == Asset.id)
        .where(
            Asset.id == scheme_id,
            Asset.user_id == ctx.user.id,
            Asset.asset_class == 'real_estate',
            Asset.status == 'active',
            AssetOwner.household_member_id.in_(scope.member_ids),
        )
        .limit(1)
    )
    if asset is None:
        raise MiraError('not_found', ctx.language)
    detail = ctx.db.get(PropertyDetail, asset.id)
    if detail is not None and detail.possession_status == 'under_construction':
        raise MiraError('not_found', ctx.language)

    all_dates: set[date] = {ctx.today}
    for model, col in ((AssetValuation, AssetValuation.as_of), (AssetCashFlow, AssetCashFlow.flow_date)):
        all_dates.update(ctx.db.scalars(select(col).where(model.asset_id == asset.id, col <= ctx.today)))
    all_dates.update(
        ctx.db.scalars(
            select(LiabilityBalance.as_on)
            .join(AssetLiability, AssetLiability.id == LiabilityBalance.liability_id)
            .where(AssetLiability.asset_id == asset.id, LiabilityBalance.as_on <= ctx.today)
        )
    )

    candidate_dates = sorted(
        d for d in all_dates
        if d <= ctx.today and (asset.acquired_on is None or d >= asset.acquired_on)
    )
    totals: list[tuple[date, Decimal]] = []
    member_list = list(scope.member_ids)
    for day_val in candidate_dates:
        view = property_view(ctx.db, asset, member_list, day_val)
        val = view.current_value if series == 'gross' else view.net_value
        if val is not None:
            totals.append((day_val, quantize_amount(val)))

    raw_pts = tuple(totals)
    eff_start, eff_end, starts_date, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    if s_pt[0] == e_pt[0]:
        flows: Decimal | None = Decimal('0')
    elif asset.cost_basis_kind == 'unknown' or asset.entry_precision != 'exact':
        flows = None
    elif series == 'net' and ctx.db.scalar(select(AssetLiability.id).where(AssetLiability.asset_id == asset.id).limit(1)):
        # Paying back a loan raises this line without any movement of the price.
        flows = None
    else:
        owner_fraction = (
            sum(
                (o.share_pct for o in ownership.load(ctx.db, asset).owners if o.household_member_id in member_list),
                Decimal('0'),
            )
            / Decimal('100')
        )
        cash_flows = ctx.db.scalars(
            select(AssetCashFlow).where(
                AssetCashFlow.asset_id == asset.id,
                AssetCashFlow.flow_date > s_pt[0],
                AssetCashFlow.flow_date <= e_pt[0],
                AssetCashFlow.kind.in_(['purchase', 'capital_cost', 'sale']),
            )
        ).all()
        flow_sum = Decimal('0')
        for cf in cash_flows:
            charges = cf.charges or Decimal('0')
            if cf.kind == 'sale':
                flow_sum -= (cf.amount - charges)
            else:
                flow_sum += (cf.amount + charges)
        flows = quantize_amount(flow_sum * owner_fraction)

    diff = quantize_amount(e_pt[1] - s_pt[1])
    parts = ((asset.name, diff),) if diff != 0 else ()
    return (
        _SeriesData(raw_pts, 'inr', parts, flows, True, scheme_id=asset.id, is_property=True),
        s_pt[0],
        e_pt[0],
        starts_date,
        trimmed,
    )


def _load_fund_growth(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
    period: str,
    scheme_id: UUID | None,
) -> tuple[_SeriesData, date, date, date | None, date | None]:
    if period not in _FUND_PERIODS:
        raise MiraError('failed', ctx.language)
    if scheme_id is None or series not in ('fund', 'benchmark', 'category', 'peer_median'):
        raise MiraError('not_found', ctx.language)
    scheme = ctx.db.get(Scheme, scheme_id)
    if scheme is None:
        raise MiraError('not_found', ctx.language)
    held = ctx.db.scalar(
        select(Folio.id)
        .where(Folio.household_member_id.in_(scope.member_ids), Folio.scheme_id == scheme_id)
        .limit(1)
    )
    if held is None:
        raise MiraError('not_found', ctx.language)

    if series == 'category':
        cat = asyncio.run(category_series(ctx.db, scheme, period, ctx.today))
        if getattr(cat, 'status', None) == 'unavailable' or not hasattr(cat, 'points'):
            raise MiraError('not_found', ctx.language)
        raw_pts = tuple((pt.date, Decimal(pt.pct)) for pt in cat.points)
    else:
        perf = asyncio.run(period_series(ctx.db, scheme, period, ctx.today))
        if getattr(perf, 'status', None) == 'unavailable' or not hasattr(perf, 'fund'):
            raise MiraError('not_found', ctx.language)
        if series == 'fund':
            pts = perf.fund
        elif series == 'benchmark':
            pts = perf.benchmark or []
        else:
            pts = perf.peer_median.points if perf.peer_median else []
        raw_pts = tuple((pt.date, Decimal(pt.pct)) for pt in pts)

    eff_start, eff_end, starts_date, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    return (
        _SeriesData(raw_pts, 'pct', (), None, False, scheme_id=scheme_id),
        s_pt[0],
        e_pt[0],
        starts_date,
        trimmed,
    )


def _load_explore_growth(
    ctx: SkillContext,
    series: str,
    start: date,
    end: date,
    period: str,
    scheme_id: UUID | None,
) -> tuple[_SeriesData, date, date, date | None, date | None]:
    if period not in _EXPLORE_PERIODS:
        raise MiraError('failed', ctx.language)
    if scheme_id is None or series not in ('fund', 'benchmark'):
        raise MiraError('not_found', ctx.language)
    scheme = ctx.db.get(Scheme, scheme_id)
    if scheme is None:
        raise MiraError('not_found', ctx.language)
    now_dt = datetime.combine(ctx.today, time.min, tzinfo=timezone.utc)
    resp = explore_growth_series(ctx.db, scheme_id, period, now=now_dt)
    if resp.status != 'ready':
        raise MiraError('not_found', ctx.language)
    raw_pts = tuple(
        (pt.date, Decimal(pt.fund if series == 'fund' else pt.benchmark))
        for pt in resp.points
        if (pt.fund if series == 'fund' else pt.benchmark) is not None
    )
    eff_start, eff_end, starts_date, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    return (
        _SeriesData(raw_pts, 'inr', (), None, False, scheme_id=scheme_id),
        s_pt[0],
        e_pt[0],
        starts_date,
        trimmed,
    )


def _has_child_holding(ctx: SkillContext, whole_family: bool, data: _SeriesData) -> bool:
    if not whole_family or not data.is_own_money:
        return False
    child_ids = ctx.db.scalars(
        select(HouseholdMember.id).where(
            HouseholdMember.user_id == ctx.user.id,
            HouseholdMember.relationship == Relationship.CHILD,
        )
    ).all()
    if not child_ids:
        return False
    if data.is_property:
        if data.scheme_id is None:
            return False
        return (
            ctx.db.scalar(
                select(AssetOwner.id)
                .where(AssetOwner.asset_id == data.scheme_id, AssetOwner.household_member_id.in_(child_ids))
                .limit(1)
            )
            is not None
        )
    return (
        ctx.db.scalar(
            select(Folio.id)
            .where(Folio.household_member_id.in_(child_ids))
            .limit(1)
        )
        is not None
    )


def _matching_events(
    ctx: SkillContext,
    scope: ScopeContext,
    data: _SeriesData,
    start_pt: date,
    end_pt: date,
) -> list[WorldEvent]:
    since_dt = datetime.combine(start_pt, time.min, tzinfo=IST).astimezone(timezone.utc)
    candidates = [
        ev for ev in events_since(ctx.db, since_dt)
        if start_pt <= ev.starts_at.astimezone(IST).date() <= end_pt
    ]
    if not candidates:
        return []

    matched: list[WorldEvent] = []
    if data.is_own_money:
        if data.is_property:
            for ev in candidates:
                if any(tag.get('kind') == 'asset_class' and tag.get('key') == 'real_estate' for tag in ev.main_tags):
                    matched.append(ev)
                    if len(matched) == 2:
                        break
            return matched
        # One map per adult: the map of the whole family would count the children too.
        money_maps = [build_map(ctx.db, ctx.user, mid, ctx.today) for mid in scope.member_ids]
        for ev in candidates:
            if any(touches(ev, money_map) is not None for money_map in money_maps):
                matched.append(ev)
                if len(matched) == 2:
                    break
        return matched

    if data.scheme_id is not None:
        weights = load_sector_weights(ctx.db, {data.scheme_id}, ctx.today).get(data.scheme_id, {})
        fund_sectors = {key for raw in weights if (key := sector_key(raw)) is not None}
        scheme_str = str(data.scheme_id)
        for ev in candidates:
            if any(
                (tag.get('kind') == 'fund' and str(tag.get('key')) == scheme_str)
                or (tag.get('kind') == 'sector' and str(tag.get('key')) in fund_sectors)
                for tag in ev.main_tags
            ):
                matched.append(ev)
                if len(matched) == 2:
                    break
    return matched


def explain_range(
    ctx: SkillContext,
    chart: str,
    series: str,
    start: date | str,
    end: date | str,
    *,
    period: str | None = None,
    member_id: UUID | None = None,
    scheme_id: UUID | None = None,
    thread_id: UUID | None = None,
) -> Turn:
    started = clock.monotonic()
    if period is None:
        raise MiraError('failed', ctx.language)
    spec = CHARTS.get(chart)
    if spec is None:
        raise MiraError('not_found', ctx.language)
    scope = scope_for(ctx, MemberIn(member_id=member_id))
    start_d = _parse_date(start, spec.date_granularity, ctx.language)
    end_d = _parse_date(end, spec.date_granularity, ctx.language)
    _validate_range(start_d, end_d, ctx.language)

    if chart == 'home_wealth':
        data, s_pt, e_pt, starts_date, trimmed = _load_home_wealth(ctx, scope, series, start_d, end_d, period)
    elif chart == 'performance':
        data, s_pt, e_pt, starts_date, trimmed = _load_performance(ctx, scope, series, start_d, end_d, period)
    elif chart == 'property_growth':
        data, s_pt, e_pt, starts_date, trimmed = _load_property_growth(ctx, scope, series, start_d, end_d, period, scheme_id)
    elif chart == 'fund_growth':
        data, s_pt, e_pt, starts_date, trimmed = _load_fund_growth(ctx, scope, series, start_d, end_d, period, scheme_id)
    else:
        data, s_pt, e_pt, starts_date, trimmed = _load_explore_growth(ctx, series, start_d, end_d, period, scheme_id)

    point_map = dict(data.points)
    start_val = point_map[s_pt]
    end_val = point_map[e_pt]
    if chart == 'explore_growth':
        # This line is the growth of ₹10,000, so rupees would look like the reader's own money.
        change = ((end_val / start_val - Decimal('1')) * Decimal('100')).quantize(
            Decimal('0.1'), rounding=ROUND_HALF_UP) if start_val > 0 else Decimal('0')
        fig_text = percent(change)
        share_pct = change
    elif data.unit == 'inr':
        change = quantize_amount(end_val - start_val)
        fig_text = rupees(change)
        denom = max(abs(start_val), abs(end_val))
        if denom > 0:
            raw_pct = (abs(change) / denom) * Decimal('100')
            share_pct = min(Decimal('100.0'), raw_pct.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))
        else:
            share_pct = Decimal('0')
    else:
        base = Decimal('1') + start_val / Decimal('100')
        if base > 0:
            change = (((Decimal('1') + end_val / Decimal('100')) / base - Decimal('1')) * Decimal('100')).quantize(
                Decimal('0.1'), rounding=ROUND_HALF_UP
            )
        else:
            change = Decimal('0')
        fig_text = percent(change)
        share_pct = change

    tone = _tone(change)
    s_label = day(s_pt, ctx.language, year=s_pt.year != ctx.today.year)
    e_label = day(e_pt, ctx.language, year=e_pt.year != ctx.today.year)

    blocks: list = [
        ChartBlock(
            plain=_text(ctx, 'statement.period', since=s_label, until=e_label),
            type='chart',
            chart='line',
            points=[Point(x=s_label, y='range'), Point(x=e_label, y='range')],
        )
    ]

    if starts_date is not None:
        starts_text = _text(ctx, 'circle.starts', date=day(starts_date, ctx.language))
        blocks.append(SentenceBlock(plain=starts_text, type='sentence', text=starts_text))

    if trimmed is not None:
        trimmed_text = _text(ctx, 'circle.trimmed', date=day(trimmed, ctx.language))
        blocks.append(SentenceBlock(plain=trimmed_text, type='sentence', text=trimmed_text))

    if s_pt == e_pt:
        summary_text = _text(ctx, 'circle.same_day', date=s_label)
    elif data.is_own_money:
        summary_text = _text(ctx, 'circle.range_summary', start=s_label, end=e_label)
    else:
        summary_text = _text(ctx, 'circle.growth_summary', start=s_label, end=e_label)
    blocks.append(SentenceBlock(plain=summary_text, type='sentence', text=summary_text))

    blocks.append(FigureBlock(plain=fig_text, type='figure', value=fig_text, tone=tone))

    if data.is_own_money:
        if data.flows == 0 and s_pt != e_pt:
            moved_text = _text(ctx, 'circle.moved', share=percent(abs(share_pct)))
            blocks.append(SentenceBlock(plain=moved_text, type='sentence', text=moved_text))
        if data.parts:
            max_abs = max((abs(val) for _, val in data.parts), default=Decimal('1')) or Decimal('1')
            rows = [
                Row(
                    label=label,
                    value=rupees(val),
                    bar=float((abs(val) / max_abs * Decimal('100')).quantize(Decimal('1'), rounding=ROUND_HALF_UP)),
                    tone=_tone(val),
                )
                for label, val in data.parts
            ]
            blocks.append(
                RowsBlock(
                    plain=', '.join(f'{r.label} {r.value}' for r in rows),
                    type='rows',
                    style='bars',
                    rows=rows,
                )
            )
        if data.flows is None:
            unknown_text = _text(ctx, 'circle.purchase_unknown')
            blocks.append(SentenceBlock(plain=unknown_text, type='sentence', text=unknown_text))
        elif data.flows != 0:
            flow_text = _text(ctx, 'circle.flows', amount=rupees(abs(data.flows)))
            blocks.append(SentenceBlock(plain=flow_text, type='sentence', text=flow_text))
        elif s_pt != e_pt:
            flow_text = _text(ctx, 'circle.no_flows')
            blocks.append(SentenceBlock(plain=flow_text, type='sentence', text=flow_text))
    else:
        chart_note = _text(ctx, 'circle.not_own_money', start=s_label, end=e_label)
        blocks.append(SentenceBlock(plain=chart_note, type='sentence', text=chart_note))

    if _has_child_holding(ctx, member_id is None, data):
        child_text = _text(ctx, 'circle.child_left_out')
        blocks.append(SentenceBlock(plain=child_text, type='sentence', text=child_text))

    for ev in _matching_events(ctx, scope, data, s_pt, e_pt):
        ev_text = _text(ctx, 'circle.event_same_days', title=ev.title)
        blocks.append(SentenceBlock(plain=ev_text, type='sentence', text=ev_text))

    now_dt = datetime.now(timezone.utc)
    thread = ctx.db.scalar(
        select(MiraThread).where(
            MiraThread.id == thread_id,
            MiraThread.user_id == ctx.user.id,
            or_(MiraThread.expires_at.is_(None), MiraThread.expires_at > now_dt),
        )
    ) if thread_id is not None else None
    if thread is None:
        thread = MiraThread(user_id=ctx.user.id, saved=False, expires_at=now_dt + timedelta(hours=24))
        ctx.db.add(thread)
    thread.last_turn_at = now_dt
    ctx.db.flush()

    db_turn = MiraTurn(
        user_id=ctx.user.id,
        thread_id=thread.id,
        question_encrypted='',
        language=ctx.language,
        route_step='button',
        skill_keys=['circle.points'],
        outcome='answered',
        blocks=[],
    )
    ctx.db.add(db_turn)
    ctx.db.flush()

    owner_label = (
        ('आपका परिवार' if ctx.language == 'hi' else 'Family')
        if scope.member_id is None
        else scope.member_name
    )
    if not data.is_own_money:
        shown = ctx.db.get(Scheme, data.scheme_id)
        owner_label = shown.base_name or shown.name
    receipt_figures = [Figure('moved', change, 'inr' if data.is_own_money else 'pct', owner_label, period, e_pt)]
    if data.is_own_money and data.flows is not None:
        receipt_figures.append(Figure('new_money', data.flows, 'inr', owner_label, period, e_pt))
    receipt_result = SkillResult(
        figures=tuple(receipt_figures),
        rows={},
        missing=(),
        formula='circle.points',
        data_dates={'nav': e_pt},
        card=None,
    )
    receipt_id = save_receipt(ctx.db, db_turn, 'circle.points', receipt_result)

    working_label = _text(ctx, 'button.working')
    check_text = _text(ctx, 'check.prices', date=e_label)
    blocks.append(
        NextBlock(
            plain=working_label,
            type='next',
            style='foot',
            check=check_text,
            items=[Next(label=working_label, do=ReceiptAction(kind='receipt', id=receipt_id))],
        )
    )
    db_turn.blocks = [b.model_dump() for b in blocks]
    db_turn.duration_ms = max(0, int((clock.monotonic() - started) * 1000))
    ctx.db.flush()

    chips = [Chip(kind='page', key=chart, label=_text(ctx, f'circle.chip.{chart}'))]
    if data.is_own_money:
        chips.append(Chip(
            kind='person',
            key='family' if scope.member_id is None else str(scope.member_id),
            label=owner_label,
        ))

    return Turn(
        id=str(db_turn.id),
        thread_id=str(thread.id),
        language=ctx.language,
        question='',
        route='button',
        chips=chips,
        blocks=blocks,
        highlight=None,
        test_version=False,
    )
