"""Database adapters for the pure tax replay. Never caches lots."""
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from functools import lru_cache
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import and_, case, select
from sqlalchemy.orm import Session

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.lot_rules import LOT_CONSUMING_TYPES
from app.services.segregation import segregation_events
from app.services.tax.classes import TaxClass, lot_tax_class, tax_class_for
from app.services.tax.grandfather import grandfather_nav
from app.services.tax.replay import (LotRow, RealisedPart, Term, grandfather_for_lot,
                                     long_term_on, replay, term_on)
from app.services.tax.rules import NoTaxRule, rule_for
from app.services.tax.whatif_copy import BLOCKED_TEXT
from app.services.tax.whatif_math import long_term_buckets_after_set_off

ZERO = Decimal('0')


@dataclass(frozen=True)
class TaxLot:
    folio_id: UUID
    scheme_id: UUID
    purchase_date: date | None
    units: Decimal
    cost: Decimal
    term: Term
    grandfathered_cost: Decimal | None
    source_import_ids: tuple[UUID, ...]
    member_id: UUID
    tax_class: TaxClass
    cost_known: bool
    origin: str
    long_term_on: date | None
    slab_based: bool
    rule_version: str
    rule_available: bool = True
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RealisedSale:
    member_id: UUID
    folio_id: UUID
    scheme_id: UUID
    tax_class: TaxClass
    sale_txn_id: UUID
    sale_date: date
    type: TransactionType
    units: Decimal
    sale_value: Decimal
    stt: Decimal | None
    parts: list[RealisedPart]


@dataclass(frozen=True)
class IncomeLine:
    member_id: UUID
    folio_id: UUID
    scheme_id: UUID
    date: date
    kind: Literal['idcw_payout', 'tds']
    amount: Decimal


def _load(db: Session, member_ids: Sequence[UUID], on: date):
    # The holdings ordering, with provenance in the same batched transaction query.
    records = db.execute(select(Transaction, Folio, Scheme, TransactionImport.import_id)
        .join(Folio, Transaction.folio_id == Folio.id).join(Scheme, Folio.scheme_id == Scheme.id)
        .outerjoin(TransactionImport, and_(TransactionImport.transaction_id == Transaction.id,
                                         TransactionImport.transaction_date == Transaction.date))
        .where(Folio.household_member_id.in_(member_ids), Transaction.date <= on)
        .order_by(Transaction.date, case((Transaction.type.in_(LOT_CONSUMING_TYPES), 1), else_=0),
                  Transaction.id, TransactionImport.import_id)).all() if member_ids else []
    grouped = {}
    schemes = {}
    for txn, folio, scheme, import_id in records:
        schemes[scheme.id] = scheme
        key = (txn.id, txn.date)
        if key not in grouped:
            grouped[key] = (txn, folio, [])
        ids = grouped[key][2]
        for source in (txn.import_id, import_id):
            if source is not None and source not in ids:
                ids.append(source)
    rows = defaultdict(list)
    for txn, folio, ids in grouped.values():
        rows[folio.household_member_id].append(LotRow(txn.id, folio.id, folio.scheme_id, txn.date,
            txn.type, txn.units, txn.amount, txn.nav, txn.stamp_duty, txn.raw_description, tuple(ids)))
    return rows, schemes


def _readers(db, schemes):
    @lru_cache(maxsize=None)
    def classes(scheme_id, on):
        return tax_class_for(schemes[scheme_id], on)

    @lru_cache(maxsize=None)
    def rules(cls, on, bought_on=None):
        return rule_for(db, cls, on, bought_on=bought_on)

    @lru_cache(maxsize=None)
    def navs(scheme_id, rule):
        return grandfather_nav(db, scheme_id, rule)
    return classes, rules, navs


def build_lots(db: Session, *, member_id: UUID, scheme_id: UUID | None = None,
               as_of: date | None = None) -> list[TaxLot]:
    on = as_of if as_of is not None else datetime.now(ZoneInfo('Asia/Kolkata')).date()
    rows, schemes = _load(db, [member_id], on)
    classes, rules, navs = _readers(db, schemes)
    lots, _, warnings = replay(rows[member_id], tax_class=classes, rules=rules, gf_nav=navs, include_sales=False,
                              segregations=segregation_events(db, rows[member_id]))
    result = []
    for lot in lots:
        lot_warnings = warnings + (['segregation_approximate'] if lot.origin == 'segregation_approximate' else [])
        # Filter after replay so transfers from another scheme retain their history.
        if scheme_id is not None and lot.scheme_id != scheme_id:
            continue
        base = classes(lot.scheme_id, on)
        cls = lot_tax_class(base, lot.purchase_date)
        try:
            # Released rules keep both purchase windows under the scheme class.
            rule = rules(base, on, lot.purchase_date)
        except NoTaxRule:
            result.append(TaxLot(lot.folio_id, lot.scheme_id, lot.purchase_date, lot.units, lot.cost,
                'unknown', None, lot.import_ids, member_id, cls, lot.cost_known, lot.origin,
                None, False, '', False, tuple(lot_warnings)))
            continue
        term = term_on(lot.purchase_date, on, rule)
        result.append(TaxLot(lot.folio_id, lot.scheme_id, lot.purchase_date, lot.units, lot.cost, term,
            grandfather_for_lot(lot, lot.units, navs, rule),
            lot.import_ids, member_id, cls, lot.cost_known, lot.origin,
            long_term_on(lot.purchase_date, rule),
            (rule.ltcg_rate if term == 'long' else rule.stcg_rate) is None, rule.version, True, tuple(lot_warnings)))
    return result


def realised_sales(db: Session, *, member_ids: Sequence[UUID], from_date: date,
                   to_date: date) -> list[RealisedSale]:
    rows, schemes = _load(db, member_ids, to_date)
    classes, rules, navs = _readers(db, schemes)
    result = []
    for member_id, member_rows in rows.items():
        _, sales, _ = replay(member_rows, tax_class=classes, rules=rules, gf_nav=navs,
                             realised_from=from_date, allow_missing_rules=True,
                             segregations=segregation_events(db, member_rows))
        for sale in sales:
            if sale.sale_date < from_date:
                continue
            cls = classes(sale.scheme_id, sale.sale_date)
            try:
                rule = rules(cls, sale.sale_date, sale.parts[0].purchase_date)
            except NoTaxRule:
                rule = None
            result.append(RealisedSale(member_id, sale.folio_id, sale.scheme_id, cls, sale.txn_id,
                sale.sale_date, sale.type, sale.units, sale.sale_value,
                sale.sale_value * rule.stt_rate if rule is not None and rule.stt_rate is not None else None, sale.parts))
    return sorted(result, key=lambda sale: (sale.sale_date, sale.sale_txn_id))


def income_lines(db: Session, *, member_ids: Sequence[UUID], from_date: date,
                 to_date: date) -> list[IncomeLine]:
    if not member_ids:
        return []
    rows = db.execute(select(Transaction, Folio).join(Folio, Transaction.folio_id == Folio.id)
        .where(Folio.household_member_id.in_(member_ids), Transaction.date >= from_date,
               Transaction.date <= to_date,
               Transaction.type.in_((TransactionType.DIVIDEND_PAYOUT, TransactionType.TDS)))
        .order_by(Transaction.date, Transaction.type, Transaction.id)).all()
    return [IncomeLine(f.household_member_id, f.id, f.scheme_id, t.date,
        'tds' if t.type == TransactionType.TDS else 'idcw_payout', t.amount) for t, f in rows]


def exemption_used_this_year(db: Session, member_id: UUID, on: date) -> Decimal | None:
    start = date(on.year if on.month >= 4 else on.year - 1, 4, 1)
    sales = realised_sales(db, member_ids=[member_id], from_date=start, to_date=on)
    if any(part.gain is None and (sale.tax_class == TaxClass.EQUITY_ORIENTED or part.term == 'long' or not part.rule_available)
           for sale in sales for part in sale.parts):
        return None
    equity = [part for sale in sales if sale.tax_class == TaxClass.EQUITY_ORIENTED
              for part in sale.parts if part.gain is not None and not part.slab_based]
    other_long = sum((part.gain for sale in sales if sale.tax_class != TaxClass.EQUITY_ORIENTED
                      for part in sale.parts if part.gain is not None and part.term == 'long' and not part.slab_based), ZERO)
    gains, _ = long_term_buckets_after_set_off(
        sum((part.gain for part in equity if part.term == 'short'), ZERO),
        sum((part.gain for part in equity if part.term == 'long'), ZERO), other_long)
    exemption = rule_for(db, TaxClass.EQUITY_ORIENTED, on).ltcg_exemption
    return min(max(gains, ZERO), exemption or ZERO)


def replay_warnings(db: Session, member_id: UUID, on: date, *, realised_from: date | None = None) -> list[str]:
    rows, schemes = _load(db, [member_id], on)
    classes, rules, navs = _readers(db, schemes)
    member_rows = rows[member_id]
    start = realised_from if realised_from is not None else date(on.year if on.month >= 4 else on.year - 1, 4, 1)
    diagnostics = replay(member_rows, tax_class=classes, rules=rules, gf_nav=navs,
                         realised_from=start, allow_missing_rules=True,
                         segregations=segregation_events(db, member_rows))[2]
    by_txn = {str(row.txn_id): row for row in member_rows}
    by_scheme = {str(key): scheme for key, scheme in schemes.items()}
    messages = []
    for diagnostic in diagnostics:
        kind, value = diagnostic.split(': ', 1)
        if kind == 'merger not paired':
            day = date.fromisoformat(value).strftime('%d %b %Y')
            text = (f'A fund merger on {day} could not be matched, so the tax that depends on it is not worked out.')
        elif kind == 'history incomplete':
            fund = schemes[by_txn[value].scheme_id].name
            text = (f'Some purchase history for {fund} is missing, so the gain on those units is not included. '
                    'Upload a full-history statement.')
        elif kind == 'grandfather NAV missing':
            text = by_scheme[value].name + ': ' + BLOCKED_TEXT['nav_2018_missing']
        else:
            raise ValueError(f'No approved tax warning wording for {kind}')
        if text not in messages:
            messages.append(text)
    return messages


def lots_turning_long_term(lots: Sequence[TaxLot], today: date, days: int) -> list[TaxLot]:
    return [lot for lot in lots if lot.rule_available and lot.cost_known and not lot.slab_based
            and lot.purchase_date is not None and lot.long_term_on is not None
            and 0 < (lot.long_term_on - today).days <= days]
