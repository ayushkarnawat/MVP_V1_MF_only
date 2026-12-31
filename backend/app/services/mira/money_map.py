"""Read-only exposures, using the same amounts and entity keys as Home news."""
import asyncio
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability
from app.models.enums import AssetType
from app.models.mira import MiraGoalProfile
from app.models.reference import StockMaster
from app.models.user import HouseholdMember, User
from app.services.analytics.lookthrough import build_lookthrough_table, compute_disclosure_scope
from app.services.analytics.schemas import LookthroughCoverage
from app.services.dashboard.holdings import compute_holdings
from app.services.dashboard.member_details import require_member
from app.services.home.allocation import load_allocation
from app.services.home.context import resolve_scope
from app.services.home.movers import load_sector_weights
from app.services.mira.errors import MiraError
from app.services.mira.world.events import WorldEvent
from app.services.news.config import SECTOR_LABELS
from app.services.news.match import _allocation_entities, _group_by_fund_category, _group_by_fund_house, _pct
from app.services.news.normalise import normalise_title, sector_key
from app.services.real_estate.loans import current_balance
from app.services.real_estate.ownership import LoanOwnership, load, selected_loan_share

ZERO = Decimal('0')
EQUITY = {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL}


@dataclass(frozen=True)
class Position:
    fund: str
    key: str
    amount: Decimal
    foreign: bool
    tags: frozenset[tuple[str, str]]


@dataclass(frozen=True)
class Part:
    owner: str
    amount: Decimal
    through: tuple[str, ...]
    foreign_amount: Decimal = ZERO
    positions: tuple[Position, ...] = ()
    member_id: str = ''


@dataclass(frozen=True)
class Exposure:
    name: str
    amount: Decimal | None
    share_pct: Decimal | None
    owners: tuple[str, ...]
    through: tuple[str, ...]
    kind: str
    key: str
    parts: tuple[Part, ...] = ()
    on: date | None = None


@dataclass(frozen=True)
class MoneyMap:
    sectors: tuple[Exposure, ...]
    companies: tuple[Exposure, ...]
    funds: tuple[Exposure, ...]
    goals: tuple[Exposure, ...]
    loans: tuple[Exposure, ...]
    dates: tuple[Exposure, ...]
    coverage: LookthroughCoverage
    excluded_share: Decimal
    nav_as_of: date | None
    holdings_as_of: date | None
    total_value: Decimal = ZERO

    @property
    def entities(self) -> tuple[Exposure, ...]:
        return self.sectors + self.companies + self.funds


@dataclass(frozen=True)
class Touch:
    amount: Decimal
    share_pct: Decimal | None
    owners: tuple[str, ...]
    funds: tuple[str, ...]
    change_rupees: Decimal | None
    coverage: LookthroughCoverage
    excluded_share: Decimal


async def _read(db, user, ids, today):
    holdings = await compute_holdings(db, list(ids), allow_stale_today=True, stored_only=True)
    holdings = [r for r in holdings if not r.nav_unavailable and r.current_value is not None
                and Decimal(r.current_value) > 0]
    table = build_lookthrough_table(await compute_disclosure_scope(db, list(ids), holdings=holdings))
    members = [(mid, db.get(HouseholdMember, mid).name) for mid in ids]
    allocation = await load_allocation(db, user.id, scope='member' if len(ids) == 1 else 'aggregate',
        household_member_ids=ids, members=members, on=today)
    return holdings, table, allocation


def _amounts(db, holdings, table, allocation, today):
    """Amount, display share and contributing funds; no inverse of a rounded percentage."""
    total = allocation.total_value or ZERO
    valued = [(row, Decimal(row.current_value)) for row in holdings]
    result = {}
    def add(kind, key, name, amount, share, through=(), foreign=ZERO):
        previous = result.get((kind, key))
        if previous:
            amount += previous[1]
            share = share + previous[2] if share is not None and previous[2] is not None else None
            through = sorted(set(through) | set(previous[3]))
            foreign += previous[4]
        result[(kind, key)] = (name, amount, share, tuple(through), foreign)
    for row, amount in valued:
        add('fund', row.scheme_id, row.scheme_name, amount, _pct(amount, total), (row.scheme_name,))
    for entity in [*_group_by_fund_house(valued, total), *_group_by_fund_category(valued, total)]:
        ids = {sid for sid, _ in entity.funds}
        amount = sum((v for row, v in valued if row.scheme_id in ids), ZERO)
        add(entity.kind, entity.key, entity.label, amount, entity.exposure_pct, (name for _, name in entity.funds))
    for entity in _allocation_entities(allocation):
        key = 'gold' if entity.kind == 'asset_class' else 'debt'
        row = next(c for c in allocation.classes if c.key == key)
        add(entity.kind, entity.key, entity.label, row.value, entity.exposure_pct, (f.name for f in row.funds))
    weights = load_sector_weights(db, {UUID(row.scheme_id) for row in holdings}, today)
    sectors = {}
    for row, value in valued:
        for raw, weight in weights.get(UUID(row.scheme_id), {}).items():
            key = sector_key(raw)
            if key is not None:
                amount, funds = sectors.setdefault(key, (ZERO, set()))
                funds.add(row.scheme_name)
                sectors[key] = (amount + value * weight / 100, funds)
    stock_sectors = dict(db.execute(select(StockMaster.isin, StockMaster.sector)).all()) if table.rows else {}
    foreign_sectors = {}
    for row in table.rows:
        if row.asset_type not in EQUITY:
            continue
        foreign = row.asset_type == AssetType.EQUITY_INTERNATIONAL
        key = normalise_title(row.instrument_name) if foreign else row.isin or f'name:{normalise_title(row.instrument_name)}'
        add('stock', key, row.instrument_name, row.exposure_value,
            None if table.hide_headlines else row.exposure_pct,
            (f.scheme_name for f in row.contributing_funds), row.exposure_value if foreign else ZERO)
        sector = sector_key(stock_sectors.get(row.isin) or '')
        if foreign and sector:
            foreign_sectors[sector] = foreign_sectors.get(sector, ZERO) + row.exposure_value
    for key, (amount, funds) in sectors.items():
        add('sector', key, SECTOR_LABELS.get(key, key), amount, None if table.hide_headlines else _pct(amount, total),
            sorted(funds), foreign_sectors.get(key, ZERO))
    class_values = {(('asset_class','gold_silver') if row.key == 'gold' else ('rates_macro','rates'), str(f.scheme_id)): f.value
                    for row in allocation.classes if row.key in {'gold', 'debt'} for f in row.funds}
    positions = _positions(valued, table, weights, stock_sectors, result, class_values)
    return {key: (*entry, tuple(p for p in positions if key in p.tags)) for key, entry in result.items()}


def _positions(valued, table, weights, stock_sectors, amounts, class_values=None):
    """Partition each fund into disjoint stock, sector remainder and undisclosed rupees."""
    positions = []
    funds = {}
    for row, value in valued:
        old = funds.get(row.scheme_id, (row.scheme_name, ZERO))
        funds[row.scheme_id] = (row.scheme_name, old[1] + value)
    for sid, (name, value) in funds.items():
        common = {key for key, entry in amounts.items() if key[0] not in {'stock', 'sector', 'asset_class', 'rates_macro'} and name in entry[3]}
        remaining = value
        sectors = {}
        for i, row in enumerate(table.rows):
            if row.asset_type not in EQUITY:
                continue
            contribution = next((f for f in row.contributing_funds if str(f.scheme_id) == sid), None)
            if contribution is None:
                continue
            amount = min(remaining, max(ZERO, value * contribution.stock_weight_pct / 100))
            remaining -= amount
            foreign = row.asset_type == AssetType.EQUITY_INTERNATIONAL
            stock = normalise_title(row.instrument_name) if foreign else row.isin or f'name:{normalise_title(row.instrument_name)}'
            sector = sector_key(stock_sectors.get(row.isin) or row.sector_raw or '')
            tags = common | {('stock', stock)}
            if sector:
                tags.add(('sector', sector))
                sectors[sector] = sectors.get(sector, ZERO) + amount
            positions.append(Position(sid, f'stock:{i}', amount, foreign, frozenset(tags)))
        for raw, weight in weights.get(UUID(sid), {}).items():
            key = sector_key(raw)
            if key:
                amount = min(remaining, max(ZERO, value * weight / 100 - sectors.get(key, ZERO)))
                remaining -= amount
                positions.append(Position(sid, f'sector:{key}', amount, False, frozenset(common | {('sector', key)})))
        for key, entry in amounts.items():
            if key[0] not in {'asset_class', 'rates_macro'} or name not in entry[3]:
                continue
            denominator = sum((v for n, v in funds.values() if n in entry[3]), ZERO)
            wanted = class_values.get((key, sid), ZERO) if class_values is not None else entry[1] * value / denominator if denominator else ZERO
            amount = min(remaining, max(ZERO, wanted))
            remaining -= amount
            positions.append(Position(sid, f'class:{key[0]}:{key[1]}', amount, False, frozenset(common | {key})))
        positions.append(Position(sid, 'rest', remaining, False, frozenset(common)))
    for key, entry in amounts.items():
        matched = sum((p.amount for p in positions if key in p.tags), ZERO)
        remaining = max(ZERO, entry[1] - matched)
        if remaining and (key[0] in {'asset_class', 'rates_macro'} or matched == 0):
            positions.append(Position(f'{key[0]}:{key[1]}', 'rest', remaining, False, frozenset({key})))
    return positions


def build_map(db: Session, user: User, member_id: UUID | None, today: date) -> MoneyMap:
    try:
        scope = resolve_scope(db, user, member_id)
        for mid in scope.member_ids:
            require_member(db, user.id, mid)
    except HTTPException:
        raise MiraError('not_found') from None
    with db.no_autoflush:
        holdings, table, allocation = asyncio.run(_read(db, user, scope.member_ids, today))
        all_amounts = _amounts(db, holdings, table, allocation, today)
        by_member = {}
        for mid in scope.member_ids:
            values = (holdings, table, allocation) if len(scope.member_ids) == 1 else asyncio.run(_read(db, user, (mid,), today))
            by_member[mid] = _amounts(db, *values, today)
        exposures = []
        for (kind, key), (name, amount, share, through, _, _) in all_amounts.items():
            if amount <= 0:
                continue
            parts = tuple(Part(db.get(HouseholdMember, mid).name, entry[1], entry[3], entry[4], entry[5], str(mid))
                          for mid, amounts in by_member.items()
                          if (entry := amounts.get((kind, key))) and entry[1] > 0)
            exposures.append(Exposure(name, amount, share, tuple(p.owner for p in parts), through, kind, key, parts))
        goals, loans, dates = _goals_and_loans(db, user, scope.member_ids, today, scope.scope == 'aggregate')
        return MoneyMap(tuple(e for e in exposures if e.kind == 'sector'),
                        tuple(e for e in exposures if e.kind == 'stock'),
                        tuple(e for e in exposures if e.kind not in {'sector', 'stock'}),
                        goals, loans, dates, table.coverage, table.excluded_share,
                        table.nav_as_of, table.holdings_as_of, allocation.total_value or ZERO)


def _goals_and_loans(db, user, ids, today, aggregate):
    goals, loans, dates = [], [], []
    rows = db.scalars(select(MiraGoalProfile).where(MiraGoalProfile.user_id == user.id,
        or_(MiraGoalProfile.member_id.in_(ids), MiraGoalProfile.member_id.is_(None))))
    for row in rows:
        # A family goal is visible in the family scope, never attributed to one person.
        if row.member_id is None and not aggregate:
            continue
        owners = (db.get(HouseholdMember, row.member_id).name,) if row.member_id else ()
        item = Exposure(row.name, row.amount, None, owners, (), 'goal', str(row.id), on=row.target_date)
        goals.append(item)
        if row.target_date:
            dates.append(item)
    for asset in db.scalars(select(Asset).where(Asset.user_id == user.id, Asset.asset_class == 'real_estate', Asset.status == 'active')):
        ownership = load(db, asset)
        for loan in db.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id)):
            if (loan.start_date and loan.start_date > today) or (loan.closed_on and loan.closed_on <= today):
                continue
            amount, _, _ = current_balance(db, loan, today)
            if amount is None:
                continue
            parts = tuple(Part(db.get(HouseholdMember, mid).name, part, (asset.name,)) for mid in ids
                          if (part := amount * selected_loan_share(ownership, LoanOwnership(loan.borrower_share_pct), (mid,))) > 0)
            if parts:
                loans.append(Exposure(asset.name, sum((p.amount for p in parts), ZERO), None,
                    tuple(p.owner for p in parts), (asset.name,), 'loan', str(loan.id), parts))
    return tuple(goals), tuple(loans), tuple(dates)


def touches(event: WorldEvent, money_map: MoneyMap) -> Touch | None:
    selected, owners, funds = {}, set(), set()
    missing_move = False
    hidden_share = False
    for tag in event.main_tags:
        foreign = bool(tag.get('foreign'))
        for exposure in money_map.entities:
            if (exposure.kind, exposure.key) != (tag['kind'], tag['key']):
                continue
            move = next((m for m in event.moves if m.stands_for == f'{exposure.kind}:{exposure.key}'
                         and (m.name == 'US index funds') == foreign), None)
            for part in exposure.parts:
                for position in part.positions:
                    if position.amount <= 0 or (exposure.kind in {'stock', 'sector'} and position.foreign != foreign):
                        continue
                    key = (part.member_id or part.owner, position.fund, position.key)
                    if key in selected:
                        continue
                    selected[key] = (position.amount, position.amount * move.change_pct / 100 if move else None)
                    missing_move |= move is None
                    hidden_share |= exposure.share_pct is None
                    owners.add(part.owner)
                    funds.update(part.through)
    if not selected:
        return None
    amount = sum((v[0] for v in selected.values()), ZERO)
    share = amount / money_map.total_value * 100 if money_map.total_value and not hidden_share else None
    return Touch(amount, share, tuple(sorted(owners)), tuple(sorted(funds)),
                 None if missing_move else sum((v[1] for v in selected.values()), ZERO),
                 money_map.coverage, money_map.excluded_share)
