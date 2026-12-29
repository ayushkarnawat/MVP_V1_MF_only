"""A stored board of public events: headlines about one thing within 48 hours."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mira import MiraWorldEvent
from app.models.news import NewsItem
from app.services.mira.world.moves import Move, index_funds, moves_for
from app.services.mira.world.tags import entity_tags, event_kind, identity, main_tags, official
from app.services.news.normalise import load_dictionaries

IST = timezone(timedelta(hours=5, minutes=30))
_TOGETHER = timedelta(hours=48)
_LOOK_BACK = timedelta(days=5)  # an older event can get no new headline; news itself is deleted after 14 days


@dataclass(frozen=True)
class WorldEvent:
    id: UUID
    kind: Literal['market', 'sector', 'policy', 'commodity']
    title: str
    starts_at: datetime
    moves: tuple[Move, ...]
    tags: tuple[dict, ...]
    source_urls: tuple[str, ...]

    @property
    def main_tags(self) -> tuple[dict, ...]:
        """What the event is about. The other tags were only mentioned by one of its headlines."""
        return tuple(tag for tag in self.tags if tag.get('main'))


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _ist_day(value: datetime) -> date:
    return value.astimezone(IST).date()


def events_since(db: Session, since: datetime) -> list[WorldEvent]:
    return [WorldEvent(row.id, row.kind, row.title, _utc(row.starts_at),
                       tuple(Move(m['name'], Decimal(m['change_pct']), date.fromisoformat(m['on']), m['stands_for'])
                             for m in row.moves_json), tuple(row.tags), tuple(row.source_urls))
            for row in db.scalars(select(MiraWorldEvent).where(MiraWorldEvent.starts_at >= since)
                                  .order_by(MiraWorldEvent.starts_at, MiraWorldEvent.id))]


@dataclass
class _Group:
    start: datetime
    title: str
    anchor: str
    last: datetime
    main: tuple[dict, ...]
    tags: dict[tuple[str, str, bool], dict] = field(default_factory=dict)
    urls: set[str] = field(default_factory=set)

    @property
    def about(self) -> set[tuple[str, str, bool]]:
        return {identity(tag) for tag in self.main}


def _groups(db: Session, now: datetime, dictionaries) -> list[_Group]:
    """The first headline says what a group is about and that never grows. Otherwise one headline on two
    subjects would join both, and soon the whole day would be one event."""
    groups: list[_Group] = []
    for item in db.scalars(select(NewsItem).where(NewsItem.published_at <= now, NewsItem.published_at >= now - _LOOK_BACK)
                           .order_by(NewsItem.published_at, NewsItem.url)):
        tags = entity_tags(item, dictionaries)
        if not tags:
            continue
        keys, at = {identity(tag) for tag in tags}, _utc(item.published_at)
        group = next((g for g in groups if at - g.start <= _TOGETHER and keys & g.about), None)
        if group is None:
            group = _Group(at, item.title, item.url, at, main_tags(tags))
            groups.append(group)
        group.last = at
        group.tags.update({identity(tag): tag for tag in tags})
        group.urls.add(item.url)
    return groups


def build_events(db: Session, now: datetime) -> int:
    dictionaries = load_dictionaries(db)
    funds = index_funds(db, dictionaries)
    stored = {url: row for row in db.scalars(select(MiraWorldEvent).where(
        MiraWorldEvent.starts_at >= now - _LOOK_BACK - _TOGETHER)) for url in row.source_urls}
    changed = 0
    for group in _groups(db, now, dictionaries):
        row = next((stored[url] for url in sorted(group.urls) if url in stored), None)
        if row is not None and _utc(row.starts_at) < group.start:
            continue  # its first headlines are out of the look-back or deleted: what is stored knows more
        first_day, last_day = _ist_day(group.start), _ist_day(group.start + _TOGETHER)
        moves = tuple(m for m in moves_for(db, group.main, _ist_day(group.last), funds=funds)
                      if first_day <= m.on <= last_day)
        if not any(m.change_pct for m in moves) and not any(official(url) for url in group.urls):
            continue  # talk only
        about = group.about
        payload = dict(kind=event_kind(group.main), title=group.title, starts_at=group.start,
                       moves_json=[dict(name=m.name, change_pct=str(m.change_pct), on=m.on.isoformat(), stands_for=m.stands_for)
                                   for m in moves],
                       tags=[{**group.tags[key], 'main': key in about} for key in sorted(group.tags)],
                       source_urls=sorted(group.urls))
        if row is None:
            db.add(MiraWorldEvent(id=uuid5(NAMESPACE_URL, 'mira-world:' + group.anchor), **payload))
            changed += 1
        elif any((_utc(row.starts_at) if key == 'starts_at' else getattr(row, key)) != value
                 for key, value in payload.items()):
            for key, value in payload.items():
                setattr(row, key, value)
            changed += 1
    db.flush()
    return changed
