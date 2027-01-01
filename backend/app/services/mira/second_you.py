"""Read-only replay. Incomplete statement histories never become a hypothetical return."""
import calendar
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import func, select

from app.models.enums import TransactionType as T
from app.models.folio import Folio
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.services.admin.degraded import record_degraded
from app.services.dashboard.sip import sip_streams, is_stopped, statement_date, _references, _without_reversed
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES
from app.services.lot_rules import apply_lot_rules, paid_amount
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


@dataclass(frozen=True, slots=True)
class _Trade:
    id: UUID
    folio_id: UUID
    type: T
    date: date
    amount: Decimal
    units: Decimal
    nav: Decimal
    stamp_duty: Decimal | None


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


def _at(prices, on, *, following=False, dates=None):
    dates = dates if dates is not None else [d for d, _ in prices]
    index = bisect_left(dates, on) if following else bisect_right(dates, on) - 1
    return prices[index][1] if 0 <= index < len(prices) else None


def second_you(ctx, member, *, _daily=False, _until=None, _dates=None) -> SecondYou:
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
        latest = list(ctx.db.scalars(select(func.max(NavHistory.date)).where(
            NavHistory.scheme_id.in_({f.scheme_id for f in folios}), NavHistory.date <= end)
            .group_by(NavHistory.scheme_id)))
        if len(latest) != len({f.scheme_id for f in folios}):
            return _missing(ctx, scope, 'second_you_prices_missing')
        end = min(latest)
        start = ctx.db.scalar(select(func.min(Transaction.date)).where(
            Transaction.folio_id.in_([f.id for f in folios]), Transaction.date <= end))
        if start is None:                      # everything was bought after the newest price we have
            return _missing(ctx, scope, 'second_you_prices_missing')
        dates = _sample([start + timedelta(days=n) for n in range((end-start).days+1)])
        people = [second_you(replace(ctx, today=end), mid, _daily=True, _until=end, _dates=dates)
                  for mid in scope.member_ids if mid in members]
        if any(p.you is None for p in people):
            return _missing(ctx, scope, 'second_you_family_incomplete', tuple(s for p in people for s in p.missing))
        days = [d.isoformat() for d in dates]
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
        rows = [_Trade(*row) for row in ctx.db.execute(select(Transaction.id, Transaction.folio_id,
            Transaction.type, Transaction.date, Transaction.amount, Transaction.units, Transaction.nav,
            Transaction.stamp_duty).where(Transaction.folio_id.in_([f.id for f in folios]),
            Transaction.date <= ctx.today).order_by(Transaction.date, Transaction.id))]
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
        price_days = {sid: [d for d, _ in rows] for sid, rows in prices.items()}
        used_folios = {t.folio_id for t in rows}
        used = {f.scheme_id for f in folios if f.id in used_folios}
        if any(not prices[sid] for sid in used):
            return _missing(ctx, scope, 'second_you_prices_missing')
        refs = _references(ctx.db, folios)
        end = min([prices[sid][-1][0] for sid in used] +
                  [statement_date(f, refs, _until or ctx.today) for f in folios if f.id in used_folios])
        end = min(max(d for d, _ in prices[sid] if d <= end) for sid in used)
        if _until is not None:
            end = _until
        rows = [t for t in rows if t.date <= end]
        removed = set()
        for folio in folios:
            txns = [t for t in rows if t.folio_id == folio.id]
            valid = {t.id for t in _without_reversed(txns)}
            cancelled = [t for t in txns if t.type == T.PURCHASE_SIP and t.id not in valid]
            removed.update(t.id for t in cancelled)
            for reversal in sorted((t for t in txns if t.type == T.REVERSAL), key=lambda t: t.date):
                hits = [t for t in cancelled if 0 <= (reversal.date-t.date).days <= 30
                        and abs(t.units) == abs(reversal.units)]
                if hits:
                    cancelled.remove(max(hits, key=lambda t: t.date))
                    removed.add(reversal.id)
        rows = [t for t in rows if t.id not in removed]
        if not rows:
            return _missing(ctx, scope, 'second_you_empty')
        by_folio = {f.id: [] for f in folios}
        for tx in rows:
            by_folio[tx.folio_id].append(tx)
        unit_days, unit_values = {}, {}
        for fid, txns in by_folio.items():
            lots, days, values = [], [], []
            for tx in txns:
                apply_lot_rules(lots, tx.type, tx.units, ZERO, lambda units, nav: [units, nav])
                days.append(tx.date)
                values.append(sum((lot[0] for lot in lots), ZERO))
            unit_days[fid], unit_values[fid] = days, values
        def units_at(fid, on, *, before=False):
            index = (bisect_left(unit_days[fid], on) if before else bisect_right(unit_days[fid], on)) - 1
            return unit_values[fid][index] if index >= 0 else ZERO
        baseline, decisions, switches, payouts = [], [], [], []
        def payout_net(t, txns):
            gross = sum((paid_amount(r) for r in txns if r.type == T.DIVIDEND_PAYOUT and r.date == t.date), ZERO)
            withheld = sum((abs(r.amount) for r in txns if r.type == T.TDS and r.date == t.date), ZERO)
            return paid_amount(t) * (1 - withheld / gross) if gross else ZERO
        # A unit kept after a decision earns subsequent distributions as well as its final NAV.
        def unit_value(txns, sid, on):
            units, cash = Decimal('1'), ZERO
            for t in txns:
                if t.date <= on or t.type not in {T.DIVIDEND_PAYOUT, T.DIVIDEND_REINVEST}:
                    continue
                held = units_at(t.folio_id, t.date, before=True)
                if held <= 0:
                    continue
                if t.type == T.DIVIDEND_PAYOUT:
                    cash += units * payout_net(t, txns) / held
                else:
                    units *= 1 + t.units / held
            return units * _at(prices[sid], end, dates=price_days[sid]) + cash
        for folio in folios:
            folio_start = len(baseline)
            txns, sid = by_folio[folio.id], folio.scheme_id
            if not txns:
                continue
            for tx in txns:
                if tx.type in {T.PURCHASE, T.OPENING_BALANCE, T.GIFT_IN, T.BONUS}:
                    amount = paid_amount(tx) if tx.type == T.PURCHASE else tx.units * (_at(prices[sid], tx.date, dates=price_days[sid]) or tx.nav) if tx.type == T.OPENING_BALANCE else ZERO
                    baseline.append((tx.date, sid, tx.units, amount))
                elif tx.type in {T.REDEMPTION, T.SWITCH_OUT, T.SWITCH_IN}:
                    sign = 1 if tx.type == T.SWITCH_IN else -1
                    delta = sign * (tx.units * unit_value(txns, sid, tx.date) - paid_amount(tx))
                    if tx.type == T.REDEMPTION:
                        decisions.append(Decision('sale', tx.date, _round(delta)))
                    else:
                        switches.append((tx, delta))
            reference = min(end, statement_date(folio, refs, ctx.today))
            streams = []
            for stream in sorted(sip_streams(txns, reference), key=lambda s: s.first_date):
                # Only a stopped, non-overlapping stream can resume as this SIP.
                prior = [(old, gaps) for old, gaps in streams if not old.frequent and not stream.frequent
                    and (old.last_date.year, old.last_date.month) < (stream.first_date.year, stream.first_date.month)
                    and (is_stopped(old, Decimal('1'), stream.first_date) or len(stream.paid) > 1
                         or len(old.paid) == 1 and (stream.first_date.year-old.last_date.year)*12
                            + stream.first_date.month-old.last_date.month == 1)]
                if prior:
                    old, gaps = min(prior, key=lambda pair: abs(pair[0].amount-stream.paid[0][1]))
                    if is_stopped(old, Decimal('1'), stream.first_date):
                        gaps.append((old.due(1), stream.first_date))
                    old.paid.extend(stream.paid)
                else:
                    streams.append((stream, []))
            unclaimed = [t for t in txns if t.type == T.PURCHASE_SIP]
            def claim(day, amount):               # two equal SIPs can be paid on one day: each payment belongs to one of them
                tx = next(t for t in unclaimed if (t.date, t.amount) == (day, amount))
                unclaimed.remove(tx)
                return tx
            for stream, restarts in streams:
                if stream.frequent:
                    return _missing(ctx, scope, 'second_you_sip_end_unknown')
                stopped = is_stopped(stream, units_at(folio.id, end), reference)
                first, first_net = stream.paid[0]
                actual = [claim(*paid) for paid in stream.paid]
                amount = paid_amount(actual[0])
                by_slot, extra = _by_slot(actual, first, stream.every)
                scheduled = []
                n = 0
                while True:
                    index = first.year * 12 + first.month - 1 + n * stream.every
                    year, month = divmod(index, 12); month += 1
                    on = date(year, month, min(first.day, calendar.monthrange(year, month)[1]))
                    slot, paid_tx = on, by_slot.get(n * stream.every)
                    # The month's debit can precede the registration day.
                    on = paid_tx.date if paid_tx is not None else on
                    if on > end:
                        break
                    n += 1
                    # A gap inside the same stream is a bank miss in both histories.
                    resumed_gap = any((a.year, a.month) <= (slot.year, slot.month) < (b.year, b.month) for a, b in restarts)
                    if on <= stream.last_date and paid_tx is None and not resumed_gap:
                        continue
                    if on > stream.last_date and not stopped:
                        continue
                    nav = _at(prices[sid], on, following=True, dates=price_days[sid])
                    if nav is None or nav <= 0:
                        return _missing(ctx, scope, 'second_you_prices_missing')
                    price_day = price_days[sid][bisect_left(price_days[sid], on)]
                    units = paid_tx.units if paid_tx is not None and paid_amount(paid_tx) == amount else (first_net / nav).quantize(Decimal('.001'),rounding=ROUND_HALF_UP)
                    scheduled.append((price_day, sid, units, amount))
                for t in extra:                 # a payment beside the monthly ones was made in both histories
                    scheduled.append((t.date, sid, t.units, paid_amount(t)))
                baseline.extend(scheduled)
                if stopped or restarts or any(paid_amount(t) != amount for t in actual):
                    paid = list(stream.paid)
                    delta = sum((t.units * unit_value(txns, sid, t.date) - paid_amount(t) for t in actual), ZERO)
                    delta -= sum((units * unit_value(txns, sid, d) - value for d, _, units, value in scheduled), ZERO)
                    decisions.append(Decision('stopped' if stopped or restarts else 'amount', restarts[0][0] if restarts else stream.due(1) if stopped else next(t.date for t in actual if paid_amount(t) != amount), _round(delta)))
            for t in txns:
                if t.type not in {T.DIVIDEND_PAYOUT,T.DIVIDEND_REINVEST}:
                    continue
                held = units_at(t.folio_id, t.date, before=True)
                if held <= 0:
                    return _missing(ctx, scope, 'second_you_dividend_units_unknown')
                units = sum((u for d, s, u, _ in baseline[folio_start:] if s == sid and d <= t.date), ZERO)
                if t.type == T.DIVIDEND_PAYOUT:
                    payouts.append((t.date, payout_net(t, txns) * units / held))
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
        def prefix(items):
            days, totals, total = [], [], ZERO
            for on, value in sorted(items, key=lambda item: item[0]):
                total += value
                days.append(on)
                totals.append(total)
            def at(on):
                index = bisect_right(days, on) - 1
                return totals[index] if index >= 0 else ZERO
            return at
        funding_at = prefix((t.date, paid_amount(t)) for t in rows if t.type in {T.PURCHASE, T.PURCHASE_SIP})
        opening_at = prefix((t.date, t.units * (_at(prices[folio_scheme[t.folio_id]], t.date,
            dates=price_days[folio_scheme[t.folio_id]]) or t.nav)) for t in rows if t.type == T.OPENING_BALANCE)
        received_at = prefix((t.date, paid_amount(t) if t.type == T.REDEMPTION else payout_net(t, by_folio[t.folio_id]))
            for t in rows if t.type in {T.REDEMPTION, T.DIVIDEND_PAYOUT})
        computed = {}
        def values(on):
            if on in computed:
                return computed[on]
            marks = {sid: _at(rows, on, dates=price_days[sid]) or ZERO for sid, rows in prices.items()}
            actual = sum((units_at(fid, on) * marks.get(folio_scheme[fid], ZERO)
                          for fid, txns in by_folio.items()), ZERO)
            funding = funding_at(on) + opening_at(on)
            received = received_at(on)
            other_paid = sum((amount for d, _, _, amount in baseline if d <= on), ZERO)
            other_value = sum((units * marks[sid] for d, sid, units, _ in baseline if d <= on), ZERO)
            dividends = sum((amount for d, amount in payouts if d <= on), ZERO)
            # Whoever paid in less still has that money: it is cash in hand, so neither side falls below zero.
            you_kept, other_kept = max(ZERO, other_paid - funding), max(ZERO, funding - other_paid)
            cash = received + you_kept
            computed[on] = (actual + cash, other_value + dividends + other_kept, funding, other_paid, cash)
            return computed[on]
        you, other, paid_in, other_paid, received = values(end)
        if not _daily:
            you, other = _round(you), _round(other)
        difference = you - other
        if not decisions and difference:
            return _missing(ctx, scope, 'second_you_replay_difference')
        remainder = difference - sum((d.amount for d in decisions), ZERO)
        if abs(remainder) > Decimal(len(decisions)+2) / 2:
            return _missing(ctx, scope, 'second_you_unattributed_change')
        days = _dates if _dates is not None else _sample([rows[0].date + timedelta(days=n) for n in range((end-rows[0].date).days+1)])
        def shown(value):
            return str(value if _daily else _round(value))
        points = tuple(Point(x=d.isoformat(), y=shown(values(d)[0]), y2=shown(values(d)[1])) for d in days)
        return SecondYou(you, other, difference, tuple(decisions) if _daily else _decisions(decisions, difference), points, paid_in, received,
            other_paid, paid_in+received-other_paid, () if _daily else missing_lines(ctx, scope),
            'second_you.gain' if difference > 0 else 'second_you.cost' if difference < 0 else 'second_you.none', end)


def _by_slot(payments, first, every):
    """Which instalment each payment is, counted in months from the first, and the payments that are none.

    A debit on the 30th can slip to the 2nd: then two fall in one month and none in the month before."""
    slots, extra = {}, []
    ordered = sorted(payments, key=lambda t: t.date)
    later = Counter((t.date.year, t.date.month) for t in ordered)
    for i, t in enumerate(ordered):
        later[(t.date.year, t.date.month)] -= 1
        month = (t.date.year - first.year) * 12 + t.date.month - first.month
        later_twin = later[(t.date.year, t.date.month)] > 0
        choices = [month] if t.date.day > 10 else [month - 1, month] if later_twin else [month, month - 1]
        slot = next((c for c in choices if c >= 0 and c % every == 0 and c not in slots), None)
        if slot is None:
            extra.append(t)
        else:
            slots[slot] = t
    return slots, extra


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
