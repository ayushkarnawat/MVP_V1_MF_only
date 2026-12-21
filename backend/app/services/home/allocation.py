from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Literal

from sqlalchemy.orm import Session

from app.core.decimal_utils import AMOUNT_PLACES, quantize_amount
from app.models.reference import Scheme
from app.services.dashboard.allocation_labels import asset_class_bucket
from app.services.dashboard.holdings import compute_holdings
from app.services.home.movers import spread_cents
from app.services.home.stored import load_fresh_sections, scope_key_for
from app.services.dashboard.schemas import NotCountedFund, not_counted_funds


ALLOCATION_CLASSES: tuple[tuple[str, str, Literal["live", "coming_soon"]], ...] = (
    ("equity", "Equity", "live"),
    ("debt", "Debt", "live"),
    ("gold", "Gold", "live"),
    ("real_estate", "Real Estate (property and REITs)", "live"),
    ("others", "Others", "live"),
    ("direct_stocks", "Direct stocks", "coming_soon"),
    ("fds_bonds", "FDs and bonds", "coming_soon"),
    ("us_stocks", "US stocks", "coming_soon"),
)
LIVE_KEYS = ("equity", "debt", "gold", "real_estate", "others")
PERCENT_PLACES = Decimal("0.01")


@dataclass(frozen=True)
class ClassFund:
    scheme_id: str
    name: str
    value: Decimal
    share_of_class: Decimal
    # True for a fund that has no holdings file yet: it is placed by its SEBI category, not by its holdings.
    by_category: bool = False


@dataclass(frozen=True)
class ClassRow:
    key: str
    label: str
    status: Literal["live", "coming_soon"]
    value: Decimal | None
    percentage: Decimal | None
    funds: tuple[ClassFund, ...] = ()


@dataclass(frozen=True)
class MemberValue:
    member_id: uuid.UUID
    name: str
    value: Decimal


@dataclass(frozen=True)
class MemberShare:
    member_id: uuid.UUID
    name: str
    value: Decimal
    percentage: Decimal


@dataclass(frozen=True)
class StoredMix:
    equity: Decimal
    debt: Decimal
    gold: Decimal
    others: Decimal
    total_value: Decimal
    covered_value: Decimal
    nav_as_of: date | None
    computed_at: datetime
    real_estate: Decimal = Decimal("0")
    funds: Mapping[str, tuple[ClassFund, ...]] = field(default_factory=dict)
    disclosed_values: Mapping[str, Decimal] = field(default_factory=dict)
    holdings_as_of: date | None = None  # the oldest holdings file behind the mix


@dataclass(frozen=True)
class Allocation:
    source: Literal["analytics", "dashboard_buckets"]
    approximate: bool
    total_value: Decimal
    classes: tuple[ClassRow, ...]
    covered_pct: Decimal | None
    mix_as_of: date | None
    mix_computed_at: datetime | None
    members: tuple[MemberShare, ...] | None
    not_counted: tuple[NotCountedFund, ...] = ()
    by_source: Mapping[str, Mapping[str, Decimal]] = field(default_factory=dict)
    tracked_wealth: Decimal | None = None
    footnotes: tuple[str, ...] = ()
    rough_entry_count: int = 0
    performance_value: Decimal | None = None
    performance_excluded_value: Decimal = Decimal("0")
    # Net (after loans) property class total; classes[].value stays gross. None for MF-only payloads.
    real_estate_net: Decimal | None = None
    # Funds with no holdings file yet, sorted by their SEBI category (21 Dec QA, Invesco and Mahindra Manulife).
    by_category_value: Decimal | None = None
    by_category_pct: Decimal | None = None
    holdings_as_of: date | None = None


def _zero(value: Decimal) -> Decimal:
    return abs(value) if value.is_zero() else value


def _percentage(value: Decimal, total: Decimal) -> Decimal:
    if total == 0:
        return Decimal("0.00")
    return _zero((value / total * Decimal("100")).quantize(
        PERCENT_PLACES, rounding=ROUND_HALF_UP
    ))


def parse_stored_allocation(
    payload: Mapping[str, Any], computed_at: datetime
) -> StoredMix | None:
    try:
        summary = payload["asset_allocation"] if "asset_allocation" in payload else payload
        if summary["hide_headlines"]:
            return None
        total = Decimal(str(summary["total_portfolio_value"]))
        covered = Decimal(str(summary["covered_value"]))
        nav_value = summary["nav_as_of"]
        nav_as_of = date.fromisoformat(nav_value) if nav_value is not None else None
        holdings_value = summary.get("holdings_as_of")
        holdings_as_of = date.fromisoformat(str(holdings_value)[:10]) if holdings_value else None
        class_values = {key: Decimal("0") for key in ("equity", "debt", "gold", "cash_like", "real_estate", "others")}
        class_funds: dict[str, list[ClassFund]] = {}
        for row in summary["as_disclosed"]["classes"]:
            key = row["key"]
            if key in class_values:
                class_values[key] = Decimal(str(row["value"]))
                target = "others" if key == "cash_like" else key
                for fund in row.get("funds") or ():
                    value = Decimal(str(fund["value"]))
                    if not value.is_finite() or value <= 0:
                        continue
                    class_funds.setdefault(target, []).append(ClassFund(
                        scheme_id=str(fund["scheme_id"]),
                        name=fund["scheme_name"],
                        value=value,
                        share_of_class=Decimal("0.00"),
                    ))
    except (InvalidOperation, KeyError, TypeError, ValueError):
        return None
    if total <= 0 or covered <= 0 or any(value < 0 for value in class_values.values()):
        return None
    computed = computed_at if computed_at.tzinfo is not None else computed_at.replace(tzinfo=timezone.utc)
    five_classes = any(row["key"] == "others" for row in summary["as_disclosed"]["classes"])
    others = (class_values["others"] + max(total - sum(class_values.values(), Decimal("0")), Decimal("0"))
              if five_classes else max(total - class_values["equity"] - class_values["debt"] - class_values["gold"], Decimal("0")))
    return StoredMix(
        equity=class_values["equity"],
        debt=class_values["debt"],
        gold=class_values["gold"],
        others=others,
        real_estate=class_values["real_estate"],
        funds={key: tuple(funds) for key, funds in class_funds.items()},
        disclosed_values={
            key: class_values[key] if key != "others" else class_values["others"] + class_values["cash_like"]
            for key in class_funds
        },
        total_value=total,
        covered_value=covered,
        nav_as_of=nav_as_of,
        computed_at=computed,
        holdings_as_of=holdings_as_of,
    )


def sort_uncovered_by_category(
    mix: StoredMix, uncovered: Iterable[tuple[str, str, Decimal, str]], scale: Decimal = Decimal("1"),
) -> StoredMix:
    """Place funds that have no holdings file into their SEBI category instead of Others.

    `uncovered` is (scheme_id, scheme_name, value, sebi_category). Values are today's; the stored mix is in the money of
    the day it was computed, so `scale` (stored total / today's total) brings them to the same money before anything
    moves, and the fund rows keep today's value. Hybrids still land in Others by category,
    but are named in the class pop-up and the footnote. The mix keeps its own shares for covered funds."""
    if not any(mix.funds.values()):
        # A payload stored before fund lists existed cannot tell covered funds from uncovered ones: moving any
        # fund would count it twice, so leave the stored mix exactly as it is.
        return mix
    weights = {"equity": mix.equity, "debt": mix.debt, "gold": mix.gold, "real_estate": mix.real_estate, "others": mix.others}
    funds = {key: list(value) for key, value in mix.funds.items()}
    # Only what the stored mix itself counted as uncovered can move out of Others; never more.
    budget = max(mix.total_value - mix.covered_value, Decimal("0"))
    known = {fund.scheme_id for values in mix.funds.values() for fund in values}
    moved = Decimal("0")
    for scheme_id, name, value, category in uncovered:
        if scheme_id in known or value <= 0:
            continue
        key = bucket_class(category or "", name)
        if key != "others":  # an "others" fund already sits in the Others remainder; only name it in the pop-up
            step = min(value * scale, budget)
            weights[key] += step
            moved += step
            budget -= step
        funds.setdefault(key, []).append(ClassFund(scheme_id, name, value, Decimal("0.00"), by_category=True))
    # What moved out of the Others remainder (never below zero).
    weights["others"] = max(weights["others"] - moved, Decimal("0"))
    return replace(mix, equity=weights["equity"], debt=weights["debt"], gold=weights["gold"],
                   real_estate=weights["real_estate"], others=weights["others"],
                   funds={key: tuple(value) for key, value in funds.items()})


REIT_NAME_MARKERS = ('reit', 'real estate investment trust', 'real estate trust', 'nexus select trust')


def bucket_class(sebi_category: str, scheme_name: str = "") -> Literal["equity", "debt", "gold", "real_estate", "others"]:
    text = (sebi_category + " " + scheme_name).lower()
    if "invit" in text or "infrastructure investment trust" in text:
        return "others"
    if any(marker in text for marker in REIT_NAME_MARKERS):
        return "real_estate"
    bucket = asset_class_bucket(sebi_category, scheme_name)
    if bucket == "Equity":
        return "equity"
    if bucket == "Debt":
        return "debt"
    if "gold" in text or "silver" in text:
        return "gold"
    return "others"


def bucket_values(items: Iterable[tuple[Decimal, str]]) -> dict[str, Decimal]:
    result = {key: Decimal("0") for key in LIVE_KEYS}
    for value, category in items:
        result[bucket_class(category)] += value
    return result


def _class_funds(
    funds: Sequence[ClassFund], class_value: Decimal, *, covered_value: Decimal | None = None,
) -> tuple[ClassFund, ...]:
    merged: dict[str, ClassFund] = {}
    for fund in funds:  # the same fund held by two members is one row
        if fund.by_category and fund.value > 0:
            held = merged.get(fund.scheme_id)
            merged[fund.scheme_id] = fund if held is None else replace(held, value=held.value + fund.value)
    funds = [fund for fund in funds if not fund.by_category]
    covered_rows = _class_funds_covered(funds, class_value, covered_value=covered_value)
    room = max(Decimal("100.00") - sum((fund.share_of_class for fund in covered_rows), Decimal("0")), Decimal("0"))
    tail_rows = []
    for fund in sorted(merged.values(), key=lambda fund: (-fund.value, fund.scheme_id)):
        # Never let the class add up to more than 100, whatever the stored and today's money look like.
        share = min(_percentage_down(fund.value, class_value) if class_value > 0 else Decimal("0.00"), room)
        room -= share
        tail_rows.append(ClassFund(fund.scheme_id, fund.name, fund.value, share, by_category=True))
    return covered_rows + tuple(tail_rows)


def _percentage_down(value: Decimal, total: Decimal) -> Decimal:
    # Rounded down so the shares of a class never add to more than 100.
    return (value / total * Decimal("100")).quantize(PERCENT_PLACES, rounding=ROUND_DOWN)


def _class_funds_covered(
    funds: Sequence[ClassFund], class_value: Decimal, *, covered_value: Decimal | None = None,
) -> tuple[ClassFund, ...]:
    covered_value = class_value if covered_value is None else covered_value
    # Whole cents, rounded down: spread_cents works in cents, so a sub-cent covered value could
    # push the summed floors above target_units (a cap the disclosed percent must not exceed).
    covered_value = covered_value.quantize(AMOUNT_PLACES, rounding=ROUND_DOWN)
    if class_value <= 0 or covered_value <= 0 or not funds:
        return ()
    by_scheme: dict[str, Decimal] = {}
    names: dict[str, str] = {}
    for fund in funds:
        if fund.value > 0:
            by_scheme[fund.scheme_id] = by_scheme.get(fund.scheme_id, Decimal("0")) + fund.value
            names[fund.scheme_id] = fund.name
    if not by_scheme:
        return ()
    # Uncovered exposure belongs to the class, but must not inflate its known funds.
    values = spread_cents(covered_value, by_scheme)
    ordered = sorted(values, key=lambda scheme_id: (-values[scheme_id], scheme_id))
    partial_shares: dict[str, Decimal] = {}
    if covered_value < class_value:
        parts = {
            scheme_id: divmod(value * Decimal("10000"), class_value)
            for scheme_id, value in values.items()
        }
        target_units = divmod(covered_value * Decimal("10000"), class_value)[0]
        extra_units = max(0, int(target_units - sum((part[0] for part in parts.values()), Decimal("0"))))
        ranked = sorted(parts, key=lambda scheme_id: (-parts[scheme_id][1], scheme_id))
        winners = set(ranked[:extra_units])
        partial_shares = {
            scheme_id: (whole + (Decimal("1") if scheme_id in winners else Decimal("0"))) * PERCENT_PLACES
            for scheme_id, (whole, _) in parts.items()
        }
    remaining = Decimal("100.00")
    result = []
    for index, scheme_id in enumerate(ordered):
        if covered_value == class_value:
            share = remaining if index == len(ordered) - 1 else min(
                _percentage(values[scheme_id], class_value), remaining,
            )
        else:
            share = partial_shares[scheme_id]
        result.append(ClassFund(scheme_id, names[scheme_id], values[scheme_id], share))
        remaining -= share
    return tuple(result)


def build_allocation(
    *,
    total_value: Decimal,
    mix: StoredMix | None,
    buckets: Mapping[str, Decimal] | None,
    members: Sequence[MemberValue] | None,
    funds: Mapping[str, Sequence[ClassFund]] | None = None,
) -> Allocation:
    if total_value == 0:
        source: Literal["analytics", "dashboard_buckets"] = "dashboard_buckets"
        approximate = False
        live_values = {key: Decimal("0.00") for key in LIVE_KEYS}
        covered_pct = None
        mix_as_of = None
        mix_computed_at = None
    else:
        weights = None if mix is None else {
            "equity": mix.equity,
            "debt": mix.debt,
            "gold": mix.gold,
            "real_estate": mix.real_estate,
            "others": mix.others,
        }
        if weights is not None and sum(weights.values(), Decimal("0")) > 0:
            source = "analytics"
            approximate = False
            live_values = spread_cents(total_value, weights)
            covered_pct = _percentage(mix.covered_value, mix.total_value)
            mix_as_of = mix.nav_as_of
            mix_computed_at = mix.computed_at
        else:
            if buckets is None:
                raise ValueError("buckets are required when no usable stored mix exists")
            live_values = {
                key: _zero(quantize_amount(buckets.get(key, Decimal("0"))))
                for key in LIVE_KEYS
            }
            if sum(live_values.values(), Decimal("0")) != total_value:
                raise ValueError("bucket values must add exactly to total_value")
            source = "dashboard_buckets"
            approximate = True
            covered_pct = None
            mix_as_of = None
            mix_computed_at = None

    source_funds = mix.funds if source == "analytics" else funds or {}
    covered_values = dict(live_values)
    if source == "analytics":
        for key in LIVE_KEYS:
            if weights[key] > 0 and key in mix.disclosed_values:
                covered_values[key] = min(live_values[key], quantize_amount(
                    live_values[key] * mix.disclosed_values[key] / weights[key]
                ))
    for key in LIVE_KEYS:  # funds placed by category are never "covered", whatever the stored disclosure says
        placed = sum((fund.value for fund in source_funds.get(key, ()) if fund.by_category), Decimal("0"))
        if placed > 0:
            covered_values[key] = max(min(covered_values[key], live_values[key] - placed), Decimal("0"))
    classes = tuple(
        ClassRow(
            key=key,
            label=label,
            status=status,
            value=live_values[key] if status == "live" else None,
            percentage=_percentage(live_values[key], total_value) if status == "live" else None,
            funds=_class_funds(
                source_funds.get(key, ()), live_values[key], covered_value=covered_values[key],
            ) if status == "live" else (),
        )
        for key, label, status in ALLOCATION_CLASSES
    )
    member_rows = None
    if members is not None:
        member_rows = tuple(
            MemberShare(
                member_id=member.member_id,
                name=member.name,
                value=_zero(member.value),
                percentage=_percentage(member.value, total_value),
            )
            for member in members
        )
    by_category_value = None
    if source == "analytics":
        placed = sum((fund.value for values in mix.funds.values() for fund in values if fund.by_category), Decimal("0"))
        by_category_value = placed if placed > 0 else None
    return Allocation(
        source=source,
        approximate=approximate,
        total_value=total_value,
        classes=classes,
        covered_pct=covered_pct,
        mix_as_of=mix_as_of,
        mix_computed_at=mix_computed_at,
        members=member_rows,
        by_category_value=by_category_value,
        by_category_pct=_percentage(by_category_value, total_value) if by_category_value is not None and total_value > 0 else None,
        holdings_as_of=mix.holdings_as_of if source == "analytics" else None,
    )


async def _load_mf_allocation(
    db: Session,
    user_id: uuid.UUID,
    *,
    scope: Literal["aggregate", "member"],
    household_member_ids: Sequence[uuid.UUID],
    members: Sequence[tuple[uuid.UUID, str]],
) -> Allocation:
    rows = await compute_holdings(
        db, list(household_member_ids), allow_stale_today=True, stored_only=True
    )
    not_counted = tuple(not_counted_funds(rows))
    valued_rows = [
        (row, quantize_amount(Decimal(row.current_value)))
        for row in rows
        if not row.nav_unavailable and row.current_value is not None
    ]
    total_value = sum((value for _, value in valued_rows), Decimal("0.00"))

    member_values = None
    if scope == "aggregate" and len(members) > 1:
        by_member = {member_id: Decimal("0.00") for member_id, _ in members}
        for row, value in valued_rows:
            member_id = uuid.UUID(row.household_member_id)
            if member_id in by_member:
                by_member[member_id] += value
        member_values = [
            MemberValue(member_id, name, by_member[member_id])
            for member_id, name in members
        ]

    if total_value == 0:
        return replace(build_allocation(
            total_value=Decimal("0.00"), mix=None, buckets=None, members=member_values
        ), not_counted=not_counted)

    scope_key = scope_key_for(scope, household_member_ids)
    sections = load_fresh_sections(
        db,
        user_id,
        scope_key=scope_key,
        sections=["asset_allocation"],
        household_member_ids=household_member_ids,
    )
    mix = None
    if section := sections.get("asset_allocation"):
        mix = parse_stored_allocation(section.payload, section.computed_at)
    if not_counted:
        # A cached mix may still contain the excluded fund; rebuild from valued rows.
        mix = None

    buckets = None
    funds: dict[str, list[ClassFund]] = {}
    scheme_ids = {uuid.UUID(row.scheme_id) for row, _ in valued_rows}
    if mix is not None:
        # Funds with no holdings file yet were all counted as Others; sort them by their SEBI category instead.
        known = {fund.scheme_id for values in mix.funds.values() for fund in values}
        uncovered_ids = {uuid.UUID(row.scheme_id) for row, _ in valued_rows if row.scheme_id not in known}
        if uncovered_ids:  # no extra query when every held fund has a holdings file
            uncovered_categories = dict(
                db.query(Scheme.id, Scheme.sebi_category).filter(Scheme.id.in_(uncovered_ids)).all()
            )
            mix = sort_uncovered_by_category(mix, (
                (row.scheme_id, row.scheme_name, value, uncovered_categories.get(uuid.UUID(row.scheme_id), "") or "")
                for row, value in valued_rows
            ), scale=mix.total_value / total_value if total_value > 0 else Decimal("1"))
    if mix is None:
        if not not_counted:  # an unpriced fund forces this path by design; only a missing stored mix is a fault
            from app.services.admin import degraded
            # No usable stored mix: Home falls back to fund categories only. Scope is the view, never a person.
            degraded.record_degraded("Home allocation", "no_stored_mix", scope, "category-only fallback")
        categories = dict(
            db.query(Scheme.id, Scheme.sebi_category)
            .filter(Scheme.id.in_(scheme_ids))
            .all()
        )
        buckets = {key: Decimal("0.00") for key in LIVE_KEYS}
        for row, value in valued_rows:
            key = bucket_class(categories.get(uuid.UUID(row.scheme_id), "") or "", row.scheme_name)
            buckets[key] += value
            funds.setdefault(key, []).append(ClassFund(
                scheme_id=row.scheme_id, name=row.scheme_name, value=value,
                share_of_class=Decimal("0.00"),
            ))
    return replace(build_allocation(
        total_value=total_value,
        mix=mix,
        buckets=buckets,
        members=member_values,
        funds=funds,
    ), not_counted=not_counted)


async def load_allocation(
    db: Session,
    user_id: uuid.UUID,
    *,
    scope: Literal["aggregate", "member"],
    household_member_ids: Sequence[uuid.UUID],
    members: Sequence[tuple[uuid.UUID, str]],
    on: date | None = None,
) -> Allocation:
    from app.services.assets.valuations import today_ist
    from app.services.networth.aggregator import compute_networth

    mf = await _load_mf_allocation(db, user_id, scope=scope,
        household_member_ids=household_member_ids, members=members)
    result = await compute_networth(db, household_member_ids, on or today_ist(),
        user_id=user_id, _mf_allocation=mf, trusted_members=True)
    if not result.has_assets:
        return replace(mf, by_source=result.by_source)
    gross = sum((c.gross_value for c in result.classes.values()), Decimal('0'))
    percentages = spread_cents(Decimal('100.00'), {k: c.gross_value for k, c in result.classes.items()}) if gross else {}
    # Merge after reading: stored analytics payloads and their keys are untouched.
    classes = tuple(replace(row,
        value=result.classes[row.key].gross_value if row.key in result.classes else Decimal('0'),
        percentage=percentages.get(row.key, Decimal('0.00')),
        funds=_class_funds(row.funds,
            result.classes[row.key].gross_value if row.key in result.classes else Decimal('0'),
            covered_value=min(sum((f.value for f in row.funds if not f.by_category), Decimal('0')),
                              result.classes[row.key].gross_value if row.key in result.classes else Decimal('0'))),
    ) if row.status == 'live' else row for row in mf.classes)
    member_rows = None
    if scope == 'aggregate' and len(members) > 1:
        member_percentages = spread_cents(Decimal('100.00'), result.member_values) if gross else {}
        member_rows = tuple(MemberShare(mid, name, result.member_values.get(mid, Decimal('0')),
            member_percentages.get(mid, Decimal('0.00'))) for mid, name in members)
    by_category_pct = (_percentage(mf.by_category_value, gross)
                       if mf.by_category_value is not None and gross > 0 else None)
    return replace(mf, total_value=gross, classes=classes, members=member_rows, by_category_pct=by_category_pct,
        by_source=result.by_source, tracked_wealth=result.tracked_wealth,
        footnotes=tuple(result.footnotes), rough_entry_count=result.rough_entry_count,
        performance_value=result.performance_value, performance_excluded_value=result.performance_excluded_value,
        real_estate_net=result.classes['real_estate'].net_value if 'real_estate' in result.classes else Decimal('0'))
