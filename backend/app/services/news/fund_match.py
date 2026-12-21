"""Family-level fund matching and a separate one-year article store."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import and_, func, tuple_
from sqlalchemy.orm import Session

from app.models.news import FundNewsItem
from app.models.reference import Scheme, SchemeFundManager
from app.services.news.ingest import RawArticle
from app.services.news.normalise import (
    Dictionaries, _candidates, _contains_word, _index_by_first_word,
    fund_house_key, normalise_title, tag_title,
)

FUND_NEWS_RETENTION_DAYS = 365


def fund_key(scheme: Scheme) -> str:
    return scheme.family_key or str(scheme.id)


@dataclass(frozen=True)
class FundMatch:
    fund_key: str
    matched_by: str


@dataclass(frozen=True)
class FundMatcher:
    names: Mapping[str, frozenset[str]]
    managers: Mapping[str, tuple[tuple[str, str], ...]]
    name_index: Mapping[str, tuple[str, ...]] = field(init=False)
    manager_index: Mapping[str, tuple[str, ...]] = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "name_index", _index_by_first_word(self.names))
        object.__setattr__(self, "manager_index", _index_by_first_word(self.managers))


def build_fund_matcher(db: Session) -> FundMatcher:
    schemes = db.query(Scheme).filter(Scheme.is_active.is_(True)).all()
    by_id = {s.id: s for s in schemes}
    names: dict[str, set[str]] = {}
    managers: dict[str, set[tuple[str, str]]] = {}
    for scheme in schemes:
        alias = normalise_title(scheme.base_name or "")
        if len(alias.split()) >= 3:
            names.setdefault(alias, set()).add(fund_key(scheme))
    latest = db.query(
        SchemeFundManager.scheme_id, func.max(SchemeFundManager.reference_period).label("period"),
    ).group_by(SchemeFundManager.scheme_id).subquery()
    rows = db.query(SchemeFundManager).join(latest, and_(
        SchemeFundManager.scheme_id == latest.c.scheme_id,
        SchemeFundManager.reference_period == latest.c.period,
    )).join(Scheme, Scheme.id == SchemeFundManager.scheme_id).filter(Scheme.is_active.is_(True))
    for row in rows:
        scheme = by_id[row.scheme_id]
        alias = normalise_title(row.manager_name)
        if len(alias.split()) >= 2:
            managers.setdefault(alias, set()).add((fund_key(scheme), fund_house_key(scheme.amc_name)))
    return FundMatcher({k: frozenset(v) for k, v in names.items()},
                       {k: tuple(sorted(v)) for k, v in managers.items()})


def match_fund_news(title: str, matcher: FundMatcher, dictionaries: Dictionaries) -> list[FundMatch]:
    text = normalise_title(title)
    words = text.split()
    found: dict[str, str] = {}
    for alias in _candidates(matcher.name_index, words):
        if _contains_word(text, alias):
            for key in matcher.names[alias]:
                found[key] = "fund_name"
    houses = {tag.key for tag in tag_title(title, dictionaries) if tag.kind == "fund_house"}
    # Owner decision pending (H4-16, 8 Dec): a title naming a manager and their fund house
    # is attached to every fund that manager runs at that house. Pinned by
    # test_house_and_manager_attaches_to_every_fund_of_that_manager; do not narrow without the owner's call.
    for alias in _candidates(matcher.manager_index, words):
        if _contains_word(text, alias):
            for key, house in matcher.managers[alias]:
                if house in houses:
                    found.setdefault(key, "house_and_manager")
    return [FundMatch(key, found[key]) for key in sorted(found)]


@dataclass(frozen=True)
class FundNewsStoreResult:
    inserted: int
    skipped_existing: int
    skipped_global: int


def store_fund_news(
    db: Session, articles: Sequence[RawArticle], matcher: FundMatcher,
    dictionaries: Dictionaries, now: datetime,
) -> FundNewsStoreResult:
    pending: list[tuple[RawArticle, FundMatch]] = []
    skipped_global = 0
    for article in articles:
        if article.origin != "indian":
            skipped_global += 1
            continue
        pending.extend((article, match) for match in match_fund_news(article.title, matcher, dictionaries))
    pairs = list({(match.fund_key, article.url) for article, match in pending})
    db.flush()
    existing: set[tuple[str, str]] = set()
    for start in range(0, len(pairs), 500):
        existing.update(db.query(FundNewsItem.family_key, FundNewsItem.url).filter(
            tuple_(FundNewsItem.family_key, FundNewsItem.url).in_(pairs[start:start + 500]),
        ).all())
    inserted = skipped_existing = 0
    for article, match in pending:
        pair = (match.fund_key, article.url)
        if pair in existing:
            skipped_existing += 1
            continue
        db.add(FundNewsItem(id=uuid5(NAMESPACE_URL, f"{match.fund_key}|{article.url}"),
                           family_key=match.fund_key, url=article.url, title=article.title,
                           source=article.source, published_at=article.published_at,
                           ingested_at=now, matched_by=match.matched_by))
        existing.add(pair)
        inserted += 1
    return FundNewsStoreResult(inserted, skipped_existing, skipped_global)


def purge_fund_news(db: Session, now: datetime, *, days: int = FUND_NEWS_RETENTION_DAYS) -> int:
    db.flush()
    return db.query(FundNewsItem).filter(
        FundNewsItem.published_at < now - timedelta(days=days),
    ).delete(synchronize_session=False)
