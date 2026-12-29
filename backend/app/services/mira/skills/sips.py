"""Statement-backed SIP and transaction lookups."""
import calendar
from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import Field
from sqlalchemy import select

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.cash_flow import compute_cash_flow
from app.services.dashboard.holdings import _process_folio_lots
from app.services.dashboard.sip import (compute_active_sips, compute_sips_for_month, sip_streams,
    is_stopped, statement_date, _references, _folio_transactions_by_id)
from app.services.mira.money_text import day
from app.services.mira.registry import skill
from app.services.mira.skills.portfolio import PackIn, examples, figure, pack_scope, packed
from app.services.mira.skills.shared import line, missing_lines
from app.services.mira.templates.sips import TEXTS


class SipsIn(PackIn):
    period: str | None = Field(default=None, pattern=r'^\d{4}-(0[1-9]|1[0-2])$')


def _period(ctx, q):
    year, month = map(int, q.period.split('-')) if q.period else (ctx.today.year, ctx.today.month)
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def _warnings(ctx, scope):
    ends = ctx.db.scalars(select(Folio.last_seen_as_of).where(Folio.household_member_id.in_(scope.member_ids))).all()
    ends = [on for on in ends if on is not None]
    missing = missing_lines(ctx, scope)
    if ends and min(ends) < ctx.today:
        missing += (line(ctx, TEXTS, 'sips.missing', date=day(min(ends), ctx.language, year=True)),)
    return missing


def _owner(ctx, scope, member_id):
    return replace(scope, member_name=ctx.db.get(HouseholdMember, UUID(str(member_id))).name)


def _streams(ctx, scope, q, *, active_only=False):
    folios = ctx.db.scalars(select(Folio).where(Folio.household_member_id.in_(scope.member_ids))).all()
    references = _references(ctx.db, folios)
    by_folio = _folio_transactions_by_id(ctx.db, folios)
    return [(folio, stream, reference) for folio in folios if q.fund is None or folio.scheme_id == q.fund
            for reference in [statement_date(folio, references, ctx.today)]
            for stream in sip_streams(by_folio.get(folio.id, []), reference)
            if not active_only or not is_stopped(stream, _process_folio_lots(by_folio.get(folio.id, []))[0], reference)]


@skill(key='sips.list', pack='sips', version=1, inputs=SipsIn, consent='mira', card='mf-overview-glance',
       examples=examples('my active SIPs', 'Meri chalti SIP'),
       covers='Lists running SIP streams from the dashboard; misses and historical payments are separate skills.')
def active_list(ctx, q):
    scope = pack_scope(ctx, q)
    page = [row for row in compute_active_sips(ctx.db, list(scope.member_ids), today=ctx.today)
            if row.status == 'active' and (q.fund is None or row.scheme_id == str(q.fund))]
    missing = _warnings(ctx, scope)
    if not page:
        return packed(ctx, scope, 'sips.list', missing=missing + (line(ctx, TEXTS, 'sips.list.none', who=scope.member_name),))
    rows = tuple({'name': figure(person, 'name', row.scheme_name, 'text'),
                  'amount': figure(person, 'sip_amount', Decimal(row.sip_amount)),
                  'next': figure(person, 'next_due', row.next_due_date, 'date')} for row in page
                 for person in [_owner(ctx, scope, row.household_member_id)])
    return packed(ctx, scope, 'sips.list',
        (figure(scope, 'sip_count', Decimal(sum(row.series_count for row in page)), 'count'),
         figure(scope, 'sip_monthly', sum((Decimal(row.sip_amount) * row.series_count for row in page), Decimal('0')))),
        rows={'sips': rows}, missing=missing)


@skill(key='sips.missed', pack='sips', version=1, inputs=SipsIn, consent='mira', card='mf-overview-glance',
       examples=examples('my missed SIP payments', 'Meri chhuti SIP kist'),
       covers='Counts due SIP payments absent within a statement-covered month; price changes belong to portfolio.movers.')
def missed(ctx, q):
    scope = pack_scope(ctx, q)
    start, end = _period(ctx, q)
    streams = _streams(ctx, scope, q, active_only=True)
    # Use the detector's own missed count, due dates and statement cutoff.
    missing_payments = [(folio, stream.due(n), stream.amount) for folio, stream, reference in streams
        for n in range(1, stream.missed(reference) + 1) if start <= stream.due(n) <= min(end, ctx.today)]
    warnings = _warnings(ctx, scope)
    if not missing_payments:
        return packed(ctx, scope, 'sips.missed', missing=warnings +
            (line(ctx, TEXTS, 'sips.missed.none', period=q.period or start.isoformat()[:7]),))
    rows = tuple({'date': figure(person, 'payment_date', on, 'date'), 'amount': figure(person, 'sip_amount', amount)}
                 for folio, on, amount in missing_payments for person in [_owner(ctx, scope, folio.household_member_id)])
    return packed(ctx, scope, 'sips.missed', (figure(scope, 'missed_count', Decimal(len(rows)), 'count'),), rows={'payments': rows}, missing=warnings)


@skill(key='sips.history', pack='sips', version=1, inputs=SipsIn, consent='mira', card='mf-overview-glance',
       examples=examples('my SIP payment history', 'Meri SIP ki purani kist'),
       covers='Shows recorded SIP instalments and invested money, excluding reversals via sip_streams; active mandates are sips.list.')
def history(ctx, q):
    scope = pack_scope(ctx, q)
    bounds = _period(ctx, q) if q.period else None
    payments = [(folio, on, amount) for folio, stream, _ in _streams(ctx, scope, q) for on, amount in stream.paid
                if bounds is None or bounds[0] <= on <= bounds[1]]
    if not payments:
        return packed(ctx, scope, 'sips.history', missing=_warnings(ctx, scope))
    rows = tuple({'date': figure(person, 'payment_date', on, 'date'), 'amount': figure(person, 'sip_amount', amount)}
                 for folio, on, amount in payments for person in [_owner(ctx, scope, folio.household_member_id)])
    return packed(ctx, scope, 'sips.history',
        (figure(scope, 'installments', Decimal(len(payments)), 'count'),
         figure(scope, 'sip_invested', sum((amount for _, _, amount in payments), Decimal('0')))),
        rows={'payments': rows}, missing=_warnings(ctx, scope))


@skill(key='sips.find_transaction', pack='sips', version=1, inputs=SipsIn, consent='mira', card='mf-overview-glance',
       examples=examples('matching transactions', 'Milte hue len den'),
       covers='Finds statement transactions by fund, month and exact amount; recurring payment detection is sips.history.')
def find_transaction(ctx, q):
    scope = pack_scope(ctx, q)
    query = select(Transaction, Folio).join(Folio, Folio.id == Transaction.folio_id).where(Folio.household_member_id.in_(scope.member_ids))
    if q.fund:
        query = query.where(Folio.scheme_id == q.fund)
    if q.amount is not None:
        query = query.where(Transaction.amount == q.amount)
    if q.period:
        start, end = _period(ctx, q)
        query = query.where(Transaction.date >= start, Transaction.date <= end)
    page = ctx.db.execute(query.order_by(Transaction.date, Transaction.id)).all()
    if not page:
        return packed(ctx, scope, 'sips.find_transaction', missing=_warnings(ctx, scope) + (line(ctx, TEXTS, 'sips.find_transaction.none'),))
    rows = tuple({'date': figure(person, 'payment_date', txn.date, 'date'),
                  'amount': figure(person, 'transaction_amount', txn.amount),
                  'type': figure(person, 'transaction_type', txn.type.value, 'text')} for txn, folio in page
                 for person in [_owner(ctx, scope, folio.household_member_id)])
    return packed(ctx, scope, 'sips.find_transaction', (figure(scope, 'transaction_count', Decimal(len(rows)), 'count'),),
                  rows={'transactions': rows}, missing=_warnings(ctx, scope))


@skill(key='sips.payouts', pack='sips', version=1, inputs=SipsIn, consent='mira', card='mf-overview-glance',
       examples=examples('my fund payouts', 'Mere fund ka payout'),
       covers='Shows dividend payouts in cash, from recorded cash flows; reinvested dividends are not cash payouts.')
def payouts(ctx, q):
    scope = pack_scope(ctx, q)
    start, end = _period(ctx, q)
    fund = ctx.db.get(Scheme, q.fund) if q.fund else None
    page = [row for row in compute_cash_flow(ctx.db, list(scope.member_ids)) if row.type == TransactionType.DIVIDEND_PAYOUT
            and start <= row.date <= end and (q.fund is None or fund is not None and row.scheme_name == fund.name)]
    if not page:
        return packed(ctx, scope, 'sips.payouts', missing=_warnings(ctx, scope) +
            (line(ctx, TEXTS, 'sips.payouts.none', period=q.period or start.isoformat()[:7]),))
    return packed(ctx, scope, 'sips.payouts',
        (figure(scope, 'payout_total', sum((Decimal(row.amount) for row in page), Decimal('0'))),), missing=_warnings(ctx, scope))
