"""FIFO holdings engine — the core of the Main Dashboard backend. First lot
purchased is the first lot considered redeemed, matching Indian
capital-gains convention and how CAMS/KFintech CAS statements themselves
report gains.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_FLOOR
from typing import TypedDict

from sqlalchemy import String, case, cast, func
from sqlalchemy.orm import Session

from app.models.enums import CostSource, PlanType, SchemeSource, TransactionType
from app.services.lot_rules import LOT_ADDING_TYPES, LOT_CONSUMING_TYPES, LOT_SELLING_TYPES, apply_lot_rules, cost_per_unit, is_opening_lot
from app.core.decimal_utils import quantize_amount
from app.models.folio import Folio
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.nav import get_nav_on_or_before, get_navs_on_or_before, get_previous_nav_from_cache
from app.services.dashboard.schemas import HoldingRow, OpeningLotInfo, RealizedFund, RealizedSummary, FolioSlice, ConsolidatedHolding, ConsolidatedHoldingChild, SegregationBlock, XirrBasis, XirrCaution
from app.services.dashboard.allocation_labels import asset_class_bucket
from app.services.dashboard.held_nav_refresh import today_ist
from app.services.fund_status import fund_status, parse_fmp_maturity, stale_nav_days
from app.services.segregation import segregation_info


def _scheme_maturities(
    db: Session, schemes: dict[uuid.UUID, Scheme], today: date,
) -> dict[uuid.UUID, tuple[date | None, bool]]:
    first_dates = dict(db.query(NavHistory.scheme_id, func.min(NavHistory.date)).filter(
        NavHistory.scheme_id.in_(schemes), NavHistory.date <= today,
    ).group_by(NavHistory.scheme_id).all()) if schemes else {}
    return {sid: parse_fmp_maturity(scheme.name, first_dates.get(sid)) for sid, scheme in schemes.items()}

from app.services.fund_classification import _legacy_heading_fallback, classify_fund, legacy_bucket, look_through_mixes

# Single source of the lot rules (Phase 3 review): see app/services/lot_rules.py.
_LOT_ADDING_TYPES = LOT_ADDING_TYPES
_LOT_CONSUMING_TYPES = LOT_CONSUMING_TYPES

# Deliberately process-local: this avoids duplicate dashboard computations in
# the MVP and is not intended to coordinate cache state across app instances.
# The bounded TTL self-heals stale NAV snapshots while Fix C's recurring refresh
# job is absent; it is not a substitute for that deployment-phase job.
#
# Known, accepted limitation (2026-08-13 adversarial review, round 4): there is
# no per-key single-flight coordination. If two requests race on a cold or
# just-expired entry for the same key (e.g. the dashboard's /holdings and
# /allocation calls firing together on first load), both can miss and run a
# full independent computation; the lock only guarantees the later publish
# can't install a stale result, not that only one computation happens. This is
# a bounded, occasional perf cost (at most once per TTL window), not a
# correctness issue, and is accepted rather than fixed with a single-flight
# primitive — that complexity is judged not worth it for an MVP whose real fix
# is Fix C's recurring job, not a more elaborate process-local cache.
_HOLDINGS_CACHE_TTL_SECONDS = 15 * 60
_holdings_cache_clock = time.monotonic


@dataclass(frozen=True)
class _HoldingsCacheEntry:
    rows: list[HoldingRow]
    cached_at: float
    # What the members' transactions looked like when the rows were computed. Another worker's import changes
    # this, so this worker stops serving its own old rows at once instead of after the 15-minute TTL (21 Dec QA:
    # a worker kept pre-import holdings while the return calculation read the new transactions: -17.9%).
    data_version: tuple = ()


def _holdings_data_version(db: Session, member_ids) -> tuple:
    """A cheap fingerprint of the members' transactions; it changes when any worker imports or edits data."""
    row = db.query(
        func.count(Transaction.id), func.coalesce(func.sum(Transaction.amount), 0),
        func.coalesce(func.sum(Transaction.units), 0), func.max(cast(Transaction.import_id, String)),
    ).join(Folio, Folio.id == Transaction.folio_id).filter(Folio.household_member_id.in_(list(member_ids))).one()
    return tuple(str(value) for value in row)


# Key: (members, day, scheme_ids, allow_stale_today), plus a trailing True only for a stored-only read, so the
# default path's key shape is unchanged and a stored-only read never shares an entry with a live one.
_HoldingsCacheKey = (
    tuple[tuple[uuid.UUID, ...], date, frozenset[uuid.UUID] | None, bool]
    | tuple[tuple[uuid.UUID, ...], date, frozenset[uuid.UUID] | None, bool, bool]
)
_holdings_cache: dict[_HoldingsCacheKey, _HoldingsCacheEntry] = {}
_holdings_cache_generation: dict[uuid.UUID, int] = defaultdict(int)
_holdings_cache_lock = threading.Lock()
_default_single_nav_lookup = get_nav_on_or_before


def invalidate_holdings_cache(household_member_id: uuid.UUID) -> None:
    # Advance even when no entry exists: an in-flight computation may have
    # captured the previous generation and must not publish after this point.
    with _holdings_cache_lock:
        _holdings_cache_generation[household_member_id] += 1
        for key in [key for key in _holdings_cache if household_member_id in key[0]]:
            del _holdings_cache[key]


def peek_cached_holdings(household_member_ids: list[uuid.UUID], db: Session | None = None) -> list[HoldingRow] | None:
    """Read today's cache without computing, evicting or extending it.

    Pass `db` to also reject an entry computed before another worker changed the transactions."""
    cache_key = (tuple(sorted(household_member_ids)), today_ist(), None, False)
    with _holdings_cache_lock:
        entry = _holdings_cache.get(cache_key)
        if entry is None or _holdings_cache_clock() - entry.cached_at > _HOLDINGS_CACHE_TTL_SECONDS:
            return None
    if db is not None and entry.data_version != _holdings_data_version(db, cache_key[0]):
        return None
    return entry.rows


class FifoState:
    """Incremental FIFO state for one folio, using the shared lot rules."""

    def __init__(self) -> None:
        self.lots: list[list] = []
        self.realized_gain = Decimal("0")
        self.approximate = False
        self.segregations = {}

    @staticmethod
    def _new_lot(units: Decimal, nav: Decimal, bought: date | None, cost: Decimal) -> list:
        from decimal import localcontext

        # Preserve exact cost while keeping its scale at least as fine as
        # units: 5000.000 / 100.000 is 50, whereas 5000.00 gives 5E+1.
        exponent = min(cost.as_tuple().exponent, units.as_tuple().exponent, 0)
        with localcontext() as context:
            context.prec = max(context.prec, len(cost.as_tuple().digits) + cost.as_tuple().exponent - exponent)
            cost = cost.quantize(Decimal((0, (1,), exponent)))
        return [units, nav, bought, cost]

    def apply(self, txn: Transaction) -> None:
        for slot in self.lots:
            if len(slot) == 2:
                slot.extend([None, slot[0] * slot[1]])
        cpu = cost_per_unit(txn.units, txn.nav, txn.amount, txn.stamp_duty)
        bought = None if txn.type in (TransactionType.OPENING_BALANCE, TransactionType.GIFT_IN) else txn.date
        if txn.type == TransactionType.SEGREGATION:
            cpu = Decimal('0')
            bought = None
            self.approximate = True
        before = [(slot, slot[0], slot[3]) for slot in self.lots]
        pieces = apply_lot_rules(self.lots, txn.type, txn.units, cpu,
            lambda u, n: self._new_lot(u, n, bought, txn.amount + txn.stamp_duty if txn.stamp_duty else u * n))
        costs = {id(slot): (units, cost) for slot, units, cost in before}
        if txn.type in LOT_SELLING_TYPES:
            self.realized_gain += sum((take * txn.nav - costs[id(lot)][1] * take / costs[id(lot)][0]
                                       for lot, take in pieces), Decimal("0"))
        for slot, units, cost in before:
            if slot[0] != units:
                slot[3] = cost * slot[0] / units

    @classmethod
    def replay(cls, db: Session, folios: list[Folio], by_folio: dict[uuid.UUID, list[Transaction]],
               *, as_of: date | None = None) -> dict[uuid.UUID, FifoState]:
        from app.services.lot_rules import split_segregated_lots
        from app.services.segregation import SegregationInfo, segregation_events, split_cost

        # Include sibling schemes even for a scheme-filtered dashboard request.
        keys = {(f.household_member_id, f.folio_key) for f in folios}
        all_folios = db.query(Folio).filter(Folio.household_member_id.in_(
            {f.household_member_id for f in folios})).all() if folios else []
        related = [f for f in all_folios if (f.household_member_id, f.folio_key) in keys]
        all_rows = dict(by_folio)
        missing = {f.id for f in related} - {f.id for f in folios}
        if missing:
            for row in db.query(Transaction).filter(Transaction.folio_id.in_(missing)).all():
                all_rows.setdefault(row.folio_id, []).append(row)
        states = {f.id: cls() for f in related}
        rows = [row for f in related for row in all_rows.get(f.id, [])
                if as_of is None or row.date <= as_of]
        events = segregation_events(db, rows)
        rows.sort(key=lambda row: (row.date, 2 if row.type in LOT_CONSUMING_TYPES
                                  else 1 if row.type == TransactionType.SEGREGATION else 0, row.id))
        for row in rows:
            state = states[row.folio_id]
            event = events.get(row.id)
            if row.type != TransactionType.SEGREGATION:
                state.apply(row)
                continue
            parent = states[event.parent_folio_id] if event else None
            original = parent.cost if parent else Decimal('0')
            split = split_cost(original, event.main_nav, event.pocket_nav) if event else None
            parts = split_segregated_lots(parent.lots, row.units, split) if event else None
            approximate = split is None or parts is None
            if parts is None:
                state.apply(row)
                if parent:
                    parent.approximate = True
            else:
                for source, units, cost in parts:
                    state.lots.append(cls._new_lot(units, cost / units, source[2], cost))
                state.approximate |= parent.approximate or approximate
                parent.approximate |= approximate
            state.segregations[row.id] = SegregationInfo(row.date, original,
                event.main_nav if event else None, event.pocket_nav if event else None,
                split.main_cost if not approximate else original,
                split.pocket_cost if not approximate else Decimal('0'),
                split.main_share * 100 if not approximate else None,
                event.parent_scheme_id if event else None, approximate or state.approximate)
        return states

    @property
    def units(self) -> Decimal:
        return sum((lot[0] for lot in self.lots), Decimal("0"))

    @property
    def cost(self) -> Decimal:
        return sum((lot[3] if len(lot) > 3 else lot[0] * lot[1] for lot in self.lots), Decimal("0"))


def _process_folio_lots(transactions: list[Transaction], *, state: FifoState | None = None) -> tuple[Decimal, Decimal, Decimal]:
    if state is None:
        state = FifoState()
        for txn in transactions:
            state.apply(txn)
    return state.units, state.cost, state.realized_gain


def _load_folio_transactions(
    db: Session, household_member_ids: list[uuid.UUID], *, scheme_ids: frozenset[uuid.UUID] | None = None
):
    folio_query = db.query(Folio).filter(Folio.household_member_id.in_(household_member_ids))
    if scheme_ids is not None:
        folio_query = folio_query.filter(Folio.scheme_id.in_(scheme_ids))
    folios = folio_query.all() if household_member_ids else []
    # Batched across all folios in one query instead of one query per folio —
    # the same fix already applied to the NAV lookup below. Global ordering
    # (date, consuming-after-adding, id) is preserved per-folio by grouping
    # in query order, since a stable groupby over an already-ordered stream
    # keeps each group's relative order intact.
    all_transactions = (
        db.query(Transaction)
        .filter(Transaction.folio_id.in_([folio.id for folio in folios]))
        .order_by(
            Transaction.date,
            # Same-date purchases must sort before redemptions —
            # Transaction.id is a random uuid4, so id-only tiebreak
            # would let a same-day redemption randomly process first
            # and silently under-consume (no lots to draw from).
            case((Transaction.type.in_(_LOT_CONSUMING_TYPES), 1), else_=0),
            Transaction.id,
        )
        .all()
        if folios
        else []
    )
    transactions_by_folio: dict[uuid.UUID, list[Transaction]] = defaultdict(list)
    for txn in all_transactions:
        transactions_by_folio[txn.folio_id].append(txn)
    return folios, transactions_by_folio


def compute_realized_summary(db: Session, household_member_ids: list[uuid.UUID]) -> RealizedSummary:
    from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES, portfolio_xirr, xirr_string

    folios, by_folio = _load_folio_transactions(db, household_member_ids)
    states = FifoState.replay(db, folios, by_folio)
    members = {m.id: m for m in db.query(HouseholdMember).filter(HouseholdMember.id.in_(household_member_ids)).all()} if household_member_ids else {}
    schemes = {s.id: s for s in db.query(Scheme).filter(Scheme.id.in_({f.scheme_id for f in folios})).all()} if folios else {}
    groups = defaultdict(lambda: [Decimal("0"), Decimal("0")])
    transactions = defaultdict(list)
    for folio in folios:
        units, _, gain = _process_folio_lots(by_folio.get(folio.id, []), state=states[folio.id])
        key = (folio.household_member_id, folio.scheme_id, folio.plan_type)
        groups[key][0] += units
        groups[key][1] += gain
        transactions[key].extend(by_folio.get(folio.id, []))
    today = today_ist()
    maturities = _scheme_maturities(db, schemes, today)
    funds = []
    for (mid, sid, plan), (units, gain) in groups.items():
        maturity, _ = maturities[sid]
        matured = fund_status(schemes[sid], units, None, None, maturity, today) == "matured"
        if not transactions[(mid, sid, plan)] or (gain == 0 and not matured):
            continue
        fields = {}
        if matured:
            txns = transactions[(mid, sid, plan)]
            payout = sum((t.amount for t in txns if t.type == TransactionType.REDEMPTION), Decimal("0"))
            flows = [t for t in txns if t.type in _FUND_RELEVANT_TYPES]
            fields = dict(closed_reason="matured", payout=str(quantize_amount(payout)),
                          gain=str(quantize_amount(gain)),
                          xirr=xirr_string(portfolio_xirr(flows, Decimal("0"),
                              frozenset({TransactionType.SWITCH_IN}), price_date=max(t.date for t in txns))))
        funds.append(RealizedFund(scheme_id=str(sid), scheme_name=schemes[sid].name,
                     household_member_id=str(mid), household_member_name=members[mid].name,
                     plan_type=plan, realized_gain=str(quantize_amount(gain)), fully_sold=units == 0, **fields))
    return RealizedSummary(total=str(quantize_amount(sum((gain for units, gain in groups.values()), Decimal("0")))), funds=funds)


async def compute_holdings(
    db: Session, household_member_ids: list[uuid.UUID], *,
    scheme_ids: frozenset[uuid.UUID] | None = None, allow_stale_today: bool = False,
    stored_only: bool = False,
) -> list[HoldingRow]:
    if not household_member_ids:
        return []

    scheme_ids = frozenset(scheme_ids) if scheme_ids is not None else None  # hashable even if a caller passes a set or list
    # `stored_only` (read-only callers: the Home API) never fetches or writes a price, so its result must not
    # serve, or be served by, a call that is allowed to fetch.
    cache_key = (tuple(sorted(household_member_ids)), today_ist(), scheme_ids, allow_stale_today)
    if stored_only:
        cache_key += (True,)
    data_version = _holdings_data_version(db, cache_key[0])
    with _holdings_cache_lock:
        cached_entry = _holdings_cache.get(cache_key)
        if cached_entry is not None:
            cache_age = _holdings_cache_clock() - cached_entry.cached_at
            if cache_age <= _HOLDINGS_CACHE_TTL_SECONDS and cached_entry.data_version == data_version:
                return cached_entry.rows
            del _holdings_cache[cache_key]
        generation = tuple(_holdings_cache_generation[member_id] for member_id in cache_key[0])

    members = {
        m.id: m
        for m in db.query(HouseholdMember).filter(HouseholdMember.id.in_(household_member_ids)).all()
    }
    folios, transactions_by_folio = _load_folio_transactions(db, household_member_ids, scheme_ids=scheme_ids)
    states = FifoState.replay(db, folios, transactions_by_folio)

    grouped: dict[tuple[uuid.UUID, uuid.UUID, PlanType], list[Folio]] = defaultdict(list)
    for folio in folios:
        grouped[(folio.household_member_id, folio.scheme_id, folio.plan_type)].append(folio)



    computed: list[tuple[uuid.UUID, Scheme, PlanType, Decimal, Decimal, Decimal]] = []
    opening_info = {}
    folio_details = {}
    plan_verifications = {}
    for (member_id, scheme_id, plan_type), member_folios in grouped.items():
        plan_verifications[(member_id, scheme_id, plan_type)] = all(f.plan_verified for f in member_folios)
        scheme = db.get(Scheme, scheme_id)
        total_units = Decimal("0")
        total_cost = Decimal("0")
        total_realized = Decimal("0")
        openings = []
        details = []
        for folio in member_folios:
            transactions = transactions_by_folio.get(folio.id, [])
            units_held, cost_basis, realized_gain = _process_folio_lots(transactions, state=states[folio.id])
            if units_held > 0:
                details.append((folio, units_held, cost_basis))
            total_units += units_held
            total_cost += cost_basis
            total_realized += realized_gain
            openings.extend(t for t in transactions if is_opening_lot(t))

        folio_details[(member_id, scheme_id, plan_type)] = details
        if openings:
            opening_info[(member_id, scheme_id, plan_type)] = OpeningLotInfo(
                units=str(sum((t.units for t in openings), Decimal("0"))),
                since=min(t.date for t in openings),
                cost_source="nav_on_start" if any(t.cost_source == CostSource.NAV_ON_START for t in openings) else "cas_cost",
            )

        if total_units == 0:
            continue

        computed.append((member_id, scheme, plan_type, total_units, total_cost, total_realized))

    on_date = today_ist()
    # Forward the flag only when it is on, so every existing caller and test double sees the exact call it saw before.
    nav_kwargs = {"allow_stale_today": True} if allow_stale_today else {}
    if stored_only:
        nav_kwargs["stored_only"] = True
    scheme_date_pairs = [(scheme, on_date) for _, scheme, _, _, _, _ in computed]
    if get_nav_on_or_before is not _default_single_nav_lookup:
        # Compatibility seam for existing hand-built tests that replace the
        # former single-scheme lookup. Keep these awaits sequential so even a
        # DB-touching test double cannot make the sync Session concurrent.
        nav_results = {
            scheme.id: await get_nav_on_or_before(db, scheme, lookup_date, **nav_kwargs)
            for scheme, lookup_date in scheme_date_pairs
        }
    else:
        nav_results = await get_navs_on_or_before(db, scheme_date_pairs, **nav_kwargs)

    maturities = _scheme_maturities(db, {s.id: s for _, s, _, _, _, _ in computed}, on_date)
    stale_days = stale_nav_days(db)
    rows: list[HoldingRow] = []
    mixes = look_through_mixes(db, (s.id for _, s, _, _, _, _ in computed), on=on_date)
    for member_id, scheme, plan_type, total_units, total_cost, total_realized in computed:
        fund_class = classify_fund(scheme.sebi_category, scheme.name, mix=mixes.get(scheme.id))
        # A coarse CAS heading ('EQUITY') with a name that gives no hint still buckets by heading, as tax does.
        asset_bucket = legacy_bucket(_legacy_heading_fallback(fund_class, scheme.sebi_category))
        classification = dict(
            debt_type=fund_class.debt_type.value if fund_class.debt_type else None,
            class_source=fund_class.source.value, low_confidence=fund_class.low_confidence,
        )
        nav_result = nav_results[scheme.id]
        maturity, approximate = maturities[scheme.id]
        status = fund_status(scheme, total_units, nav_result[0] if nav_result else None,
                             nav_result[1] if nav_result else None, maturity, on_date, stale_days)
        lifecycle = dict(status=status, maturity_date=maturity, maturity_approximate=approximate)
        if status == "side_pocket":
            for folio in grouped[(member_id, scheme.id, plan_type)]:
                info = segregation_info(db, folio.id)
                if info is not None:
                    lifecycle["segregation"] = SegregationBlock(**{
                        key: (getattr(info, key, False) if key == "approximate" else
                              getattr(info, key) if key == "date" else
                              None if getattr(info, key) is None else str(getattr(info, key)))
                        for key in SegregationBlock.model_fields
                    })
                    break
        priced = nav_result is not None and status != "no_price"
        average_nav = (total_cost / total_units) if total_units else None
        slices = []
        details = folio_details[(member_id, scheme.id, plan_type)]
        invested_slices = _allocate_paisa([cost for _, _, cost in details])
        value_slices = _allocate_paisa([units * nav_result[0] for _, units, _ in details]) if priced else None
        for index, (folio, units, cost) in enumerate(details):
            invested = invested_slices[index]
            value = value_slices[index] if value_slices is not None else None
            slices.append(FolioSlice(folio_id=str(folio.id), folio_masked="XXXX" + folio.folio_number[-4:], folio_number=folio.folio_number,
                units=str(units), invested=str(invested), value=str(value) if value is not None else None))
        if not priced:
            rows.append(
                HoldingRow(
                    **lifecycle,
                    folios=slices,
                    scheme_id=str(scheme.id),
                    scheme_name=scheme.name,
                    amc_name=scheme.amc_name,
                    asset_class=asset_bucket,
                    **classification,
                    household_member_id=str(member_id),
                    household_member_name=members[member_id].name,
                    plan_type=plan_type,
                    plan_verified=plan_verifications[(member_id, scheme.id, plan_type)],
                    units_held=str(total_units),
                    average_nav=str(average_nav) if average_nav is not None else None,
                    current_nav=str(nav_result[0]) if nav_result else None,
                    current_nav_date=nav_result[1] if nav_result else None,
                    stale_nav=nav_result is not None and nav_result[1] < on_date - timedelta(days=4),
                    price_from_statement=scheme.source == SchemeSource.CAS_ONLY,
                    amount_invested=str(total_cost),
                    current_value=None,
                    current_profit_total=None,
                    realized_gain=str(total_realized),
                    unrealized_gain=None,
                    today_gain=None,
                    nav_unavailable=True,
                    opening_lot=opening_info.get((member_id, scheme.id, plan_type)),
                    sebi_category=scheme.sebi_category,
                )
            )
            continue
        current_nav, current_nav_date = nav_result
        previous = get_previous_nav_from_cache(db, scheme.id, current_nav_date)
        previous_nav = previous[0] if previous else current_nav

        current_value = total_units * current_nav
        unrealized_gain = current_value - total_cost
        current_profit_total = total_realized + unrealized_gain
        today_gain = (current_nav - previous_nav) * total_units
        if scheme.source == SchemeSource.CAS_ONLY:
            # Statement prices are weeks apart: the move since the previous one
            # isn't today's (6 Oct review M2).
            today_gain = Decimal("0")

        rows.append(
            HoldingRow(
                **lifecycle,
                folios=slices,
                scheme_id=str(scheme.id),
                scheme_name=scheme.name,
                amc_name=scheme.amc_name,
                asset_class=asset_bucket,
                **classification,
                household_member_id=str(member_id),
                household_member_name=members[member_id].name,
                plan_type=plan_type,
                plan_verified=plan_verifications[(member_id, scheme.id, plan_type)],
                units_held=str(total_units),
                average_nav=str(average_nav) if average_nav is not None else None,
                current_nav=str(current_nav),
                current_nav_date=current_nav_date,
                stale_nav=current_nav_date < today_ist() - timedelta(days=4),
                price_from_statement=scheme.source == SchemeSource.CAS_ONLY,
                amount_invested=str(total_cost),
                current_value=str(current_value),
                current_profit_total=str(current_profit_total),
                realized_gain=str(total_realized),
                unrealized_gain=str(unrealized_gain),
                today_gain=str(today_gain),
                opening_lot=opening_info.get((member_id, scheme.id, plan_type)),
                sebi_category=scheme.sebi_category,
            )
        )
    # Delayed publication, weekends, and holidays are normal; cache the
    # snapshot regardless of NAV date. Imports and successful newer-NAV
    # prefetches advance the generation and invalidate it explicitly.
    with _holdings_cache_lock:
        generation_is_current = generation == tuple(
            _holdings_cache_generation[member_id] for member_id in cache_key[0]
        )
        if generation_is_current:
            _holdings_cache[cache_key] = _HoldingsCacheEntry(
                rows=rows,
                cached_at=_holdings_cache_clock(),
                data_version=data_version,
            )
    return rows


def _allocate_paisa(values: list[Decimal]) -> list[Decimal]:
    """Allocate rounded total by largest fractional paisa; positive slices stay non-negative."""
    paisa = Decimal("0.01")
    parts = [value.quantize(paisa, rounding=ROUND_FLOOR) for value in values]
    remainder = int((quantize_amount(sum(values, Decimal("0"))) - sum(parts, Decimal("0"))) / paisa)
    order = sorted(range(len(values)), key=lambda index: values[index] - parts[index], reverse=True)
    for index in order[:remainder]:
        parts[index] += paisa
    return parts


_MONEY_FIELDS = ("amount_invested", "current_value", "realized_gain", "unrealized_gain", "current_profit_total", "today_gain")


class HoldingXirrFields(TypedDict, total=False):
    xirr: str | None
    xirr_as_of: str | None
    xirr_basis: XirrBasis | None
    since_purchase_return: str | None
    xirr_caution: XirrCaution | None


def consolidate_holdings(
    rows: list[HoldingRow], xirr_by_scope: dict[str, dict[uuid.UUID, HoldingXirrFields | str | None]],
) -> list[ConsolidatedHolding]:
    """Pure view over the existing cached rows; no NAV reads or XIRR calculation.

    Money is rounded at the child boundary, then summed, so parent and visible
    children agree to paisa. A missing price keeps totals unknown, never partial.
    Empty scope maps count members with no holdings towards the four-member cap.
    """
    member_ids = {r.household_member_id for r in rows} | (set(xirr_by_scope) - {"combined"})
    member_rates_available = len(member_ids) <= 4

    def xirr_fields(scope: str, scheme_id: uuid.UUID) -> HoldingXirrFields:
        rate = xirr_by_scope.get(scope, {}).get(scheme_id)
        return rate if isinstance(rate, dict) else {"xirr": rate}

    grouped = defaultdict(list)
    for row in rows:
        grouped[(row.scheme_id, row.plan_type)].append(row)
    result = []
    for (sid, plan), group in grouped.items():
        scheme_id = uuid.UUID(sid)
        children = []
        for row in group:
            data = row.model_dump()
            for field in _MONEY_FIELDS:
                value = data[field]
                data[field] = str(quantize_amount(Decimal(value))) if value is not None else None
            units = Decimal(row.units_held)
            # Plain decimal text everywhere the browser parses units or prices: str(Decimal) can print "1E+3".
            data["units_held"] = format(units, "f")
            if data["current_nav"] is not None:
                data["current_nav"] = format(Decimal(data["current_nav"]), "f")
            data["folios"] = [{**folio, "units": format(Decimal(folio["units"]), "f")} for folio in data["folios"]]
            data["average_nav"] = format(Decimal(data["amount_invested"]) / units, "f") if units else None
            fields = xirr_fields(row.household_member_id, scheme_id) if member_rates_available else {}
            children.append(ConsolidatedHoldingChild(**data, **fields))
        def summed(field):
            values = [getattr(child, field) for child in children]
            return None if any(v is None for v in values) else str(sum((Decimal(v) for v in values), Decimal("0")))
        units = sum((Decimal(c.units_held) for c in children), Decimal("0"))
        invested = summed("amount_invested")
        openings = [c.opening_lot for c in children if c.opening_lot is not None]
        opening = None if not openings else OpeningLotInfo(
            units=str(sum((Decimal(o.units) for o in openings), Decimal("0"))),
            since=min(o.since for o in openings),
            cost_source=next((source for source in ("nav_on_start", "manual", "cas_cost") if any(o.cost_source == source for o in openings))),
        )
        first = children[0]
        dates = [c.current_nav_date for c in children if c.current_nav_date is not None]
        result.append(ConsolidatedHolding(
            status=first.status, maturity_date=first.maturity_date,
            maturity_approximate=first.maturity_approximate, segregation=first.segregation,
            scheme_id=sid, scheme_name=first.scheme_name, amc_name=first.amc_name, asset_class=first.asset_class,
            debt_type=first.debt_type, class_source=first.class_source, low_confidence=first.low_confidence,
            plan_type=plan, plan_verified=all(c.plan_verified for c in children), sebi_category=first.sebi_category,
            units_held=format(units, "f"), average_price=format(Decimal(invested) / units, "f") if units and invested is not None else None,
            amount_invested=invested, current_value=summed("current_value"), realized_gain=summed("realized_gain"),
            unrealized_gain=summed("unrealized_gain"), current_profit_total=summed("current_profit_total"), today_gain=summed("today_gain"),
            current_nav=first.current_nav if all(c.current_nav == first.current_nav for c in children) else None,
            current_nav_date=min(dates) if len(dates) == len(children) else None,
            stale_nav=any(c.stale_nav for c in children), nav_unavailable=any(c.nav_unavailable for c in children),
            price_from_statement=any(c.price_from_statement for c in children), opening_lot=opening,
            children=children, **xirr_fields("combined", scheme_id),
        ))
    return result
