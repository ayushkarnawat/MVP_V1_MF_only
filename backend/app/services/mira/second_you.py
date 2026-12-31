"""Read-only replay. Incomplete statement histories never become a hypothetical return."""
import calendar
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select

from app.models.enums import TransactionType as T
from app.models.folio import Folio
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.services.admin.degraded import record_degraded
from app.services.dashboard.holdings import _process_folio_lots
from app.services.dashboard.sip import sip_streams, is_stopped, statement_date, _references
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES, net_signed_flows
from app.services.mira import sheet
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, rupees
from app.services.mira.schemas import ChartBlock, FigureBlock, MissingBlock, Point, Row, RowsBlock, SentenceBlock, WideSheet
from app.services.mira.skills.base import MemberIn, SkillContext
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import missing_lines
from app.services.mira.status import load_status
from app.services.mira.templates import say, sentences

ZERO = Decimal('0')


@dataclass(frozen=True)
class Decision:
    kind: str
    on: date | None
    amount: Decimal
    count: int = 1


@dataclass(frozen=True)
class SecondYou:
    you: Decimal | None
    other: Decimal | None
    difference: Decimal | None
    decisions: tuple[Decision, ...]
    points: tuple[Point, ...]
    paid_in: Decimal = ZERO
    cash: Decimal = ZERO
    other_paid_in: Decimal = ZERO
    other_cash: Decimal = ZERO
    missing: tuple[str, ...] = ()
    message_key: str = 'second_you.none'
    as_of: date | None = None


def _round(value):
    return value.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def _missing(ctx, scope, kind, extra=()):
    record_degraded('mira', kind, 'second_you', 'Stored history cannot support this comparison')
    return SecondYou(None, None, None, (), (), missing=missing_lines(ctx, scope)+tuple(extra)+(say('error.figure_check', ctx.language),))


def _at(prices, on, *, following=False):
    return next((p for d, p in (prices if following else reversed(prices)) if (d >= on if following else d <= on)), None)


def second_you(ctx, member) -> SecondYou:
    scope = pack_scope(ctx, MemberIn(member_id=member))
    if not scope.member_ids:
        return _missing(ctx, scope, 'second_you_empty')
    if member is None and len(scope.member_ids) > 1:
        people = [second_you(ctx, mid) for mid in scope.member_ids]
        if any(p.you is None for p in people):
            return _missing(ctx, scope, 'second_you_family_incomplete', tuple(s for p in people for s in p.missing))
        # A single chart must compare the same price date for every person.
        if len({p.as_of for p in people}) > 1:
            return _missing(ctx, scope, 'second_you_price_dates')
        days = sorted(set.intersection(*({p.x for p in person.points} for person in people)))
        points = []
        for d in days:
            latest = [next((p for p in reversed(person.points) if p.x <= d), None) for person in people]
            points.append(Point(x=d, y=str(sum((Decimal(p.y) for p in latest if p), ZERO)),
                                y2=str(sum((Decimal(p.y2) for p in latest if p), ZERO))))
        difference = sum((p.difference for p in people), ZERO)
        decisions = _decisions([d for p in people for d in p.decisions], difference)
        return SecondYou(sum((p.you for p in people), ZERO), sum((p.other for p in people), ZERO), difference,
            decisions, tuple(_sample(points)), sum((p.paid_in for p in people), ZERO), ZERO,
            sum((p.other_paid_in for p in people), ZERO), sum((p.other_cash for p in people), ZERO),
            message_key='second_you.gain' if difference > 0 else 'second_you.cost' if difference < 0 else 'second_you.none', as_of=people[0].as_of)
    with ctx.db.no_autoflush:
        folios = ctx.db.scalars(select(Folio).where(Folio.household_member_id.in_(scope.member_ids))).all()
        rows = ctx.db.scalars(select(Transaction).where(Transaction.folio_id.in_([f.id for f in folios]),
            Transaction.date <= ctx.today).order_by(Transaction.date, Transaction.id)).all()
        if not rows:
            return _missing(ctx, scope, 'second_you_empty')
        if any(f.has_coverage_gap for f in folios):
            return _missing(ctx, scope, 'second_you_statement_gap', (say('second_you.gap', ctx.language,
                since=day(min(t.date for t in rows), ctx.language), until=day(ctx.today, ctx.language)),))
        schemes = {s.id:s for s in ctx.db.scalars(select(Scheme).where(Scheme.id.in_({f.scheme_id for f in folios})))}
        if any(not s.is_active for s in schemes.values()):
            return _missing(ctx, scope, 'second_you_successor_unknown')
        prices = defaultdict(list)
        for sid, on, nav in ctx.db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
                NavHistory.scheme_id.in_(schemes), NavHistory.date <= ctx.today).order_by(NavHistory.date)):
            prices[sid].append((on, nav))
        used = {f.scheme_id for f in folios if any(t.folio_id == f.id for t in rows)}
        if any(not prices[sid] for sid in used):
            return _missing(ctx, scope, 'second_you_prices_missing')
        end = min(prices[sid][-1][0] for sid in used)
        rows = [t for t in rows if t.date <= end]
        by_folio = {f.id:[t for t in rows if t.folio_id == f.id] for f in folios}
        baseline, decisions, switches = [], [], []
        refs = _references(ctx.db, folios)
        for folio in folios:
            txns, sid = by_folio[folio.id], folio.scheme_id
            if not txns:
                continue
            for tx in txns:
                if tx.type in {T.PURCHASE, T.OPENING_BALANCE, T.GIFT_IN, T.BONUS, T.DIVIDEND_REINVEST}:
                    amount = tx.amount if tx.type == T.PURCHASE else tx.units * (_at(prices[sid], tx.date) or tx.nav) if tx.type == T.OPENING_BALANCE else ZERO
                    baseline.append((tx.date, sid, tx.units, amount))
                elif tx.type in {T.REDEMPTION, T.SWITCH_OUT, T.SWITCH_IN}:
                    sign = 1 if tx.type == T.SWITCH_IN else -1
                    delta = sign * (tx.units * _at(prices[sid], end) - tx.amount)
                    if tx.type == T.REDEMPTION:
                        decisions.append(Decision('sale', tx.date, _round(delta)))
                    else:
                        switches.append((tx, delta))
            reference = min(end, statement_date(folio, refs, ctx.today))
            streams = sip_streams(txns, reference)
            for stream in streams:
                if stream.frequent or is_stopped(stream, _process_folio_lots(txns)[0], reference):
                    return _missing(ctx, scope, 'second_you_sip_end_unknown')
                first, amount = stream.paid[0]
                scheduled = []
                n = 0
                while True:
                    index = first.year * 12 + first.month - 1 + n * stream.every
                    year, month = divmod(index, 12); month += 1
                    on = date(year, month, min(first.day, calendar.monthrange(year, month)[1]))
                    if on > end:
                        break
                    nav = _at(prices[sid], on, following=True)
                    if nav is None or nav <= 0:
                        return _missing(ctx, scope, 'second_you_prices_missing')
                    price_day = next(d for d, p in prices[sid] if d >= on)
                    scheduled.append((price_day, sid, amount / nav, amount))
                    n += 1
                if len(scheduled) != len(stream.paid):
                    # The ledger does not distinguish a bank failure from an intentional pause/planned end.
                    return _missing(ctx, scope, 'second_you_sip_gap_unknown')
                baseline.extend(scheduled)
                if any(a != amount for _, a in stream.paid):
                    paid = list(stream.paid)
                    actual = [t for t in txns if t.type == T.PURCHASE_SIP and (t.date,t.amount) in paid]
                    delta = sum((t.units * _at(prices[sid], end) - t.amount for t in actual), ZERO)
                    delta -= sum((units * _at(prices[sid], end) - value for _, _, units, value in scheduled), ZERO)
                    decisions.append(Decision('amount', next(d for d,a in paid if a != amount), _round(delta)))
        outgoing = [(t, value) for t, value in switches if t.type == T.SWITCH_OUT]
        incoming = [(t, value) for t, value in switches if t.type == T.SWITCH_IN]
        used = set()
        def matches(out, into):
            return out.amount == into.amount and 0 <= (into.date-out.date).days <= 7
        for out, value in outgoing:
            candidates = [(t, delta) for t, delta in incoming if matches(out, t)]
            if len(candidates) != 1 or sum(matches(t, candidates[0][0]) for t, _ in outgoing) != 1:
                return _missing(ctx, scope, 'second_you_switch_pair_unknown')
            into, delta = candidates[0]
            used.add(into.id)
            decisions.append(Decision('switch', out.date, _round(value+delta)))
        if len(used) != len(incoming):
            return _missing(ctx, scope, 'second_you_switch_pair_unknown')
        folio_scheme = {f.id:f.scheme_id for f in folios}
        def values(on):
            actual = sum((_process_folio_lots([t for t in txns if t.date <= on])[0] * (_at(prices[folio_scheme[fid]], on) or ZERO)
                          for fid, txns in by_folio.items()), ZERO)
            cashflows = [t for t in rows if t.date <= on and t.type in _FUND_RELEVANT_TYPES]
            funding = -sum((signed for _, signed in net_signed_flows(cashflows, frozenset({T.SWITCH_IN}))), ZERO)
            funding += sum((t.units * (_at(prices[folio_scheme[t.folio_id]], t.date) or t.nav) - t.amount
                            for t in cashflows if t.type == T.OPENING_BALANCE), ZERO)
            other_paid = sum((amount for d, _, _, amount in baseline if d <= on), ZERO)
            other_value = sum((units * (_at(prices[sid], on) or ZERO) for d, sid, units, _ in baseline if d <= on), ZERO)
            return actual, other_value + funding - other_paid, funding, other_paid
        you, other, paid_in, other_paid = values(end)
        you, other = _round(you), _round(other)
        difference = you - other
        if not decisions and difference:
            return _missing(ctx, scope, 'second_you_replay_difference')
        remainder = difference - sum((d.amount for d in decisions), ZERO)
        if abs(remainder) > Decimal(len(decisions)+2) / 2:
            return _missing(ctx, scope, 'second_you_unattributed_change')
        days = sorted({d for series in prices.values() for d, _ in series if rows[0].date <= d <= end})
        points = tuple(Point(x=d.isoformat(), y=str(_round(values(d)[0])), y2=str(_round(values(d)[1]))) for d in _sample(days))
        return SecondYou(you, other, difference, _decisions(decisions, difference), points, paid_in, ZERO,
            other_paid, paid_in-other_paid, missing_lines(ctx, scope),
            'second_you.gain' if difference > 0 else 'second_you.cost' if difference < 0 else 'second_you.none', end)


def _sample(rows):
    return rows if len(rows) <= 60 else [rows[i*(len(rows)-1)//59] for i in range(60)]


def _decisions(decisions, difference):
    ordered = sorted((d for d in decisions if d.kind != 'others'), key=lambda d:-abs(d.amount))
    top = ordered[:2]
    remainder = difference - sum((d.amount for d in top), ZERO)
    count = sum(d.count for d in decisions) - sum(d.count for d in top)
    if count or remainder:
        top.append(Decision('others', None, remainder, count))
    return tuple(top)


def word(key, lang, **slots):
    if key not in sentences():
        record_degraded('mira', 'wording_unavailable', 'second_you', 'Approved second-you wording unavailable')
        return ''
    return say(key, lang, **slots)


@sheet('second_you')
def second_you_sheet(db, user, *, id=None, month=None, member_id=None):
    from uuid import UUID
    from app.services.mira.briefing import visible_members
    from app.services.mira.dates import today_ist
    status = load_status(db, user)
    ctx = SkillContext(db, user, [m.id for m in visible_members(db,user)], '', today_ist(), status.language)
    selected = member_id or (id if id not in {None, 'all', 'family'} else None)
    try:
        member = UUID(str(selected)) if selected else None
    except ValueError:
        raise MiraError('not_found', status.language) from None
    result = second_you(ctx, member)
    lang = ctx.language
    title = word('second_you.title', lang)
    if result.you is None:
        missing = ' '.join(result.missing)
        return WideSheet(sheet='second_you',id=id or member_id or 'family', title=title,subtitle='',left=[],
            right=[MissingBlock(type='missing',title=say('missing.title',lang),text=missing,plain=missing)])
    caption = say('second_you.fair', lang)
    rows = [Row(label=say('second_you.others',lang,count=d.count) if d.kind == 'others' else word(f'second_you.decision.{d.kind}',lang,
                date=day(d.on,lang)), value=rupees(d.amount),mark='ok' if d.amount >= 0 else 'nn',mark_text=rupees(d.amount)) for d in result.decisions]
    return WideSheet(sheet='second_you',id=id or member_id or 'family',title=title,
        subtitle=say('check.prices',lang,date=day(result.as_of,lang)),left=[ChartBlock(type='chart',chart='line',points=list(result.points),plain=caption),
        SentenceBlock(type='sentence',text=caption,plain=caption)],right=[SentenceBlock(type='sentence',text=say(result.message_key,lang),plain=say(result.message_key,lang)),
        FigureBlock(type='figure',value=rupees(abs(result.difference)),tone='plain',plain=rupees(abs(result.difference))),
        RowsBlock(type='rows',style='checks',rows=rows,plain='\n'.join(f'{r.label} {r.value}' for r in rows))])
