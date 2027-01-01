"""Visible adults on opposite sides of one fund; no trade or message is made."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import event, select
from sqlalchemy.orm import with_loader_criteria

from app.models.enums import TransactionType as T
from app.models.folio import Folio
from app.models.mira import MiraBriefing, MiraPreference
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.mira.briefing import utc, visible_members
from app.services.mira.money_text import day, rupees
from app.services.mira.schemas import MissingBlock, Next, NextBlock, Row, RowsBlock, SentenceBlock
from app.services.mira.templates import say, sentences
from app.services.tax.rules import NoTaxRule
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_exit_load import exit_load_for
from app.services.tax.whatif_lots import WhatIfInputError
from app.services.tax.whatif_schemas import SellIn, WhatIfRequest


@dataclass(frozen=True)
class Clash:
    seller: str
    buyer: str
    fund: str
    sold_on: date
    bought_on: date
    sold: Decimal
    bought: Decimal
    tax: Decimal | None
    exit_load: Decimal | None
    cost: Decimal | None
    facts: dict
    missing: tuple[str, ...]

    def blocks(self, language, *, turn_id=None, briefing_id=None):
        title = say('clash.title', language, who=self.seller, other=self.buyer)
        rows = [Row(label=self.seller, value=rupees(self.sold), sub=day(self.sold_on, language)),
                Row(label=self.buyer, value=rupees(self.bought), sub=day(self.bought_on, language))]
        result = [SentenceBlock(type='sentence', text=title, plain=title),
            RowsBlock(type='rows', style='opposite', rows=rows, plain=' '.join(f'{r.label} {r.value} {r.sub}' for r in rows))]
        if self.cost is not None:
            text = say('clash.cost', language, cost=rupees(self.cost))
            result.append(SentenceBlock(type='sentence', text=text, plain=text))
        else:
            text = ' '.join(self.missing)
            result.append(MissingBlock(type='missing', title=say('missing.title', language), text=text, plain=text))
        keys = ('clash.draft.title', 'clash.draft.text', 'clash.button.draft', 'clash.button.both_right')
        if all(k in sentences() for k in keys):
            slots = dict(who=self.seller, other=self.buyer, fund=self.fund)
            draft = Next(label=say(keys[2], language, **slots), do=dict(kind='draft',
                title=say(keys[0], language, **slots), text=say(keys[1], language, **slots)))
            items = [draft]
            target_id = briefing_id or turn_id
            if target_id:
                items.append(Next(label=say(keys[3], language),do=dict(kind='react',target='briefing' if briefing_id else 'turn',
                    id=str(target_id),value='both_right')))
            result.append(NextBlock(type='next', style='foot', items=items, plain=' '.join(i.label for i in items)))
        else:
            record_degraded('mira', 'wording_unavailable', 'family_clash', 'Approved family-clash action wording unavailable')
        return tuple(result)


def _pair(facts):
    pair = facts.get('clash', {})
    return tuple(sorted(pair.get('members', []))), pair.get('family_key')


def _silenced(db, user, today):
    return {_pair(row.facts_json) for row in db.scalars(select(MiraBriefing).where(
        MiraBriefing.user_id == user.id))
        if row.facts_json.get('clash') and not row.facts_json.get('undone')
        and (row.reaction == 'both_right' or row.facts_json.get('value') == 'both_right')}


@contextmanager
def _before_sale(db, sale_id):
    """Ask the page's calculator about this sale with its units still held."""
    def exclude_sale(state):
        if state.is_select:
            state.statement = state.statement.options(with_loader_criteria(Transaction, Transaction.id != sale_id, include_aliases=True))
    event.listen(db, 'do_orm_execute', exclude_sale)
    try:
        yield
    finally:
        event.remove(db, 'do_orm_execute', exclude_sale)


def _cost(db, seller_id, folio, sale):
    try:
        rule = exit_load_for(db, folio.scheme_id, sale.date)
        with _before_sale(db, sale.id):
            page = run_whatif(db, WhatIfRequest(member_id=seller_id, sale_date=sale.date,
                sells=[SellIn(scheme_id=folio.scheme_id, folio_id=folio.id, by='units', value=abs(sale.units))]))
        if page.withheld or page.costs is None:
            return None, None
        tax = Decimal(page.costs.tax_total) if page.costs.tax_total is not None else None
        load = Decimal(page.costs.exit_load) if rule is not None and page.costs.exit_load is not None else None
        return tax, load
    except (NoTaxRule, WhatIfInputError):
        return None, None


def find_clashes(db, user, today) -> list[Clash]:
    people = {p.id:p for p in visible_members(db, user)}
    for mid in people:
        require_member(db, user.id, mid)
    if len(people) < 2:
        return []
    pref = db.get(MiraPreference, user.id)
    language = pref.language if pref else 'en'
    rows = db.execute(select(Transaction, Folio, Scheme).join(Folio, Folio.id == Transaction.folio_id)
        .join(Scheme, Scheme.id == Folio.scheme_id).where(Folio.household_member_id.in_(people),
            Transaction.date >= today-timedelta(days=60), Transaction.date <= today,
            Transaction.type.in_((T.PURCHASE, T.PURCHASE_SIP, T.SWITCH_IN, T.REDEMPTION, T.SWITCH_OUT, T.REVERSAL)))
        .order_by(Transaction.date, Transaction.id)).all()
    cancelled = set()
    for reversal, folio, _ in rows:
        if reversal.type != T.REVERSAL:
            continue
        candidates = [t for t, f, _ in rows if f.id == folio.id and t.type != T.REVERSAL
            and t.id not in cancelled and 0 <= (reversal.date-t.date).days <= 30
            and abs(t.units) == abs(reversal.units) and abs(t.amount) == abs(reversal.amount)]
        if candidates:
            cancelled.add(max(candidates, key=lambda t: (t.date, str(t.id))).id)
    rows = [row for row in rows if row[0].id not in cancelled]
    sales = [row for row in rows if row[0].type in {T.REDEMPTION,T.SWITCH_OUT}]
    buys = [row for row in rows if row[0].type in {T.PURCHASE,T.PURCHASE_SIP,T.SWITCH_IN}]
    silenced = _silenced(db, user, today)
    result, seen = [], set()
    with db.no_autoflush:
        for sale, folio, scheme in sales:
            ordered = sorted(buys, key=lambda row: (row[0].date < sale.date,
                (row[0].date-sale.date).days if row[0].date >= sale.date else (sale.date-row[0].date).days,
                str(row[0].id)))
            for buy, other_folio, other_scheme in ordered:
                seller, buyer = folio.household_member_id, other_folio.household_member_id
                if seller == buyer:
                    continue
                if not scheme.family_key or not other_scheme.family_key:
                    record_degraded('mira', 'family_key_unavailable', 'family_clash', 'Stored fund family key unavailable')
                    continue
                if scheme.family_key != other_scheme.family_key:
                    continue
                pair = (tuple(sorted((str(seller), str(buyer)))), scheme.family_key)
                if pair in silenced or (sale.id, pair) in seen:
                    continue
                seen.add((sale.id, pair))
                tax, load = _cost(db, seller, folio, sale)
                fraction = min(abs(buy.amount), abs(sale.amount)) / abs(sale.amount) if sale.amount else Decimal('0')
                tax = tax * fraction if tax is not None else None
                load = load * fraction if load is not None else None
                cost = tax + load if tax is not None and load is not None else None
                missing = ()
                if cost is None:
                    record_degraded('mira', 'clash_cost_unavailable', 'family_clash', 'Stored sale cost unavailable')
                    missing = (say('error.figure_check', language),)
                facts = dict(clash=dict(members=list(pair[0]), family_key=scheme.family_key),
                    sale_id=str(sale.id), buy_id=str(buy.id), scheme_id=str(scheme.id),
                    figures=dict(sold=str(sale.amount), bought=str(buy.amount), tax=str(tax) if tax is not None else None,
                        exit_load=str(load) if load is not None else None, cost=str(cost) if cost is not None else None))
                result.append(Clash(people[seller].name, people[buyer].name, scheme.name, sale.date, buy.date,
                    sale.amount, buy.amount, tax, load, cost, facts, missing))
    return result
