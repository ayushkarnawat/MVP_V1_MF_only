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
    dates = db.scalars(select(NavHistory.date).where(NavHistory.scheme_id == scheme_id,
        NavHistory.date <= end).order_by(NavHistory.date.desc()).limit(2)).all()
    if dates != [end, start]:
        return None
    found = price_move(db, scheme_id, end)
    return found[0] if found else None


def price_dates(db, scheme_id: UUID, on: date) -> tuple[date, date] | None:
    rows = db.scalars(select(NavHistory.date).where(NavHistory.scheme_id == scheme_id,
        NavHistory.date <= on).order_by(NavHistory.date.desc()).limit(2)).all()
    return (rows[1], rows[0]) if len(rows) == 2 and price_move(db, scheme_id, on) else None


def similar_move(db, fund: Scheme, start: date, end: date) -> tuple[Decimal | None, int]:
    plan = getattr(fund.plan_type, 'value', fund.plan_type)
    pool = load_pool(db, fund.sebi_category, plan, on=end)
    grouped: dict[str, Decimal] = {}
    own_key = fund.family_key or str(fund.id)
    for row in pool:
        if row.fund_key == own_key or row.is_legacy_class or row.option_kind != 'growth':
            continue
        move = dated_move(db, row.scheme_id, start, end)
        if move is not None:
            grouped.setdefault(row.fund_key, move)
    return (median(grouped.values()) if len(grouped) >= MIN_SIMILAR_FUNDS else None, len(grouped))


def index_moves(db, start: date, end: date):
    funds = index_funds(db, load_dictionaries(db))
    return [(fund, move) for fund in funds if (move := dated_move(db, fund.id, start, end)) is not None]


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
