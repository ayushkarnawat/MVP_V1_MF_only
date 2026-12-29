"""Circle to ask (C9): explain a circled range on one of the five time-series charts."""
from __future__ import annotations

import asyncio
import calendar
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import select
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
from app.models.enums import BenchmarkIndex, TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.services.dashboard.snapshots import _prepare_months, _walk_months
from app.services.dashboard.xirr import net_signed_flows
from app.services.explore.growth import growth as explore_growth_series
from app.services.fund_page.peers import category_series
from app.services.fund_page.performance import period_series
from app.services.home.context import HomeInputs, ScopeContext, load_home_inputs
from app.services.home.series import build_value_series
from app.services.home.wealth import build_wealth_series
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, percent, rupees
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
from app.services.mira.world.events import WorldEvent, events_since

_MAX_YEARS = 40
_SWITCHES = (TransactionType.SWITCH_IN, TransactionType.SWITCH_OUT)
_ALL_TEXTS = {**COMMON_TEXTS, **DOING_TEXTS}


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
    'property_growth': ChartSource('property_growth', ('gross', 'net'), 'day'),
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
    held_scheme_ids: frozenset[str]
    held_categories: frozenset[str]
    asset_tags: frozenset[str]


def _text(ctx: SkillContext, key: str, **slots) -> str:
    entry = _ALL_TEXTS.get(key)
    if entry and ctx.language in entry:
        return entry[ctx.language][0].format(**slots)
    return key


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
) -> tuple[date, date, date | None]:
    if not points:
        raise MiraError('not_found', language)
    data_start, data_end = points[0][0], points[-1][0]
    if start > data_end or end < data_start:
        raise MiraError('not_found', language)
    if start < data_start and end > data_end:
        raise MiraError('not_found', language)
    trimmed_date: date | None = None
    eff_start, eff_end = start, end
    if eff_end > data_end:
        eff_end = data_end
        trimmed_date = data_end
    if eff_start < data_start:
        eff_start = data_start
        if trimmed_date is None:
            trimmed_date = data_start
    return eff_start, eff_end, trimmed_date


def _pick_point(points: tuple[tuple[date, Decimal], ...], target: date, *, at_or_before: bool) -> tuple[date, Decimal]:
    if at_or_before:
        chosen = next((pt for pt in reversed(points) if pt[0] <= target), points[0])
        return chosen
    chosen = next((pt for pt in points if pt[0] >= target), points[-1])
    return chosen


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


def _fund_parts_home(inputs: HomeInputs, start_pt: date, end_pt: date, total_change: Decimal) -> tuple[tuple[str, Decimal], ...]:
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
            kept.append(('Other', rest))
        return tuple(kept)
    remainder = quantize_amount(total_change - sum((val for _, val in parts), Decimal('0')))
    if remainder != 0 and parts:
        parts.append(('Other', remainder))
    return tuple(parts)


def _load_home_wealth(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
) -> tuple[_SeriesData, date, date, date | None]:
    nav_start = min(start, ctx.today) - timedelta(days=15)
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=nav_start, view='fund'))
    held_ids = frozenset(str(f.scheme_id) for f in inputs.funds if f.units_timeline and f.units_timeline[-1][1] > 0)
    held_cats = frozenset(f.category for f in inputs.funds if f.category)

    bench_index: BenchmarkIndex | None = None
    if series != 'value':
        try:
            bench_index = BenchmarkIndex(series)
        except ValueError:
            raise MiraError('not_found', ctx.language) from None

    max_end = inputs.nav_as_of or ctx.today
    probe_end = min(end, max_end)
    if start > probe_end:
        raise MiraError('not_found', ctx.language)
    wealth = build_wealth_series(
        ctx.db,
        scope,
        inputs,
        today=ctx.today,
        period='custom',
        custom=(start, probe_end),
        benchmarks=(bench_index,) if bench_index else (),
    )
    if bench_index is not None:
        if not wealth.benchmark_series or not wealth.benchmark_series[0].available:
            raise MiraError('not_found', ctx.language)
        raw_pts = tuple(wealth.benchmark_series[0].points)
        eff_start, eff_end, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
        s_pt = _pick_point(raw_pts, eff_start, at_or_before=True)
        e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
        return (
            _SeriesData(raw_pts, 'pct', (), None, False, held_ids, held_cats, frozenset()),
            s_pt[0],
            e_pt[0],
            trimmed,
        )

    raw_pts = tuple((pt.date, pt.value) for pt in wealth.points)
    eff_start, eff_end, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=True)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)

    if s_pt[0] == e_pt[0]:
        return (
            _SeriesData(raw_pts, 'inr', (), Decimal('0'), True, held_ids, held_cats, frozenset()),
            s_pt[0],
            e_pt[0],
            trimmed,
        )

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
    parts = _fund_parts_home(inputs, s_pt[0], e_pt[0], total_change)
    return (
        _SeriesData(raw_pts, 'inr', parts, new_money, True, held_ids, held_cats, frozenset()),
        s_pt[0],
        e_pt[0],
        trimmed,
    )


def _load_performance(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
) -> tuple[_SeriesData, date, date, date | None]:
    if series != 'value':
        raise MiraError('not_found', ctx.language)
    by_month: dict[date, Decimal] = {}
    fund_month_vals: dict[date, dict[str, Decimal]] = {}
    held_ids: set[str] = set()
    for member_id in scope.member_ids:
        prepared = asyncio.run(_prepare_months(ctx.db, member_id, warm=False, through=end))
        if prepared is None:
            continue
        for month_end, valued, _ in _walk_months(prepared, end):
            month_total = quantize_amount(sum((row.value for _, row in valued), Decimal('0')))
            by_month[month_end] = by_month.get(month_end, Decimal('0')) + month_total
            fmap = fund_month_vals.setdefault(month_end, {})
            for _, row in valued:
                held_ids.add(str(row.scheme_id))
                fmap[row.scheme_name] = fmap.get(row.scheme_name, Decimal('0')) + quantize_amount(row.value)

    raw_pts = tuple(sorted(by_month.items()))
    eff_start, eff_end, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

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
        parts_list.append(('Other', remainder))

    return (
        _SeriesData(raw_pts, 'inr', tuple(parts_list), None, True, frozenset(held_ids), frozenset(), frozenset()),
        s_pt[0],
        e_pt[0],
        trimmed,
    )


def _load_property_growth(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
    scheme_id: UUID | None,
) -> tuple[_SeriesData, date, date, date | None]:
    if series not in ('gross', 'net'):
        raise MiraError('not_found', ctx.language)
    q = (
        select(Asset)
        .join(AssetOwner, AssetOwner.asset_id == Asset.id)
        .where(
            Asset.user_id == ctx.user.id,
            Asset.asset_class == 'real_estate',
            Asset.status == 'active',
            AssetOwner.household_member_id.in_(scope.member_ids),
        )
        .distinct()
        .order_by(Asset.id)
    )
    if scheme_id is not None:
        q = q.where(Asset.id == scheme_id)
    assets = ctx.db.scalars(q).all()
    ready_assets: list[Asset] = []
    all_dates: set[date] = set()
    for asset in assets:
        detail = ctx.db.get(PropertyDetail, asset.id)
        if detail is not None and detail.possession_status == 'under_construction':
            continue
        ready_assets.append(asset)
        all_dates.add(ctx.today)
        for model, col in ((AssetValuation, AssetValuation.as_of), (AssetCashFlow, AssetCashFlow.flow_date)):
            all_dates.update(ctx.db.scalars(select(col).where(model.asset_id == asset.id, col <= ctx.today)))
        all_dates.update(
            ctx.db.scalars(
                select(LiabilityBalance.as_on)
                .join(AssetLiability, AssetLiability.id == LiabilityBalance.liability_id)
                .where(AssetLiability.asset_id == asset.id, LiabilityBalance.as_on <= ctx.today)
            )
        )
    if not ready_assets:
        raise MiraError('not_found', ctx.language)

    candidate_dates = sorted(d for d in (all_dates | {start, min(end, ctx.today)}) if d <= ctx.today)
    totals: list[tuple[date, Decimal]] = []
    per_asset: dict[date, dict[str, Decimal]] = {}
    member_list = list(scope.member_ids)
    for day_val in candidate_dates:
        day_sum = Decimal('0')
        has_any = False
        day_map: dict[str, Decimal] = {}
        for asset in ready_assets:
            if asset.acquired_on is not None and day_val < asset.acquired_on:
                continue
            view = property_view(ctx.db, asset, member_list, day_val)
            val = view.current_value if series == 'gross' else view.net_value
            if val is not None:
                qval = quantize_amount(val)
                day_sum += qval
                day_map[asset.name] = qval
                has_any = True
        if has_any:
            totals.append((day_val, quantize_amount(day_sum)))
            per_asset[day_val] = day_map

    raw_pts = tuple(totals)
    eff_start, eff_end, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    parts = []
    for asset in ready_assets:
        diff = quantize_amount(per_asset.get(e_pt[0], {}).get(asset.name, Decimal('0')) - per_asset.get(s_pt[0], {}).get(asset.name, Decimal('0')))
        if diff != 0:
            parts.append((asset.name, diff))
    return (
        _SeriesData(raw_pts, 'inr', tuple(parts), None, True, frozenset(), frozenset(), frozenset({'real_estate'})),
        s_pt[0],
        e_pt[0],
        trimmed,
    )


def _pick_fund_period(start: date, end: date) -> str:
    days = (end - start).days
    if days <= 31:
        return '1M'
    if days <= 92:
        return '3M'
    if days <= 185:
        return '6M'
    if days <= 366:
        return '1Y'
    if days <= 366 * 3:
        return '3Y'
    if days <= 366 * 5:
        return '5Y'
    return 'All'


def _load_fund_growth(
    ctx: SkillContext,
    scope: ScopeContext,
    series: str,
    start: date,
    end: date,
    scheme_id: UUID | None,
) -> tuple[_SeriesData, date, date, date | None]:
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

    period = _pick_fund_period(start, min(end, ctx.today))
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

    eff_start, eff_end, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    return (
        _SeriesData(raw_pts, 'pct', (), None, False, frozenset({str(scheme_id)}), frozenset(), frozenset()),
        s_pt[0],
        e_pt[0],
        trimmed,
    )


def _pick_explore_period(start: date, end: date) -> str:
    days = (end - start).days
    if days <= 31:
        return '1M'
    if days <= 92:
        return '3M'
    if days <= 185:
        return '6M'
    if days <= 366:
        return '1Y'
    if days <= 366 * 3:
        return '3Y'
    if days <= 366 * 5:
        return '5Y'
    if days <= 366 * 10:
        return '10Y'
    return 'max'


def _load_explore_growth(
    ctx: SkillContext,
    series: str,
    start: date,
    end: date,
    scheme_id: UUID | None,
) -> tuple[_SeriesData, date, date, date | None]:
    if scheme_id is None or series not in ('fund', 'benchmark'):
        raise MiraError('not_found', ctx.language)
    scheme = ctx.db.get(Scheme, scheme_id)
    if scheme is None:
        raise MiraError('not_found', ctx.language)
    period = _pick_explore_period(start, min(end, ctx.today))
    now_dt = datetime.combine(ctx.today, time.min, tzinfo=timezone.utc)
    resp = explore_growth_series(ctx.db, scheme_id, period, now=now_dt)
    if resp.status != 'ready':
        raise MiraError('not_found', ctx.language)
    raw_pts = tuple(
        (pt.date, Decimal(pt.fund if series == 'fund' else pt.benchmark))
        for pt in resp.points
        if (pt.fund if series == 'fund' else pt.benchmark) is not None
    )
    eff_start, eff_end, trimmed = _trim_to_data(raw_pts, start, end, ctx.language)
    s_pt = _pick_point(raw_pts, eff_start, at_or_before=False)
    e_pt = _pick_point(raw_pts, eff_end, at_or_before=True)
    if s_pt[0] > e_pt[0]:
        raise MiraError('not_found', ctx.language)

    return (
        _SeriesData(raw_pts, 'inr', (), None, False, frozenset({str(scheme_id)}), frozenset(), frozenset()),
        s_pt[0],
        e_pt[0],
        trimmed,
    )


def _matching_event(ctx: SkillContext, data: _SeriesData, start_pt: date, end_pt: date) -> WorldEvent | None:
    since_dt = datetime.combine(start_pt, time.min, tzinfo=timezone.utc)
    for event in events_since(ctx.db, since_dt):
        if event.starts_at.date() > end_pt:
            continue
        for tag in event.main_tags:
            if tag.get('scheme_id') and str(tag['scheme_id']) in data.held_scheme_ids:
                return event
            if tag.get('category') and str(tag['category']) in data.held_categories:
                return event
            if tag.get('asset_class') and str(tag['asset_class']) in data.asset_tags:
                return event
            if event.kind == 'market' and data.held_scheme_ids:
                return event
    return None


def explain_range(
    ctx: SkillContext,
    chart: str,
    series: str,
    start: date | str,
    end: date | str,
    *,
    member_id: UUID | None = None,
    scheme_id: UUID | None = None,
) -> Turn:
    spec = CHARTS.get(chart)
    if spec is None:
        raise MiraError('not_found', ctx.language)
    scope = scope_for(ctx, MemberIn(member_id=member_id))
    start_d = _parse_date(start, spec.date_granularity, ctx.language)
    end_d = _parse_date(end, spec.date_granularity, ctx.language)
    _validate_range(start_d, end_d, ctx.language)

    if chart == 'home_wealth':
        data, s_pt, e_pt, trimmed = _load_home_wealth(ctx, scope, series, start_d, end_d)
    elif chart == 'performance':
        data, s_pt, e_pt, trimmed = _load_performance(ctx, scope, series, start_d, end_d)
    elif chart == 'property_growth':
        data, s_pt, e_pt, trimmed = _load_property_growth(ctx, scope, series, start_d, end_d, scheme_id)
    elif chart == 'fund_growth':
        data, s_pt, e_pt, trimmed = _load_fund_growth(ctx, scope, series, start_d, end_d, scheme_id)
    else:
        data, s_pt, e_pt, trimmed = _load_explore_growth(ctx, series, start_d, end_d, scheme_id)

    start_val = dict(data.points)[s_pt]
    end_val = dict(data.points)[e_pt]
    change = end_val - start_val
    if data.unit == 'inr':
        change = quantize_amount(change)
        fig_text = rupees(change)
        share_pct = (
            ((change / start_val) * Decimal('100')).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
            if start_val > 0
            else Decimal('0')
        )
    else:
        fig_text = percent(change)
        share_pct = change

    tone = _tone(change)
    s_label = day(s_pt, ctx.language, year=s_pt.year != ctx.today.year)
    e_label = day(e_pt, ctx.language, year=e_pt.year != ctx.today.year)

    blocks: list = [
        ChartBlock(
            plain=f'{s_label} to {e_label}',
            type='chart',
            chart='line',
            points=[Point(x=s_label, y='range'), Point(x=e_label, y='range')],
        )
    ]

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
    else:
        chart_note = _text(ctx, 'circle.not_own_money', start=s_label, end=e_label)
        blocks.append(SentenceBlock(plain=chart_note, type='sentence', text=chart_note))

    if data.flows is not None:
        if data.flows != 0:
            flow_text = _text(ctx, 'circle.flows', amount=rupees(abs(data.flows)))
        else:
            flow_text = _text(ctx, 'circle.no_flows')
        blocks.append(SentenceBlock(plain=flow_text, type='sentence', text=flow_text))

    event = _matching_event(ctx, data, s_pt, e_pt)
    if event is not None:
        ev_text = _text(ctx, 'circle.event_same_days', title=event.title)
        blocks.append(SentenceBlock(plain=ev_text, type='sentence', text=ev_text))

    receipt_id = str(uuid4())
    # Build SkillResult so receipt structure is ready for receipts.py once turn_id is nullable / circle skill exists.
    _receipt_result = SkillResult(
        figures=(Figure('change', change, data.unit, scope.member_name, None, e_pt),),
        rows={},
        missing=(),
        formula=f'circle.{chart}',
        data_dates={'nav': e_pt},
        card=None,
    )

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

    chips = [
        Chip(kind='page', key=chart, label=_text(ctx, f'circle.chip.{chart}')),
        Chip(kind='person', key='family' if scope.member_id is None else str(scope.member_id), label=scope.member_name or 'Family'),
    ]

    return Turn(
        id=str(uuid4()),
        thread_id='',
        language=ctx.language,
        question='',
        route='button',
        chips=chips,
        blocks=blocks,
        highlight=None,
        test_version=False,
    )
