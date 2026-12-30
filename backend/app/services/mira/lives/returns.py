"""Historical monthly returns from stored NavHistory and current holding weights (B6)."""
import asyncio
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetOwner
from app.models.enums import Relationship
from app.models.reference import NavHistory, Scheme
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import compute_holdings


@dataclass(frozen=True)
class FilledFund:
    scheme_name: str
    before_date: date
    category: str


@dataclass(frozen=True)
class Months:
    values: tuple[float, ...]
    months_of_history: int
    filled_from: tuple[FilledFund, ...] = ()
    pot: Decimal = Decimal('0')
    has_gold_or_property: bool = False


def adult_member_ids(db: Session, member_ids: list[UUID]) -> list[UUID]:
    """Exclude children: a child's holdings are never counted."""
    if not member_ids:
        return []
    rows = db.execute(
        select(HouseholdMember.id, HouseholdMember.relationship).where(HouseholdMember.id.in_(member_ids))
    ).all()
    return [mid for mid, rel in rows if rel != Relationship.CHILD]


def _month_end_navs(rows: list[tuple[UUID, date, Decimal]]) -> dict[UUID, dict[tuple[int, int], Decimal]]:
    by_scheme: dict[UUID, dict[tuple[int, int], Decimal]] = defaultdict(dict)
    for sid, dt, nav in rows:
        by_scheme[sid][(dt.year, dt.month)] = nav
    return by_scheme


def _monthly_return_map(navs: dict[tuple[int, int], Decimal]) -> dict[tuple[int, int], float]:
    returns: dict[tuple[int, int], float] = {}
    for (year, month), nav in sorted(navs.items()):
        prev_ym = (year - 1, 12) if month == 1 else (year, month - 1)
        prev_nav = navs.get(prev_ym)
        if prev_nav is not None and prev_nav > 0:
            returns[(year, month)] = float(nav / prev_nav - Decimal('1'))
    return returns


def monthly_returns(db: Session, member_ids: list[UUID], today: date) -> Months:
    """Compute time-weighted monthly portfolio returns using stored NavHistory in batched queries."""
    adults = adult_member_ids(db, member_ids)
    has_assets = False
    if adults:
        has_assets = db.scalar(
            select(Asset.id)
            .join(AssetOwner, AssetOwner.asset_id == Asset.id)
            .where(
                Asset.status == 'active',
                Asset.asset_class.in_(('gold', 'real_estate')),
                AssetOwner.household_member_id.in_(adults),
            )
        ) is not None

    if not adults:
        return Months((), 0, (), Decimal('0'), has_assets)

    holdings = asyncio.run(compute_holdings(db, adults, allow_stale_today=True, stored_only=True))
    weights: dict[UUID, Decimal] = defaultdict(Decimal)
    for row in holdings:
        if row.nav_unavailable or row.current_value is None:
            continue
        val = Decimal(row.current_value)
        if val > 0:
            weights[UUID(row.scheme_id)] += val

    pot = sum(weights.values(), Decimal('0'))
    if not weights:
        return Months((), 0, (), Decimal('0'), has_assets)

    held_ids = list(weights.keys())
    schemes = {
        s.id: s
        for s in db.scalars(select(Scheme).where(Scheme.id.in_(held_ids))).all()
    }

    # One query for all held funds' month-end prices.
    nav_rows = db.execute(
        select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav)
        .where(NavHistory.scheme_id.in_(held_ids), NavHistory.date <= today)
        .order_by(NavHistory.scheme_id, NavHistory.date)
    ).all()
    held_navs = _month_end_navs(list(nav_rows))
    scheme_returns = {sid: _monthly_return_map(held_navs.get(sid, {})) for sid in held_ids}

    young_ids = [sid for sid in held_ids if len(scheme_returns[sid]) < 36]
    filled_from: list[FilledFund] = []
    if young_ids:
        categories = {schemes[sid].sebi_category for sid in young_ids if sid in schemes and schemes[sid].sebi_category}
        peer_ids_by_cat: dict[str, list[UUID]] = {}
        all_peer_ids: list[UUID] = []
        for cat in categories:
            peers = list(db.scalars(
                select(Scheme.id)
                .where(Scheme.sebi_category == cat, Scheme.id.notin_(held_ids))
                .limit(30)
            ).all())
            peer_ids_by_cat[cat] = peers
            all_peer_ids.extend(peers)

        peer_returns: dict[UUID, dict[tuple[int, int], float]] = {}
        if all_peer_ids:
            peer_nav_rows = db.execute(
                select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav)
                .where(NavHistory.scheme_id.in_(all_peer_ids), NavHistory.date <= today)
                .order_by(NavHistory.scheme_id, NavHistory.date)
            ).all()
            peer_navs = _month_end_navs(list(peer_nav_rows))
            peer_returns = {pid: _monthly_return_map(peer_navs.get(pid, {})) for pid in all_peer_ids}

        for sid in young_ids:
            scheme = schemes.get(sid)
            if scheme is None or not scheme.sebi_category:
                continue
            peers = peer_ids_by_cat.get(scheme.sebi_category, [])
            if not peers:
                continue
            own = scheme_returns[sid]
            first_own = min(own) if own else None
            cat_months: dict[tuple[int, int], list[float]] = defaultdict(list)
            for pid in peers:
                for ym, ret in peer_returns.get(pid, {}).items():
                    if ym not in own and (first_own is None or ym < first_own):
                        cat_months[ym].append(ret)
            if cat_months:
                for ym, vals in cat_months.items():
                    own[ym] = float(median(vals))
                before_dt = date(first_own[0], first_own[1], 1) if first_own else today
                filled_from.append(FilledFund(scheme.name, before_dt, scheme.sebi_category))

    all_months = sorted({ym for rets in scheme_returns.values() for ym in rets})
    portfolio_returns: list[float] = []
    for ym in all_months:
        num = 0.0
        den = 0.0
        for sid, w in weights.items():
            r = scheme_returns[sid].get(ym)
            if r is not None:
                wf = float(w)
                num += wf * r
                den += wf
        if den > 0:
            portfolio_returns.append(num / den)

    return Months(
        values=tuple(portfolio_returns),
        months_of_history=len(portfolio_returns),
        filled_from=tuple(filled_from),
        pot=pot,
        has_gold_or_property=has_assets,
    )
