"""Bulk-load Growth representatives and apply Scorer V2 history gates."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.benchmarks import CATEGORY_BENCHMARK
from app.services.explore.normalise import base_name, family_key, option_kind
from app.services.explore.peer_rule import PeerFlag, PoolRow, peer_flag, peer_minimum, pick_pool_rows
from app.services.explore.score_card import NOT_SCORED_TEXT_KEYS


@dataclass(frozen=True)
class SchemeRef:
    scheme_id: UUID
    amfi_code: str | None
    plan_type: str
    history_months: int


@dataclass
class PeerGroup:
    category_key: str
    plan_type: str
    full: list[SchemeRef]
    provisional: list[SchemeRef]
    flag: PeerFlag
    not_scored: dict[UUID, str]
    peer_minimum: int = 6


def _history_months(first: date | None, as_of: date) -> int:
    if first is None:
        return 0
    months = (as_of.year - first.year) * 12 + as_of.month - first.month + 1
    if as_of.day < monthrange(as_of.year, as_of.month)[1]:
        months -= 1
    return max(0, months)


def build_universe(db: Session, as_of: date) -> list[PeerGroup]:
    minimum = peer_minimum(db, as_of)
    with db.no_autoflush:
        schemes = list(db.scalars(select(Scheme).where(Scheme.is_active.is_(True)).order_by(Scheme.id)))
        bounds = {identity: (first, last) for identity, first, last in db.execute(
            select(NavHistory.scheme_id, func.min(NavHistory.date), func.max(NavHistory.date))
            .where(NavHistory.date <= as_of).group_by(NavHistory.scheme_id)
        )}

    pools: dict[tuple[str, str], list[PoolRow]] = {}
    unknown: dict[str, dict[UUID, str]] = {}
    for scheme in schemes:
        category = canonical_category(scheme.sebi_category)
        kind = option_kind(scheme.name, scheme.option_kind)
        if category not in CATEGORY_BENCHMARK or kind != "growth":
            continue
        plan = scheme.plan_type.value.upper() if scheme.plan_type is not None else "UNKNOWN"
        if plan not in {"DIRECT", "REGULAR"}:
            unknown.setdefault(category, {})[scheme.id] = NOT_SCORED_TEXT_KEYS["plan_unknown"]
            continue
        first, last = bounds.get(scheme.id, (None, None))
        pools.setdefault((category, plan), []).append(PoolRow(
            scheme_id=scheme.id, amfi_code=scheme.amfi_code,
            fund_key=scheme.family_key or family_key(scheme.amc_name, scheme.base_name or base_name(scheme.name)),
            plan_type=plan, option_kind=kind, nav_date=last,
            history_days=(last - first).days if first is not None and last is not None else 0,
            is_legacy_class=any(word in scheme.name.lower() for word in ("institutional", "retail")),
        ))

    # Unknown plans are report-only: neither plan gains a peer from these IDs.
    for category in unknown:
        for plan in ("DIRECT", "REGULAR"):
            pools.setdefault((category, plan), [])

    groups = []
    for (category, plan), rows in sorted(pools.items()):
        full, provisional = [], []
        not_scored = unknown.pop(category, {})
        for row in pick_pool_rows(rows):
            months = _history_months(bounds.get(row.scheme_id, (None, None))[0], as_of)
            ref = SchemeRef(row.scheme_id, row.amfi_code, plan, months)
            if months >= 85:
                full.append(ref)
            elif months >= 37:
                provisional.append(ref)
            else:
                not_scored[row.scheme_id] = NOT_SCORED_TEXT_KEYS["history_under_3_years"]
        flag = peer_flag(len(full), minimum=minimum)
        if flag == "not_ranked":
            for ref in full + provisional:
                not_scored[ref.scheme_id] = NOT_SCORED_TEXT_KEYS["small_group"]
            full, provisional = [], []
        groups.append(PeerGroup(category, plan, full, provisional, flag, not_scored, minimum))
    return groups
