"""Asset figures use the services behind their pages."""
import asyncio
import calendar
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.models.assets import Asset, GoldDetail
from app.models.metals import SgbSeries
from app.services.admin.degraded import record_degraded
from app.services.assets.owners import selected_share
from app.services.dashboard.allocation import compute_allocation
from app.services.gold.cost_basis import visibility
from app.services.gold.holdings_reader import load_holdings, selected_assets
from app.services.gold.valuation import view
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillResult, scope_for
from app.services.mira.skills.shared import line, missing_lines, stored_holdings
from app.services.mira.templates.assets import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.real_estate.value_feed import gross_value


def _register(key, topic, covers):
    examples = tuple(('en', f'{prefix} {topic}?') for prefix in (
        'Show', 'Can I see', 'Please show', 'Where can I see', 'Help me check',
        'Let me see', 'Tell me about', 'I want to check', 'Could you show', 'Help me understand')) + tuple(
        ('hi-en', f'{topic} {suffix}?') for suffix in ('dikhao', 'batao', 'kahan hai', 'dekhna hai', 'samjhao'))
    return skill(key=f'assets.{key}', pack='assets', version=1, inputs=MemberIn, consent='mira',
                 card=None, examples=examples, covers=covers)


def _empty(ctx, key):
    record_degraded('mira', 'asset_unavailable', f'assets.{key}', 'Stored asset figures unavailable')
    return SkillResult((), {}, (line(ctx, COMMON, 'state.empty'),), f'assets.{key}', {}, None)


@_register('gold', 'the gold my family owns', 'Values the gold the family owns, as the Gold page does; not a gold fund return or a gold price forecast.')
def gold(ctx, q):
    scope = scope_for(ctx, q)
    holdings = [h for h in load_holdings(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today) if h.status == 'active']
    selected = [asset for asset, _ in selected_assets(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today) if asset.status == 'active']
    if any(asset.id not in {h.id for h in holdings} for asset in selected):
        return _empty(ctx, 'gold')
    if not holdings:
        return _empty(ctx, 'gold')
    values = [view(holding, holding.quote, ctx.today) for holding in holdings]
    as_of = min(v.as_of for v in values)
    missing = ()
    if any(v.status == 'stale' for v in values):
        # The stale-price sentence needs owner wording before these figures can be shown.
        record_degraded('mira', 'asset_stale', 'assets.gold', 'Stored asset prices stale')
        return SkillResult((), {}, (line(ctx, COMMON, 'error.figure_check'),), 'assets.gold', {}, None)
    return SkillResult((Figure('total', sum((v.value for v in values), Decimal('0')), 'inr', scope.member_name, None, as_of),),
                       {}, missing, 'assets.gold', {'gold': as_of}, None)


@_register('property', 'my property value', 'Shows the selected ownership share of gross property values from the property page; loan balance is separate.')
def property_value(ctx, q):
    scope = scope_for(ctx, q)
    values = []
    for asset in ctx.db.scalars(select(Asset).where(Asset.user_id == ctx.user.id,
            Asset.asset_class == 'real_estate', Asset.status == 'active')):
        share = selected_share(ctx.db, asset.id, scope.member_ids)
        if not share:
            continue
        value = gross_value(ctx.db, asset, ctx.today)
        if value is None:
            return _empty(ctx, 'property')
        values.append(value * share / 100)
    if not values:
        return _empty(ctx, 'property')
    return SkillResult((Figure('total', sum(values, Decimal('0')), 'inr', scope.member_name, None, ctx.today),),
                       {}, (), 'assets.property', {}, None)


@_register('debt', 'my debt fund allocation', 'Shows the debt value and percentage computed by the allocation page, not a recommendation.')
def debt(ctx, q):
    scope = scope_for(ctx, q)
    allocation = asyncio.run(compute_allocation(ctx.db, list(scope.member_ids)))
    bucket = next((b for b in allocation.by_asset_class if b.label == 'Debt'), None)
    if bucket is None:
        return _empty(ctx, 'debt')
    return SkillResult((Figure('total', Decimal(bucket.current_value), 'inr', scope.member_name, None, None),
                        Figure('share', Decimal(bucket.percentage), 'pct', scope.member_name, None, None)),
                       {}, missing_lines(ctx, scope), 'assets.debt', {}, None)


@_register('maturity', 'recorded maturity dates', 'Lists recorded fund and owned SGB maturities over the next twelve months. Current fund value is not a redemption forecast.')
def maturity(ctx, q):
    scope = scope_for(ctx, q)
    until = date(ctx.today.year + 1, ctx.today.month,
                 min(ctx.today.day, calendar.monthrange(ctx.today.year + 1, ctx.today.month)[1]))
    rows = []
    for holding in stored_holdings(ctx, scope):
        due = holding.maturity_date
        if due is None or not ctx.today <= due <= until:
            continue
        owner = holding.household_member_name
        row = {'name': Figure('name', holding.scheme_name, 'text', owner, None, due),
               'maturity_date': Figure('maturity_date', due, 'date', owner, None, due)}
        if holding.current_value is not None and not holding.nav_unavailable:
            row['current_value'] = Figure('current_value', Decimal(holding.current_value), 'inr', owner, None, holding.current_nav_date)
        rows.append(row)
    for asset, _ in selected_assets(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today):
        if asset.status != 'active':
            continue
        detail = ctx.db.get(GoldDetail, asset.id)
        series = ctx.db.get(SgbSeries, detail.sgb_series_id) if detail and detail.sgb_series_id else None
        if series is not None and ctx.today <= series.maturity_date <= until:
            rows.append({'name': Figure('name', asset.name, 'text', scope.member_name, None, series.maturity_date),
                         'maturity_date': Figure('maturity_date', series.maturity_date, 'date', scope.member_name, None, series.maturity_date)})
    rows.sort(key=lambda row: row['maturity_date'].value)
    missing = missing_lines(ctx, scope)
    if not rows:
        missing += (line(ctx, TEXTS, 'assets.maturity.none'),)
    return SkillResult((), {'maturities': tuple(rows)}, missing, 'assets.maturity', {}, None)


@_register('missing', 'gaps in my asset records', 'Shows costs hidden by the Gold page and property values absent from the property service. Does not invent absent amounts.')
def missing(ctx, q):
    scope = scope_for(ctx, q)
    rows = []
    for asset in ctx.db.scalars(select(Asset).where(Asset.user_id == ctx.user.id, Asset.status == 'active')):
        if not selected_share(ctx.db, asset.id, scope.member_ids):
            continue
        missing_cost = asset.asset_class == 'gold' and not visibility(asset.cost_basis_kind, asset.entry_precision).show_return
        missing_value = asset.asset_class == 'real_estate' and gross_value(ctx.db, asset, ctx.today) is None
        if missing_cost or missing_value:
            row = {'name': Figure('name', asset.name, 'text', scope.member_name, None, None)}
            for key, absent in (('missing_cost', missing_cost), ('missing_value', missing_value)):
                if absent:
                    row[key] = Figure(key, Decimal('1'), 'count', scope.member_name, None, None)
            rows.append(row)
    notes = missing_lines(ctx, scope)
    if rows:
        record_degraded('mira', 'asset_incomplete', 'assets.missing', 'Stored asset fields incomplete')
        notes += (line(ctx, COMMON, 'error.figure_check'),)
    return SkillResult((), {'assets': tuple(rows)}, notes, 'assets.missing', {}, None)
