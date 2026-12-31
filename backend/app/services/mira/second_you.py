"""Read-only replay. Incomplete statement histories never become a hypothetical return."""
import calendar
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date, timedelta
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
from app.services.lot_rules import paid_amount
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


def second_you(ctx, member, *, _daily=False, _until=None) -> SecondYou:
    scope = pack_scope(ctx, MemberIn(member_id=member))
    if not scope.member_ids:
        return _missing(ctx, scope, 'second_you_empty')
    if member is None and len(scope.member_ids) > 1:
        folios = ctx.db.scalars(select(Folio).join(Transaction, Transaction.folio_id == Folio.id).where(
            Folio.household_member_id.in_(scope.member_ids), Transaction.date <= ctx.today).distinct()).all()
        if not folios:
            return _missing(ctx, scope, 'second_you_empty')
        refs = _references(ctx.db, folios)
        end = min(statement_date(f, refs, ctx.today) for f in folios)
        members = {f.household_member_id for f in folios}
        people = [second_you(replace(ctx, today=end), mid, _daily=True) for mid in scope.member_ids if mid in members]
        if any(p.you is None for p in people):
            return _missing(ctx, scope, 'second_you_family_incomplete', tuple(s for p in people for s in p.missing))
        end = min(p.as_of for p in people)
        if any(p.as_of != end for p in people):
            people = [second_you(replace(ctx, today=end), mid, _daily=True, _until=end) for mid in scope.member_ids if mid in members]
        days = sorted(set.union(*({p.x for p in person.points} for person in people)))
        points = []
        for d in days:
            latest = [next((p for p in reversed(person.points) if p.x <= d), None) for person in people]
            points.append(Point(x=d, y=str(_round(sum((Decimal(p.y) for p in latest if p), ZERO))),
                                y2=str(_round(sum((Decimal(p.y2) for p in latest if p), ZERO)))))
        you, other = _round(sum((p.you for p in people), ZERO)), _round(sum((p.other for p in people), ZERO))
        difference = you - other
        decisions = _decisions([d for p in people for d in p.decisions], difference)
        return SecondYou(you, other, difference,
            decisions, tuple(_sample(points)), sum((p.paid_in for p in people), ZERO), sum((p.cash for p in people), ZERO),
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
        refs = _references(ctx.db, folios)
        end = min([prices[sid][-1][0] for sid in used] +
                  [statement_date(f, refs, _until or ctx.today) for f in folios if any(t.folio_id == f.id for t in rows)])
        end = min(max(d for d, _ in prices[sid] if d <= end) for sid in used)
        rows = [t for t in rows if t.date <= end]
        by_folio = {f.id:[t for t in rows if t.folio_id == f.id] for f in folios}
        baseline, decisions, switches, payouts = [], [], [], []
        # A unit kept after a decision earns subsequent distributions as well as its final NAV.
        def unit_value(txns, sid, on):
            units, cash = Decimal('1'), ZERO
            for t in txns:
                if t.date <= on or t.type not in {T.DIVIDEND_PAYOUT, T.DIVIDEND_REINVEST}:
                    continue
                held = _process_folio_lots([r for r in txns if r.date < t.date])[0]
                if held <= 0:
                    continue
                if t.type == T.DIVIDEND_PAYOUT:
                    cash += units * paid_amount(t) / held
                else:
                    units *= 1 + t.units / held
            return units * _at(prices[sid], end) + cash
        for folio in folios:
            folio_start = len(baseline)
            txns, sid = by_folio[folio.id], folio.scheme_id
            if not txns:
                continue
            for tx in txns:
                if tx.type in {T.PURCHASE, T.OPENING_BALANCE, T.GIFT_IN, T.BONUS}:
                    amount = paid_amount(tx) if tx.type == T.PURCHASE else tx.units * (_at(prices[sid], tx.date) or tx.nav) if tx.type == T.OPENING_BALANCE else ZERO
                    baseline.append((tx.date, sid, tx.units, amount))
                elif tx.type in {T.REDEMPTION, T.SWITCH_OUT, T.SWITCH_IN}:
                    sign = 1 if tx.type == T.SWITCH_IN else -1
                    delta = sign * (tx.units * unit_value(txns, sid, tx.date) - paid_amount(tx))
                    if tx.type == T.REDEMPTION:
                        decisions.append(Decision('sale', tx.date, _round(delta)))
                    else:
                        switches.append((tx, delta))
            reference = min(end, statement_date(folio, refs, ctx.today))
            streams = sip_streams(txns, reference)
            for stream in streams:
                if stream.frequent:
                    return _missing(ctx, scope, 'second_you_sip_end_unknown')
                stopped = is_stopped(stream, _process_folio_lots(txns)[0], reference)
                first, first_net = stream.paid[0]
                first_tx = next(t for t in txns if t.type == T.PURCHASE_SIP and (t.date,t.amount) == stream.paid[0])
                amount = paid_amount(first_tx)
                actual = [t for t in txns if t.type == T.PURCHASE_SIP and (t.date,t.amount) in stream.paid]
                scheduled = []
                n = 0
                while True:
                    index = first.year * 12 + first.month - 1 + n * stream.every
                    year, month = divmod(index, 12); month += 1
                    on = date(year, month, min(first.day, calendar.monthrange(year, month)[1]))
                    if on > end:
                        break
                    n += 1
                    # A gap inside the same stream is a bank miss in both histories.
                    if on <= stream.last_date and not any(abs((d-on).days) <= 7 for d, _ in stream.paid):
                        continue
                    if on > stream.last_date and not stopped:
                        continue
                    nav = _at(prices[sid], on, following=True)
                    if nav is None or nav <= 0:
                        return _missing(ctx, scope, 'second_you_prices_missing')
                    price_day = next(d for d, p in prices[sid] if d >= on)
                    paid_tx = next((t for t in actual if abs((t.date-on).days) <= 7), None)
                    units = paid_tx.units if paid_tx is not None and paid_amount(paid_tx) == amount else (first_net / nav).quantize(Decimal('.001'),rounding=ROUND_HALF_UP)
                    scheduled.append((price_day, sid, units, amount))
                baseline.extend(scheduled)
                if stopped or any(paid_amount(t) != amount for t in actual):
                    paid = list(stream.paid)
                    delta = sum((t.units * unit_value(txns, sid, t.date) - paid_amount(t) for t in actual), ZERO)
                    delta -= sum((units * unit_value(txns, sid, d) - value for d, _, units, value in scheduled), ZERO)
                    decisions.append(Decision('stopped' if stopped else 'amount', stream.due(1) if stopped else next(t.date for t in actual if paid_amount(t) != amount), _round(delta)))
            for t in txns:
                if t.type not in {T.DIVIDEND_PAYOUT,T.DIVIDEND_REINVEST}:
                    continue
                held = _process_folio_lots([r for r in txns if r.date < t.date])[0]
                if held <= 0:
                    return _missing(ctx, scope, 'second_you_dividend_units_unknown')
                units = sum((u for d, s, u, _ in baseline[folio_start:] if s == sid and d <= t.date), ZERO)
                if t.type == T.DIVIDEND_PAYOUT:
                    payouts.append((t.date, paid_amount(t) * units / held))
                else:
                    baseline.append((t.date, sid, t.units * units / held, ZERO))
        outgoing = [(t, value) for t, value in switches if t.type == T.SWITCH_OUT]
        incoming = [(t, value) for t, value in switches if t.type == T.SWITCH_IN]
        used = set()
        def matches(out, into):
            return abs(paid_amount(out)-paid_amount(into)) <= paid_amount(out)*Decimal('0.005') and 0 <= (into.date-out.date).days <= 7
        for out, value in outgoing:
            candidates = [(t, delta) for t, delta in incoming if t.id not in used and matches(out, t)]
            if not candidates:
                return _missing(ctx, scope, 'second_you_switch_pair_unknown')
            into, delta = min(candidates, key=lambda pair: (abs(paid_amount(out)-paid_amount(pair[0])), pair[0].date, str(pair[0].id)))
            used.add(into.id)
            decisions.append(Decision('switch', out.date, _round(value+delta-paid_amount(out)+paid_amount(into))))
        if len(used) != len(incoming):
            return _missing(ctx, scope, 'second_you_switch_pair_unknown')
        folio_scheme = {f.id:f.scheme_id for f in folios}
        def values(on):
            actual = sum((_process_folio_lots([t for t in txns if t.date <= on])[0] * (_at(prices[folio_scheme[fid]], on) or ZERO)
                          for fid, txns in by_folio.items()), ZERO)
            cashflows = [t for t in rows if t.date <= on]
            funding = sum((paid_amount(t) for t in cashflows if t.type in {T.PURCHASE,T.PURCHASE_SIP}), ZERO)
            funding += sum((t.units * (_at(prices[folio_scheme[t.folio_id]], t.date) or t.nav)
                            for t in cashflows if t.type == T.OPENING_BALANCE), ZERO)
            received = sum((signed for t, signed in net_signed_flows([t for t in cashflows if t.type in {T.REDEMPTION,T.DIVIDEND_PAYOUT,T.TDS}]) ), ZERO)
            other_paid = sum((amount for d, _, _, amount in baseline if d <= on), ZERO)
            other_value = sum((units * (_at(prices[sid], on) or ZERO) for d, sid, units, _ in baseline if d <= on), ZERO)
            dividends = sum((amount for d, amount in payouts if d <= on), ZERO)
            return actual + received, other_value + funding - other_paid + dividends, funding, other_paid, received
        you, other, paid_in, other_paid, received = values(end)
        if not _daily:
            you, other = _round(you), _round(other)
        difference = you - other
        if not decisions and difference:
            return _missing(ctx, scope, 'second_you_replay_difference')
        remainder = difference - sum((d.amount for d in decisions), ZERO)
        if abs(remainder) > Decimal(len(decisions)+2) / 2:
            return _missing(ctx, scope, 'second_you_unattributed_change')
        days = [rows[0].date + timedelta(days=n) for n in range((end-rows[0].date).days+1)]
        def shown(value):
            return str(value if _daily else _round(value))
        points = tuple(Point(x=d.isoformat(), y=shown(values(d)[0]), y2=shown(values(d)[1])) for d in (days if _daily else _sample(days)))
        return SecondYou(you, other, difference, tuple(decisions) if _daily else _decisions(decisions, difference), points, paid_in, received,
            other_paid, paid_in+received-other_paid, missing_lines(ctx, scope),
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
