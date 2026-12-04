"""Pure FIFO replay. Rule and historical NAV readers are supplied by the caller."""
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

from dateutil.relativedelta import relativedelta

from app.models.enums import TransactionType
from app.services.lot_rules import (
    LOT_ADDING_TYPES, LOT_CONSUMING_TYPES, LOT_SELLING_TYPES, apply_lot_rules, cost_per_unit,
    is_conversion_description,
    split_segregated_lots,
)
from app.services.tax.classes import TaxClass, lot_tax_class
from app.services.tax.rules import NoTaxRule, TaxRule
from app.services.segregation import SegregationEvent, split_cost

ZERO = Decimal('0')
Term = Literal['short', 'long', 'unknown']
RuleLookup = Callable[[TaxClass, date, date | None], TaxRule]
ClassLookup = TaxClass | Callable[[UUID, date], TaxClass]
NavLookup = Mapping[UUID, Decimal | None] | Callable[[UUID, TaxRule], Decimal | None]


@dataclass(frozen=True)
class LotRow:
    txn_id: UUID
    folio_id: UUID
    scheme_id: UUID
    date: date
    type: TransactionType
    units: Decimal
    amount: Decimal
    nav: Decimal
    stamp_duty: Decimal | None
    description: str | None
    import_ids: tuple[UUID, ...]


@dataclass(frozen=True)
class ReplayLot:
    folio_id: UUID
    scheme_id: UUID
    purchase_date: date | None
    units: Decimal
    cost: Decimal
    cost_known: bool
    origin: str
    import_ids: tuple[UUID, ...]
    unit_history: tuple[tuple[date, UUID, Decimal], ...] = ()


@dataclass(frozen=True)
class RealisedPart:
    purchase_date: date | None
    units: Decimal
    cost: Decimal
    cost_known: bool
    sale_value: Decimal
    grandfathered_value: Decimal | None
    cost_for_tax: Decimal | None
    gain: Decimal | None
    term: Term
    slab_based: bool
    rule_version: str
    tax_class: TaxClass | None = None
    rule_available: bool = True


@dataclass(frozen=True)
class ReplaySale:
    txn_id: UUID
    folio_id: UUID
    scheme_id: UUID
    sale_date: date
    type: TransactionType
    units: Decimal
    sale_value: Decimal
    parts: list[RealisedPart]


def long_term_on(purchase_date: date | None, rule: TaxRule) -> date | None:
    if purchase_date is None or rule.long_term_months is None:
        return None
    return purchase_date + relativedelta(months=rule.long_term_months) + timedelta(days=1)


def term_on(purchase_date: date | None, on: date, rule: TaxRule) -> Term:
    if purchase_date is None:
        return 'unknown'
    first_long = long_term_on(purchase_date, rule)
    return 'long' if first_long is not None and on >= first_long else 'short'


def _grandfather_applies(purchase_date: date | None, rule: TaxRule) -> bool:
    return (rule.tax_class == TaxClass.EQUITY_ORIENTED and purchase_date is not None
            and rule.grandfather_date is not None and purchase_date <= rule.grandfather_date)


def grandfathered_value(units: Decimal, purchase_date: date | None,
                        gf_nav: Decimal | None, rule: TaxRule) -> Decimal | None:
    if not _grandfather_applies(purchase_date, rule) or gf_nav is None:
        return None
    return units * gf_nav


def cost_for_tax(cost: Decimal, gf_value: Decimal | None, sale_value: Decimal) -> Decimal:
    return cost if gf_value is None else max(cost, min(gf_value, sale_value))


def grandfather_for_lot(lot: ReplayLot, units: Decimal, navs: NavLookup, rule: TaxRule) -> Decimal | None:
    if not _grandfather_applies(lot.purchase_date, rule):
        return None
    basis = [(sid, ratio) for on, sid, ratio in lot.unit_history if on <= rule.grandfather_date]
    scheme_id, ratio = basis[-1] if basis else (lot.scheme_id, Decimal(1))
    nav = navs(scheme_id, rule) if callable(navs) else navs.get(scheme_id)
    return grandfathered_value(units * ratio, lot.purchase_date, nav, rule)


def _imports(*groups: tuple[UUID, ...]) -> tuple[UUID, ...]:
    return tuple(dict.fromkeys(item for group in groups for item in group))


def replay(rows: Sequence[LotRow], *, tax_class: ClassLookup, rules: RuleLookup,
           gf_nav: NavLookup, realised_from: date | None = None,
           include_sales: bool = True, allow_missing_rules: bool = False,
           segregations: Mapping[UUID, SegregationEvent] | None = None) -> tuple[list[ReplayLot], list[ReplaySale], list[str]]:
    # lot_rules owns units; the fourth slot carries the exact remaining cost.
    books: dict[tuple[UUID, UUID], list[list]] = defaultdict(list)
    sales: list[ReplaySale] = []
    warnings: list[str] = []
    dates: dict[date, list[LotRow]] = defaultdict(list)
    for row in rows:
        dates[row.date].append(row)

    def add(row: LotRow, *, unknown: bool = False) -> None:
        if row.type == TransactionType.SEGREGATION:
            event = segregations.get(row.txn_id) if segregations else None
            parent = books[event.parent_folio_id, event.parent_scheme_id] if event else []
            split = split_cost(sum((slot[3] for slot in parent), ZERO), event.main_nav, event.pocket_nav) if event else None
            parts = split_segregated_lots(parent, abs(row.units), split)
            if parts is not None:
                for slot, units, cost in parts:
                    original = slot[2]
                    lot = replace(original, folio_id=row.folio_id, scheme_id=row.scheme_id,
                        units=units, cost=cost, import_ids=_imports(original.import_ids, row.import_ids),
                        cost_known=original.cost_known and split is not None,
                        origin=original.origin if split is not None else 'segregation_approximate',
                        unit_history=tuple((day, sid, ratio * slot[0] / units)
                            for day, sid, ratio in original.unit_history) +
                            ((row.date, row.scheme_id, Decimal(1)),))
                    books[row.folio_id, row.scheme_id].append([units, cost / units, lot, cost])
                return
            # Without the matching parent or both event-date NAVs, retain the
            # old zero-cost fallback but never claim a known acquisition date.
            lot = ReplayLot(row.folio_id, row.scheme_id, None, abs(row.units), ZERO,
                            False, 'segregation_approximate', row.import_ids)
            books[row.folio_id, row.scheme_id].append([abs(row.units), ZERO, lot, ZERO])
            return
        opening = unknown or row.type in (TransactionType.OPENING_BALANCE, TransactionType.GIFT_IN)
        cpu = cost_per_unit(abs(row.units), row.nav, row.amount, row.stamp_duty)
        if row.type == TransactionType.BONUS:
            cpu = ZERO
        cost = abs(row.units) * cpu
        if row.stamp_duty and row.units and row.type not in (TransactionType.BONUS, TransactionType.SEGREGATION):
            cost = row.amount + row.stamp_duty
        lot = ReplayLot(row.folio_id, row.scheme_id, None if opening else row.date,
                        abs(row.units), cost, not opening,
                        'cas_opening' if opening else 'cas_row', _imports(row.import_ids),
                        ((row.date, row.scheme_id, Decimal(1)),))
        apply_lot_rules(books[row.folio_id, row.scheme_id], row.type, abs(row.units), cpu,
                        lambda units, nav: [units, nav, lot, cost])

    def consume(row: LotRow) -> list[tuple[list, Decimal, Decimal]]:
        book = books[row.folio_id, row.scheme_id]
        before = [(slot, slot[0], slot[3]) for slot in book]
        previous = {id(slot): (units, cost) for slot, units, cost in before}
        pieces = apply_lot_rules(book, row.type, abs(row.units), row.nav,
                                 lambda u, nav: [u, nav, None, ZERO])
        priced = []
        for slot, taken in pieces:
            units, cost = previous[id(slot)]
            priced.append((slot, taken, cost if taken == units else cost * taken / units))
        for slot, units, cost in before:
            if slot[0] < units:
                used = cost if not slot[0] else cost * (units - slot[0]) / units
                slot[3] = cost - used
        return priced

    for on, day_rows in sorted(dates.items()):
        ordered = sorted(day_rows, key=lambda r: (2 if r.type in LOT_CONSUMING_TYPES
                         else 1 if r.type == TransactionType.SEGREGATION else 0, r.txn_id))
        conversions = [r for r in ordered if r.type in (TransactionType.SWITCH_IN, TransactionType.SWITCH_OUT)
                       and is_conversion_description(r.description)]
        outs = [r for r in conversions if r.type == TransactionType.SWITCH_OUT]
        ins = [r for r in conversions if r.type == TransactionType.SWITCH_IN]
        pair = (outs[0], ins[0]) if len(outs) == len(ins) == 1 and outs[0].units and ins[0].units else None
        # Do not turn an incomplete-history transfer into invented known-cost units.
        if pair:
            out, incoming = pair
            available = sum((slot[0] for slot in books[out.folio_id, out.scheme_id]), ZERO)
            available += sum((abs(r.units) for r in ordered if r.type in LOT_ADDING_TYPES
                              and r.type != TransactionType.SWITCH_IN
                              and (r.folio_id, r.scheme_id) == (out.folio_id, out.scheme_id)), ZERO)
            if available < abs(out.units):
                pair = None
        if conversions and pair is None:
            warnings.append(f'merger not paired: {on}')
        if pair:
            # A destination sale on the merger date must see the carried lots.
            ordered.sort(key=lambda r: (0 if r.type not in LOT_CONSUMING_TYPES
                                       else 1 if r.txn_id == pair[0].txn_id else 2))

        for row in ordered:
            if pair and row.txn_id == pair[1].txn_id:
                continue
            if row.type not in LOT_CONSUMING_TYPES:
                add(row, unknown=pair is None and row in conversions)
                continue
            units = abs(row.units)
            pieces = consume(row)
            if pair is None and row in conversions:
                continue
            if pair and row.txn_id == pair[0].txn_id:
                incoming = pair[1]
                moved = ZERO
                for i, (slot, taken, cost) in enumerate(pieces):
                    converted = abs(incoming.units) - moved if i == len(pieces) - 1 else taken * abs(incoming.units) / units
                    moved += converted
                    original = slot[2]
                    lot = replace(original, folio_id=incoming.folio_id, scheme_id=incoming.scheme_id,
                                  units=converted, cost=cost,
                                  unit_history=tuple((day, sid, ratio * taken / converted)
                                      for day, sid, ratio in original.unit_history) +
                                      ((on, incoming.scheme_id, Decimal(1)),),
                                  import_ids=_imports(original.import_ids, row.import_ids, incoming.import_ids))
                    books[incoming.folio_id, incoming.scheme_id].append([converted, cost / converted, lot, cost])
                books[incoming.folio_id, incoming.scheme_id].sort(key=lambda s: (s[2].purchase_date or date.min))
                continue
            if (row.type not in LOT_SELLING_TYPES or not units or not include_sales
                    or realised_from is not None and on < realised_from):
                continue
            missing = units - sum((taken for _, taken, _ in pieces), ZERO)
            if missing:
                warnings.append(f'history incomplete: {row.txn_id}')
                unknown = ReplayLot(row.folio_id, row.scheme_id, None, missing, ZERO, False,
                                    'history_incomplete', ())
                pieces.append(([ZERO, ZERO, unknown, ZERO], missing, ZERO))
            parts: list[RealisedPart] = []
            allocated = ZERO
            cls = tax_class(row.scheme_id, on) if callable(tax_class) else tax_class
            for i, (slot, taken, cost) in enumerate(pieces):
                original = slot[2]
                part_class = lot_tax_class(cls, original.purchase_date)
                value = row.amount - allocated if i == len(pieces) - 1 else row.amount * taken / units
                allocated += value
                try:
                    rule = rules(cls, on, original.purchase_date)
                except NoTaxRule:
                    if not allow_missing_rules:
                        raise
                    parts.append(RealisedPart(original.purchase_date, taken, cost, original.cost_known,
                        value, None, None, None, 'unknown', False, '', part_class, False))
                    continue
                gf = grandfather_for_lot(original, taken, gf_nav, rule)
                eligible = _grandfather_applies(original.purchase_date, rule)
                if eligible and gf is None:
                    warning = f'grandfather NAV missing: {row.scheme_id}'
                    if warning not in warnings:
                        warnings.append(warning)
                taxable_cost = (cost_for_tax(cost, gf, value) if original.cost_known
                                and not (eligible and gf is None) else None)
                term = term_on(original.purchase_date, on, rule)
                slab = (rule.ltcg_rate if term == 'long' else rule.stcg_rate) is None
                parts.append(RealisedPart(original.purchase_date, taken, cost, original.cost_known,
                                          value, gf, taxable_cost,
                                          value - taxable_cost if taxable_cost is not None else None,
                                          term, slab, rule.version, part_class))
            sales.append(ReplaySale(row.txn_id, row.folio_id, row.scheme_id, on, row.type,
                                    units, row.amount, parts))
    lots = [replace(slot[2], units=slot[0], cost=slot[3])
            for book in books.values() for slot in book]
    return lots, sales, warnings
