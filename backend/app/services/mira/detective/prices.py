"""Comparable moves from stored growth prices, with no fetch or session writes."""
import asyncio
import re
from datetime import date
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import select

from app.models.enums import AssetType
from app.models.reference import NavHistory, Scheme, StockMaster
from app.services.analytics.lookthrough import build_lookthrough_table, compute_disclosure_scope
from app.services.analytics.scheme_universe import load_pool
from app.services.mira.detective.checks import MIN_SIMILAR_FUNDS
from app.services.mira.world.moves import index_funds, price_move
from app.services.news.normalise import load_dictionaries, sector_key

BROAD = re.compile(r'\b(nifty\s*(50|500)|sensex)\b', re.I)


def dated_move(db, scheme_id: UUID, start: date, end: date) -> Decimal | None:
    return dated_moves(db, [scheme_id], start, end).get(scheme_id)


def dated_moves(db, scheme_ids, start: date, end: date) -> dict[UUID, Decimal]:
    if not scheme_ids or (end - start).days > 7 or end <= start:
        return {}
    prices = {}
    for sid, day, nav in db.execute(select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
            NavHistory.scheme_id.in_(scheme_ids), NavHistory.date.in_((start, end)))):
        prices.setdefault(sid, {})[day] = nav
    return {sid: (rows[end] / rows[start] - 1) * 100 for sid, rows in prices.items()
            if start in rows and end in rows and rows[start] > 0}


def price_dates(db, scheme_id: UUID, on: date) -> tuple[date, date] | None:
    rows = db.scalars(select(NavHistory.date).where(NavHistory.scheme_id == scheme_id,
        NavHistory.date <= on).order_by(NavHistory.date.desc()).limit(2)).all()
    return (rows[1], rows[0]) if len(rows) == 2 and (rows[0]-rows[1]).days <= 7 else None


def similar_move(db, fund: Scheme, start: date, end: date, *, pool=None, moves=None) -> tuple[Decimal | None, int]:
    plan = getattr(fund.plan_type, 'value', fund.plan_type)
    pool = load_pool(db, fund.sebi_category, plan, on=end) if pool is None else pool
    grouped: dict[str, Decimal] = {}
    own_key = fund.family_key or str(fund.id)
    moves = dated_moves(db, [r.scheme_id for r in pool], start, end) if moves is None else moves
    for row in pool:
        if row.fund_key == own_key or row.is_legacy_class or row.option_kind != 'growth':
            continue
        move = moves.get(row.scheme_id)
        if move is not None:
            grouped.setdefault(row.fund_key, move)
    return (median(grouped.values()) if len(grouped) >= MIN_SIMILAR_FUNDS else None, len(grouped))


def index_moves(db, start: date, end: date, *, funds=None, moves=None):
    funds = index_funds(db, load_dictionaries(db)) if funds is None else funds
    moves = dated_moves(db, [fund.id for fund in funds], start, end) if moves is None else moves
    return [(fund, moves[fund.id]) for fund in funds if fund.id in moves]


def broad_move(moves) -> Decimal | None:
    found = [move for fund, move in moves if not fund.foreign and BROAD.search(fund.name)]
    return median(found) if found else None


def sector_move(moves, key: str, *, foreign: bool = False) -> Decimal | None:
    found = [move for fund, move in moves if fund.foreign == foreign
             and (('sector', key) in fund.keys or foreign)]
    return median(found) if found else None


def foreign_sector_weights(db, member_ids, holdings) -> dict[str, Decimal]:
    table = build_lookthrough_table(asyncio.run(compute_disclosure_scope(db, list(member_ids), holdings=holdings)))
    sectors = dict(db.execute(select(StockMaster.isin, StockMaster.sector)).all()) if table.rows else {}
    weights = {}
    for row in table.rows:
        key = sector_key(sectors.get(row.isin) or '')
        if row.asset_type == AssetType.EQUITY_INTERNATIONAL and key:
            weights[key] = weights.get(key, Decimal('0')) + row.exposure_pct
    return weights
