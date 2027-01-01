"""The four read-only detective recipes. Words are template keys, never generated prose."""
import asyncio
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import select

from app.models.enums import AssetType, TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.services.admin.degraded import record_degraded
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES
from app.services.analytics.scheme_universe import load_pool
from app.services.explore.category_groups import group_for
from app.services.analytics.lookthrough import build_lookthrough_table, compute_disclosure_scope
from app.services.mira.skills.portfolio import _switches_on_the_way
from app.services.home.context import load_home_inputs
from app.services.home.movers import _bars_for_view, load_sector_weights
from app.services.home.series import load_navs_by_scheme
from app.services.home.wealth import _period_flows, build_wealth_series
from app.services.mira.detective.checks import (
    FUND_SIMILAR_GAP_PCT, SIP_WINDOW_DAYS, event_after_move, event_precedes_move, fund_verdict, market_verdict, sector_verdict,
)
from app.services.mira.detective.confidence import confidence
from app.services.mira.detective.models import Guess, Investigation, Subject
from app.services.mira.detective.prices import broad_move, dated_move, dated_moves, foreign_sector_weights, index_moves, price_dates, sector_move, similar_move
from app.services.mira.errors import MiraError
from app.services.mira.growth import growth_twins
from app.services.mira.dates import IST
from app.services.mira.skills.base import scope_for
from app.services.mira.skills.shared import stored_holdings
from app.services.mira.world.events import events_since
from app.services.news.normalise import load_dictionaries, sector_key
from app.services.mira.world.moves import index_funds

ZERO = Decimal('0')
BUYS = (TransactionType.PURCHASE, TransactionType.PURCHASE_SIP)


def _money(ctx, scope, start, end, scheme_id=None):
    statement = select(Transaction, Folio.scheme_id).join(Folio, Folio.id == Transaction.folio_id).where(
        Folio.household_member_id.in_(scope.member_ids), Transaction.date > start, Transaction.date <= end,
        Transaction.type.in_(_FUND_RELEVANT_TYPES))
    if scheme_id:
        statement = statement.where(Folio.scheme_id == scheme_id)
    rows = ctx.db.execute(statement.order_by(Transaction.date, Transaction.id)).all()
    navs = load_navs_by_scheme(ctx.db, {sid for _, sid in rows}, start, end)
    flows = sum((value for _, value in _period_flows(rows, navs)), ZERO)
    if scheme_id is None:
        from types import SimpleNamespace
        flows -= _switches_on_the_way(ctx, scope, SimpleNamespace(start_effective=start, end=end))
    return flows


def _empty(subject, scope):
    record_degraded('mira', 'prices_unavailable', 'explain.why_moved', 'Comparable stored prices unavailable')
    return Investigation('sure.none', (), 30, ('sure.none',), {}, None, None, False,
                         subject, scope.member_ids)


def _foreign_share(ctx, scope, holdings):
    table = build_lookthrough_table(asyncio.run(compute_disclosure_scope(ctx.db, list(scope.member_ids), holdings=holdings)))
    international = {r.scheme_id for r in holdings if group_for(r.sebi_category, r.scheme_name) == 'international'}
    total = sum((Decimal(r.current_value) for r in holdings if r.current_value is not None), ZERO)
    classified = sum((Decimal(r.current_value) for r in holdings
                      if r.scheme_id in international and r.current_value is not None), ZERO)
    # Whole foreign funds and disclosed foreign shares of other funds are disjoint.
    disclosed = ZERO
    if not international:
        return sum((row.exposure_pct for row in table.rows if row.asset_type == AssetType.EQUITY_INTERNATIONAL), ZERO)
    # Retain disclosed foreign weights in mixed households too. One fund can stand in several rows: one per person and plan.
    held = {}
    for r in holdings:
        if r.scheme_id not in international and r.current_value is not None:
            held[r.scheme_id] = held.get(r.scheme_id, ZERO) + Decimal(r.current_value)
    for row in table.rows:
        if row.asset_type == AssetType.EQUITY_INTERNATIONAL:
            for contribution in row.contributing_funds:
                disclosed += held.get(str(contribution.scheme_id), ZERO) * contribution.stock_weight_pct / 100
    return (classified + disclosed) / total * 100 if total else ZERO


def _fund(ctx, subject, scope, holdings, since=None, as_of=None):
    fund = ctx.db.get(Scheme, subject.scheme_id)
    if fund is None or not any(r.scheme_id == str(fund.id) for r in holdings):
        raise MiraError('not_found', ctx.language)
    held_schemes = list(ctx.db.scalars(select(Scheme).where(Scheme.id.in_([UUID(r.scheme_id) for r in holdings]))))
    comparable = growth_twins(ctx.db, held_schemes)
    growth = comparable[fund.id]
    if growth is None:
        return _empty(subject, scope)
    dates = (since, as_of) if since and as_of else price_dates(ctx.db, growth.id, ctx.today)
    if not dates:
        return _empty(subject, scope)
    start, end = dates
    # Personal transactions are checked before any proposed market cause.
    money = _money(ctx, scope, start, end, fund.id)
    plan = getattr(fund.plan_type, 'value', fund.plan_type)
    pool = load_pool(ctx.db, fund.sebi_category, plan, on=end)
    indexes = index_funds(ctx.db, load_dictionaries(ctx.db))
    needed = {s.id for s in comparable.values() if s} | {r.scheme_id for r in pool} | {r.id for r in indexes}
    moves = dated_moves(ctx.db, needed, start, end)
    moved = moves.get(growth.id)
    if moved is None:
        return _empty(subject, scope)
    similar, count = similar_move(ctx.db, fund, start, end, pool=pool, moves=moves)
    others = [moves[s.id] for sid, s in comparable.items() if sid != fund.id and s and s.id in moves]
    facts = dict(fund=fund.name, moved=moved, since=start, new_money=money)
    if others:
        facts['others'] = median(others)
    guesses = [Guess('guess.fund', fund_verdict(moved, similar),
                     {'similar': similar, 'similar_count': count} if similar is not None else {'similar_count': count})]
    open_points = ['open.few_similar'] if similar is None else []
    weights = load_sector_weights(ctx.db, {fund.id}, end).get(fund.id, {})
    foreign = foreign_sector_weights(ctx.db, scope.member_ids, [r for r in holdings if r.scheme_id == str(fund.id)])
    return _market_and_sectors(ctx, subject, scope, facts, guesses, open_points, weights, start, end, foreign,
        index_moves(ctx.db, start, end, funds=indexes, moves=moves), foreign_share=_foreign_share(ctx,scope,
            [r for r in holdings if r.scheme_id == str(fund.id)]))


def _market_and_sectors(ctx, subject, scope, facts, guesses, open_points, weights, start, end, foreign_weights, index_data=None, *, foreign_share=ZERO):
    moves = index_moves(ctx.db, start, end) if index_data is None else index_data
    market = None if max(foreign_share, sum(foreign_weights.values(), ZERO)) > 50 else broad_move(moves)
    guesses.append(Guess('guess.market', market_verdict(facts['moved'], market),
                         {'market': market} if market is not None else {}))
    if market is None:
        open_points.append('open.market_prices')
    sectors = {}
    for raw, weight in weights.items():
        key = sector_key(raw)
        if key:
            sectors[key] = sectors.get(key, ZERO) + weight
    board = events_since(ctx.db, datetime.combine(start-timedelta(days=5), datetime.min.time(), timezone.utc))
    before, news_dates = False, []
    parts = [(key, foreign, weight) for key, total in sectors.items()
             for foreign, weight in ((False, max(total - foreign_weights.get(key, ZERO), ZERO)),
                                     (True, foreign_weights.get(key, ZERO))) if weight > 0]
    for key, foreign, weight in sorted(parts, key=lambda item: (-item[2], item[0], item[1])):
        if subject.kind == 'sector' and key != subject.sector:
            continue
        moved = sector_move(moves, key, foreign=foreign)
        matched = [e for e in board if any(t['kind'] == 'sector' and t['key'] == key and bool(t.get('foreign')) == foreign
                                         for t in e.main_tags)]
        causes = [e for e in matched if event_precedes_move(e, end, since=start)
                  and any(m.stands_for == f'sector:{key}' and (m.name == 'US index funds') == foreign
                          and m.on == end and m.change_pct * facts['moved'] > 0 for m in e.moves)]
        verdict = sector_verdict(facts['moved'], moved, Decimal('100') if subject.kind == 'sector' else weight)
        before |= bool(causes) and verdict == 'ok'
        news_dates.extend((e.starts_at.replace(tzinfo=timezone.utc) if e.starts_at.tzinfo is None else e.starts_at).astimezone(IST).date() for e in causes)
        reports = len({url for e in causes for url in e.source_urls})
        evidence = dict(sector=key, weight=weight, reports=reports)
        if foreign:
            evidence['proxy'] = 'US index funds'
        if moved is not None:
            evidence['moved'] = moved
        guesses.append(Guess('guess.sector', verdict, evidence))
        if moved is None:
            open_points.append('open.sector_prices')
        if any(event_after_move(e, end) for e in matched):
            open_points.append('open.not_in_prices')
    if not sectors:
        open_points.append('open.sector_weights')
    likely = any(g.verdict == 'ok' for g in guesses)
    if likely:
        open_points.append('open.causation')
    else:
        open_points.append('sure.none')
    noticed = 'explain.why_moved.noticed' if abs(facts['moved'] - facts.get('others', facts['moved'])) >= FUND_SIMILAR_GAP_PCT else 'explain.why_moved.together'
    if 'others' not in facts:
        noticed = f'explain.why_moved.{subject.kind}'
    return Investigation(noticed if likely else 'sure.none', tuple(guesses), confidence(guesses, event_before=before),
                         tuple(dict.fromkeys(open_points)), facts, end, max(news_dates, default=None), before,
                         subject, scope.member_ids)


def _total_or_sector(ctx, subject, scope, since=None, as_of=None):
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, as_of or ctx.today, nav_start=(since or ctx.today-timedelta(days=30)), view='fund'))
    wealth = build_wealth_series(ctx.db, scope, inputs, today=ctx.today,
        period='custom' if since and as_of else '1D', **({'custom': (since, as_of)} if since and as_of else {}))
    if wealth.empty or wealth.change_pct is None or inputs.movers.previous_nav_date is None:
        return _empty(subject, scope)
    money = _money(ctx, scope, wealth.start_effective, wealth.end)
    weights, total = {}, ZERO
    by_scheme = load_sector_weights(ctx.db, {fund.scheme_id for fund in inputs.funds}, wealth.end)
    for row in inputs.holdings:
        if row.current_value is None or row.nav_unavailable:
            continue
        value = Decimal(row.current_value)
        total += value
        for raw, weight in by_scheme.get(UUID(row.scheme_id), {}).items():
            weights[raw] = weights.get(raw, ZERO) + value * weight
    weights = {raw: value / total for raw, value in weights.items()} if total else {}
    if subject.kind == 'sector':
        if not subject.sector or not any(sector_key(raw) == subject.sector for raw in weights):
            raise MiraError('not_found', ctx.language)
        included = {fund.scheme_id for fund in inputs.movers.funds}
        funds = [replace(fund, sector_weights=by_scheme.get(fund.scheme_id, {})) for fund in inputs.funds if fund.scheme_id in included]
        bars = _bars_for_view('sector', funds, {fund.scheme_id: fund.change for fund in inputs.movers.funds})
        change = sum((bar.change for bar in bars if sector_key(bar.key) == subject.sector), ZERO)
        previous = sum((fund.previous_value * sum((weight for raw, weight in by_scheme.get(fund.scheme_id, {}).items()
                        if sector_key(raw) == subject.sector), ZERO) / 100 for fund in inputs.movers.funds), ZERO)
        if not previous:
            return _empty(subject, scope)
        moved = change / previous * 100
    else:
        moved = wealth.change_pct
    facts = dict(fund=subject.sector if subject.kind == 'sector' else scope.member_name or '',
                 moved=moved, since=wealth.start_effective, new_money=money)
    foreign = foreign_sector_weights(ctx.db, scope.member_ids, inputs.holdings)
    return _market_and_sectors(ctx, subject, scope, facts, [], [], weights, wealth.start_effective, wealth.end, foreign,
        foreign_share=_foreign_share(ctx,scope,inputs.holdings))


def _sip(ctx, subject, scope, holdings):
    if not subject.usual_date or not subject.scheme_id or not any(r.scheme_id == str(subject.scheme_id) for r in holdings):
        raise MiraError('not_found', ctx.language)
    folios = ctx.db.scalars(select(Folio).where(Folio.household_member_id.in_(scope.member_ids), Folio.scheme_id == subject.scheme_id)).all()
    newest = max((f.last_seen_as_of for f in folios if f.last_seen_as_of), default=None)
    buys = ctx.db.scalars(select(Transaction).where(Transaction.folio_id.in_([f.id for f in folios]),
        Transaction.type == TransactionType.PURCHASE_SIP, Transaction.date >= subject.usual_date-timedelta(days=SIP_WINDOW_DAYS),
        Transaction.date <= min(ctx.today, subject.usual_date+timedelta(days=SIP_WINDOW_DAYS)))).all()
    verdict = 'q' if newest is None or newest < subject.usual_date else 'x' if buys else 'q'
    open_points = ('open.sip_statement',) if verdict == 'q' else ()
    if len({f.household_member_id for f in folios}) > 1:
        verdict = 'q'
        open_points = ('ask.which_person',)
    return Investigation('explain.why_moved.sip', (Guess('guess.sip', verdict, {'date': subject.usual_date}),),
        confidence([Guess('guess.sip', verdict, {})]), open_points,
        {}, newest, None, False, subject, scope.member_ids)


def investigate(ctx, subject: Subject, *, since=None, as_of=None) -> Investigation:
    scope = scope_for(ctx, subject)
    with ctx.db.no_autoflush:
        holdings = stored_holdings(ctx, scope)
        if subject.kind == 'fund':
            result = _fund(ctx, subject, scope, holdings, since, as_of)
        elif subject.kind == 'sip':
            result = _sip(ctx, subject, scope, holdings)
        else:
            result = _total_or_sector(ctx, subject, scope, since, as_of)
        from app.services.mira.detective.history import corrections
        return replace(result, corrections=corrections(ctx, subject, scope.member_ids))


def score_yesterday(db, on, *, user=None) -> int:
    from app.services.mira.detective.history import score_yesterday as score
    return score(db, on, user=user)
