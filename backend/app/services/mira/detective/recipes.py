"""The four read-only detective recipes. Words are template keys, never generated prose."""
import asyncio
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import select

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.services.admin.degraded import record_degraded
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES
from app.services.home.context import load_home_inputs
from app.services.home.movers import _bars_for_view, load_sector_weights
from app.services.home.series import load_navs_by_scheme
from app.services.home.wealth import _period_flows, build_wealth_series
from app.services.mira.detective.checks import (
    SIP_WINDOW_DAYS, event_precedes_move, fund_verdict, market_verdict, sector_verdict,
)
from app.services.mira.detective.confidence import confidence
from app.services.mira.detective.models import Guess, Investigation, Subject
from app.services.mira.detective.prices import broad_move, dated_move, foreign_sector_weights, index_moves, price_dates, sector_move, similar_move
from app.services.mira.errors import MiraError
from app.services.mira.skills.base import scope_for
from app.services.mira.skills.shared import stored_holdings
from app.services.mira.world.events import events_since
from app.services.news.normalise import sector_key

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
    return sum((value for _, value in _period_flows(rows, navs)), ZERO)


def _empty(subject, scope):
    record_degraded('mira', 'prices_unavailable', 'explain.why_moved', 'Comparable stored prices unavailable')
    return Investigation('sure.none', (), 30, ('sure.none',), {}, None, None, False,
                         subject, scope.member_ids)


def _fund(ctx, subject, scope, holdings):
    fund = ctx.db.get(Scheme, subject.scheme_id)
    if fund is None or not any(r.scheme_id == str(fund.id) for r in holdings):
        raise MiraError('not_found', ctx.language)
    dates = price_dates(ctx.db, fund.id, ctx.today)
    if not dates:
        return _empty(subject, scope)
    start, end = dates
    # Personal transactions are checked before any proposed market cause.
    money = _money(ctx, scope, start, end, fund.id)
    moved = dated_move(ctx.db, fund.id, start, end)
    similar, count = similar_move(ctx.db, fund, start, end)
    others = [move for row in holdings if row.scheme_id != str(fund.id)
              and (move := dated_move(ctx.db, UUID(row.scheme_id), start, end)) is not None]
    facts = dict(fund=fund.name, moved=moved, since=start, new_money=money)
    if others:
        facts['others'] = median(others)
    guesses = [Guess('guess.fund', fund_verdict(moved, similar),
                     {'similar': similar, 'similar_count': count} if similar is not None else {'similar_count': count})]
    open_points = ['open.few_similar'] if similar is None else []
    weights = load_sector_weights(ctx.db, {fund.id}, end).get(fund.id, {})
    foreign = foreign_sector_weights(ctx.db, scope.member_ids, [r for r in holdings if r.scheme_id == str(fund.id)])
    return _market_and_sectors(ctx, subject, scope, facts, guesses, open_points, weights, start, end, foreign)


def _market_and_sectors(ctx, subject, scope, facts, guesses, open_points, weights, start, end, foreign_weights):
    moves = index_moves(ctx.db, start, end)
    market = broad_move(moves)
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
        causes = [e for e in matched if event_precedes_move(e, end)]
        before |= bool(causes)
        news_dates.extend(e.starts_at.date() for e in causes)
        reports = len({url for e in causes for url in e.source_urls})
        evidence = dict(sector=key, weight=weight, reports=reports)
        if foreign:
            evidence['proxy'] = 'US index funds'
        if moved is not None:
            evidence['moved'] = moved
        guesses.append(Guess('guess.sector', sector_verdict(facts['moved'], moved, weight), evidence))
        if moved is None:
            open_points.append('open.sector_prices')
        if len(causes) < len(matched):
            open_points.append('open.not_in_prices')
    if not sectors:
        open_points.append('open.sector_weights')
    guesses.append(Guess('guess.money', 'ok' if facts['new_money'] else 'x', {'new_money': facts['new_money']}))
    likely = any(g.verdict == 'ok' for g in guesses)
    if likely:
        open_points.append('open.causation')
    else:
        open_points.append('sure.none')
    noticed = 'explain.why_moved.noticed' if facts['moved'] != facts.get('others') else 'explain.why_moved.together'
    if 'others' not in facts:
        noticed = f'explain.why_moved.{subject.kind}'
    return Investigation(noticed if likely else 'sure.none', tuple(guesses), confidence(guesses, event_before=before),
                         tuple(dict.fromkeys(open_points)), facts, end, max(news_dates, default=None), before,
                         subject, scope.member_ids)


def _total_or_sector(ctx, subject, scope):
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=ctx.today-timedelta(days=30), view='fund'))
    wealth = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period='1D')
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
    return _market_and_sectors(ctx, subject, scope, facts, [], [], weights, wealth.start_effective, wealth.end, foreign)


def _sip(ctx, subject, scope, holdings):
    if not subject.usual_date or not subject.scheme_id or not any(r.scheme_id == str(subject.scheme_id) for r in holdings):
        raise MiraError('not_found', ctx.language)
    folios = ctx.db.scalars(select(Folio).where(Folio.household_member_id.in_(scope.member_ids), Folio.scheme_id == subject.scheme_id)).all()
    newest = max((f.last_seen_as_of for f in folios if f.last_seen_as_of), default=None)
    buys = ctx.db.scalars(select(Transaction).where(Transaction.folio_id.in_([f.id for f in folios]),
        Transaction.type.in_(BUYS), Transaction.date >= subject.usual_date-timedelta(days=SIP_WINDOW_DAYS),
        Transaction.date <= min(ctx.today, subject.usual_date+timedelta(days=SIP_WINDOW_DAYS)))).all()
    verdict = 'q' if newest is None or newest < subject.usual_date else 'x' if buys else 'q'
    return Investigation('explain.why_moved.sip', (Guess('guess.sip', verdict, {'date': subject.usual_date}),),
        confidence([Guess('guess.sip', verdict, {})]), ('open.sip_statement',) if verdict == 'q' else (),
        {}, newest, None, False, subject, scope.member_ids)


def investigate(ctx, subject: Subject) -> Investigation:
    scope = scope_for(ctx, subject)
    with ctx.db.no_autoflush:
        holdings = stored_holdings(ctx, scope)
        if subject.kind == 'fund':
            result = _fund(ctx, subject, scope, holdings)
        elif subject.kind == 'sip':
            result = _sip(ctx, subject, scope, holdings)
        else:
            result = _total_or_sector(ctx, subject, scope)
        from app.services.mira.detective.history import corrections
        return replace(result, corrections=corrections(ctx, subject, scope.member_ids))


def score_yesterday(db, on) -> int:
    from app.services.mira.detective.history import score_yesterday as score
    return score(db, on)
