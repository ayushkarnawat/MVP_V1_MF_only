"""Daily changes in stored index-fund prices. Nothing here asks a website."""
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme
from app.services.analytics.scheme_universe import is_index_fund
from app.services.news.config import SECTOR_KEY_BY_RAW
from app.services.news.normalise import Dictionaries, load_dictionaries, normalise_title, tag_title

# A fund house's or a category's own index funds say nothing about news on that house or category.
_PRICED_KINDS = {'sector', 'asset_class', 'rates_macro'}
_US = re.compile(r'\b(us|usa|nasdaq|s&p|america)\b', re.I)
_LONGEST_GAP = timedelta(days=7)  # more days between two prices is an old fund, not a day's move


@dataclass(frozen=True)
class Move:
    name: str
    change_pct: Decimal
    on: date
    stands_for: str


@dataclass(frozen=True)
class IndexFund:
    id: UUID
    name: str
    foreign: bool
    keys: frozenset[tuple[str, str]]


def price_move(db: Session, scheme_id: UUID, on: date) -> tuple[Decimal, date] | None:
    return price_moves(db, [scheme_id], on).get(scheme_id)


def price_moves(db: Session, scheme_ids, on: date) -> dict[UUID, tuple[Decimal, date]]:
    if not scheme_ids:
        return {}
    ranked = select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav,
        func.row_number().over(partition_by=NavHistory.scheme_id, order_by=NavHistory.date.desc()).label('rank')).where(
            NavHistory.scheme_id.in_(scheme_ids), NavHistory.date <= on).subquery()
    prices = {}
    for sid, day, nav in db.execute(select(ranked.c.scheme_id, ranked.c.date, ranked.c.nav)
                                  .where(ranked.c.rank <= 2).order_by(ranked.c.date.desc())):
        prices.setdefault(sid, []).append((day, nav))
    return {sid: ((rows[0][1] / rows[1][1] - 1) * 100, rows[0][0]) for sid, rows in prices.items()
            if len(rows) == 2 and rows[1][1] > 0 and rows[0][0] - rows[1][0] <= _LONGEST_GAP}


def index_funds(db: Session, dictionaries: Dictionaries) -> tuple[IndexFund, ...]:
    """Read once per run. Payout options are left out: their price drops at every payout."""
    found = []
    rows = db.execute(select(Scheme.id, Scheme.name, Scheme.sebi_category).where(
        Scheme.is_active.is_(True), or_(Scheme.option_kind.is_(None), Scheme.option_kind.in_(('growth', 'other'))),
    ).order_by(Scheme.id))
    for scheme_id, name, category in rows:
        if not is_index_fund(name, category):
            continue
        folded = normalise_title(name)
        keys = {(tag.kind, tag.key) for tag in tag_title(name, dictionaries) if tag.kind in _PRICED_KINDS}
        keys.update(('sector', key) for raw, key in SECTOR_KEY_BY_RAW.items()
                    if re.search(r'(?<!\w)' + re.escape(normalise_title(raw)) + r'(?!\w)', folded))
        found.append(IndexFund(scheme_id, name, bool(_US.search(name)), frozenset(keys)))
    return tuple(found)


def moves_for(db: Session, tags: Iterable[dict], on: date, *, funds: tuple[IndexFund, ...] | None = None) -> tuple[Move, ...]:
    """One move per tag: the middle one of its index funds with the newest price, so one odd fund cannot decide."""
    funds = index_funds(db, load_dictionaries(db)) if funds is None else funds
    prices = price_moves(db, [fund.id for fund in funds], on)
    result = []
    for tag in tags:
        foreign = bool(tag.get('foreign', False))
        moved = [(found[1], found[0], fund.name) for fund in funds
                 if fund.foreign == foreign and (foreign or (tag['kind'], tag['key']) in fund.keys)
                 and (found := prices.get(fund.id)) is not None]
        if not moved:
            continue
        newest = max(day for day, _, _ in moved)
        same_day = sorted((change, name) for day, change, name in moved if day == newest)
        change, name = same_day[(len(same_day) - 1) // 2]
        result.append(Move('US index funds' if foreign else name, change, newest, f"{tag['kind']}:{tag['key']}"))
    return tuple(result)
