"""Asset figures use the services behind their pages."""
import calendar
import asyncio
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.models.assets import Asset, AssetLiability, AssetOwner, GoldDetail
from app.models.metals import SgbSeries
from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.assets.owners import selected_share
from app.services.gold.cost_basis import visibility
from app.services.gold.holdings_reader import load_holdings, selected_assets
from app.services.gold.valuation import view
from app.services.home.allocation import _load_mf_allocation
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillResult, scope_for
from app.services.mira.skills.shared import line, missing_lines, stored_holdings
from app.services.mira.templates.assets import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.real_estate import loans, ownership
from app.services.real_estate.value_feed import gross_value
from app.services.settings import flag_enabled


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
    if not flag_enabled(ctx.db, 'gold', account_id=ctx.user.id):
        raise MiraError('not_enabled', ctx.language, text='pack_off')
    scope = scope_for(ctx, q)
    holdings = [h for h in load_holdings(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today) if h.status == 'active']
    selected = [asset for asset, _ in selected_assets(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today) if asset.status == 'active']
    if not holdings and not selected:
        return SkillResult((), {}, (line(ctx, TEXTS, 'assets.gold.none', who=scope.member_name),), 'assets.gold', {}, None)
    if not holdings:
        record_degraded('mira', 'asset_unavailable', 'assets.gold', 'Stored gold rate unavailable')
        return SkillResult((), {}, (line(ctx, TEXTS, 'assets.gold.no_rate'),), 'assets.gold', {}, None)
    values = [view(holding, holding.quote, ctx.today) for holding in holdings]
    current_dates = [v.as_of for v in values if v.status != 'stale']
    as_of = max(current_dates) if current_dates else max(v.as_of for v in values)
    missing_list = []
    priced_ids = {h.id for h in holdings}
    unpriced = [asset for asset in selected if asset.id not in priced_ids]
    if unpriced:
        record_degraded('mira', 'asset_unavailable', 'assets.gold', 'Stored gold rate unavailable')
        for asset in unpriced:
            missing_list.append(line(ctx, TEXTS, 'assets.gold.partly', item=asset.name))
    if any(v.status == 'stale' for v in values):
        stale_as_of = min(v.as_of for v in values if v.status == 'stale')
        record_degraded('mira', 'asset_stale', 'assets.gold', 'Stored asset prices stale')
        missing_list.append(line(ctx, TEXTS, 'assets.gold.stale', date=day(stale_as_of, ctx.language)))
    return SkillResult((Figure('total', sum((v.value for v in values), Decimal('0')), 'inr', scope.member_name, None, as_of),),
                       {}, tuple(missing_list), 'assets.gold', {'gold': as_of}, None)


@_register('property', 'my property value', 'Shows the selected ownership share of gross property values from the property page; loan balance is separate.')
def property_value(ctx, q):
    if not flag_enabled(ctx.db, 'real_estate', account_id=ctx.user.id):
        raise MiraError('not_enabled', ctx.language, text='pack_off')
    scope = scope_for(ctx, q)
    values = []
    missing_notes = []
    owed: Decimal | None = Decimal('0')
    assets = ctx.db.scalars(select(Asset).where(
        Asset.user_id == ctx.user.id, Asset.asset_class == 'real_estate', Asset.status == 'active',
        Asset.acquired_on.is_(None) | (Asset.acquired_on <= ctx.today),
    ).order_by(Asset.id)).all()
    for asset in assets:
        share = selected_share(ctx.db, asset.id, scope.member_ids)
        if not share:
            continue
        value = gross_value(ctx.db, asset, ctx.today)
        if value is None:
            missing_notes.append(line(ctx, TEXTS, 'assets.property.partly', item=asset.name))
            continue
        values.append(value * share / 100)
        if owed is not None:
            owners = ctx.db.scalars(select(AssetOwner).where(AssetOwner.asset_id == asset.id)).all()
            active_loans = ctx.db.scalars(select(AssetLiability).where(
                AssetLiability.asset_id == asset.id,
                AssetLiability.start_date.is_(None) | (AssetLiability.start_date <= ctx.today),
                AssetLiability.closed_on.is_(None) | (AssetLiability.closed_on > ctx.today),
            )).all()
            for loan in active_loans:
                balance, _, _ = loans.current_balance(ctx.db, loan, ctx.today)
                if balance is None:
                    owed = None
                    break
                scoped_fraction = ownership.selected_loan_share(
                    ownership.Ownership(owners), ownership.LoanOwnership(loan.borrower_share_pct), list(scope.member_ids))
                owed += balance * scoped_fraction
    if not values:
        if missing_notes:
            return SkillResult((), {}, tuple(missing_notes), 'assets.property', {}, None)
        return SkillResult((), {}, (line(ctx, TEXTS, 'assets.property.none', who=scope.member_name),), 'assets.property', {}, None)
    figures = [Figure('total', sum(values, Decimal('0')), 'inr', scope.member_name, None, ctx.today)]
    if owed is not None:
        figures.append(Figure('owed', owed, 'inr', scope.member_name, None, ctx.today))
    return SkillResult(tuple(figures), {}, tuple(missing_notes), 'assets.property', {}, None)


@_register('debt', 'my debt fund allocation', 'Shows the debt value and percentage computed by the allocation page, not a recommendation.')
def debt(ctx, q):
    scope = scope_for(ctx, q)
    holdings = stored_holdings(ctx, scope)
    if not holdings:
        return _empty(ctx, 'debt')
    # The funds alone: the words say "your funds". Home's version adds gold and property to the total.
    page = asyncio.run(_load_mf_allocation(ctx.db, ctx.user.id,
        scope='member' if scope.member_id else 'aggregate', household_member_ids=scope.member_ids,
        members=[]))
    debt_row = next(row for row in page.classes if row.key == 'debt')
    notes = [line(ctx, TEXTS, 'assets.debt.partly', item=h.scheme_name) for h in holdings if h.nav_unavailable]
    missing_notes = tuple(dict.fromkeys([*notes, *missing_lines(ctx, scope)]))
    if not any(not h.nav_unavailable for h in holdings):
        return SkillResult((), {}, missing_notes, 'assets.debt', {}, None)
    if not debt_row.value:
        return SkillResult((), {}, (line(ctx, TEXTS, 'assets.debt.none', who=scope.member_name), *missing_notes),
                           'assets.debt', {}, None)
    return SkillResult((Figure('total', debt_row.value, 'inr', scope.member_name, None, page.mix_as_of),
                        Figure('share', debt_row.percentage, 'pct', scope.member_name, None, page.mix_as_of)),
                       {}, missing_notes, 'assets.debt', {}, None)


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
    if flag_enabled(ctx.db, 'gold', account_id=ctx.user.id):
        resolved = {h.id: h for h in load_holdings(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today) if h.status == 'active'}
        for asset, _ in selected_assets(ctx.db, ctx.user.id, list(scope.member_ids), ctx.today):
            if asset.status != 'active':
                continue
            detail = ctx.db.get(GoldDetail, asset.id)
            series = ctx.db.get(SgbSeries, detail.sgb_series_id) if detail and detail.sgb_series_id else None
            if series is not None and ctx.today <= series.maturity_date <= until:
                owner_names = ctx.db.scalars(
                    select(HouseholdMember.name)
                    .join(AssetOwner, AssetOwner.household_member_id == HouseholdMember.id)
                    .where(AssetOwner.asset_id == asset.id, HouseholdMember.user_id == ctx.user.id,
                           HouseholdMember.id.in_(scope.member_ids))
                    .order_by(HouseholdMember.id)
                ).all()
                owner = ', '.join(owner_names) or scope.member_name
                row = {'name': Figure('name', asset.name, 'text', owner, None, series.maturity_date),
                       'maturity_date': Figure('maturity_date', series.maturity_date, 'date', owner, None, series.maturity_date)}
                if asset.id in resolved:
                    holding = resolved[asset.id]
                    val = view(holding, holding.quote, ctx.today)
                    row['current_value'] = Figure('current_value', val.value, 'inr', owner, None, val.as_of)
                rows.append(row)
    rows.sort(key=lambda row: row['maturity_date'].value)
    missing = missing_lines(ctx, scope)
    if not rows:
        missing += (line(ctx, TEXTS, 'assets.maturity.none'),)
    return SkillResult((), {'maturities': tuple(rows)}, missing, 'assets.maturity', {}, None)


@_register('missing', 'gaps in my asset records', 'Shows costs hidden by the Gold page and property values absent from the property service. Does not invent absent amounts.')
def missing(ctx, q):
    scope = scope_for(ctx, q)
    gold_on = flag_enabled(ctx.db, 'gold', account_id=ctx.user.id)
    re_on = flag_enabled(ctx.db, 'real_estate', account_id=ctx.user.id)
    if not gold_on and not re_on:
        raise MiraError('not_enabled', ctx.language, text='pack_off')
    rows = []
    gap_count = 0
    checked = 0
    for asset in ctx.db.scalars(select(Asset).where(Asset.user_id == ctx.user.id, Asset.status == 'active').order_by(Asset.id)):
        if not selected_share(ctx.db, asset.id, scope.member_ids):
            continue
        if asset.asset_class == 'real_estate' and asset.acquired_on is not None and asset.acquired_on > ctx.today:
            continue
        if (gold_on and asset.asset_class == 'gold') or (re_on and asset.asset_class == 'real_estate'):
            checked += 1
        missing_cost = gold_on and asset.asset_class == 'gold' and not visibility(asset.cost_basis_kind, asset.entry_precision).show_return
        missing_value = re_on and asset.asset_class == 'real_estate' and gross_value(ctx.db, asset, ctx.today) is None
        if missing_cost or missing_value:
            row = {'name': Figure('name', asset.name, 'text', scope.member_name, None, None)}
            for key, absent in (('missing_cost', missing_cost), ('missing_value', missing_value)):
                if absent:
                    row[key] = Figure(key, Decimal('1'), 'count', scope.member_name, None, None)
                    gap_count += 1
            rows.append(row)
    notes = missing_lines(ctx, scope)
    if not checked:
        return SkillResult((), {}, (line(ctx, TEXTS, 'assets.missing.nothing_to_check', who=scope.member_name), *notes),
                           'assets.missing', {}, None)
    if rows:
        record_degraded('mira', 'asset_incomplete', 'assets.missing', 'Stored asset fields incomplete')
    figures = (Figure('count', Decimal(gap_count), 'count', scope.member_name, None, None),)
    return SkillResult(figures, {'assets': tuple(rows)}, notes, 'assets.missing', {}, None)
