"""Source-linked news and fixed-template updates from stored fund data."""
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, computed_field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.news import FundNewsItem
from app.models.reference import Scheme, SchemeFundManager, SchemeTer
from app.services.analytics.holdings_history import months_available
from app.services.explore.holdings_changes import holdings_changes
from app.services.fund_page.schemas import Unavailable, plain
from app.services.news.fund_match import fund_key
from app.services.news.normalise import _contains_word, normalise_title

FilterKind = Literal["manager_change", "strategy", "portfolio", "regulatory", "flows"]
NewsKind = Literal["manager_change", "strategy", "portfolio", "regulatory", "flows", "other"]
UpdateCode = Literal["manager_added", "manager_left", "ter_up", "ter_down", "month_published", "portfolio_move"]
MAX_ITEMS = 50
PORTFOLIO_MOVE_MONTHS = 3
PORTFOLIO_MOVE_MIN_NAMES = 3
OFFICIAL_HOSTS = ("sebi.gov.in", "amfiindia.com", "nseindia.com", "bseindia.com")
IST = timezone(timedelta(hours=5, minutes=30))
UPDATE_TEXT = {
    "manager_added": "{name} was added as a fund manager.",
    "manager_left": "{name} is no longer listed as a fund manager.",
    "ter_up": "The total expense ratio rose from {from}% to {to}%.",
    "ter_down": "The total expense ratio fell from {from}% to {to}%.",
    "month_published": "A new month of holdings was published: {month}.",
    "portfolio_move": "Holdings changed in {month}: new {new}, exited {exited}.",
}
NEWS_KIND_PHRASES: dict[NewsKind, tuple[str, ...]] = {
    "manager_change": ("fund manager", "co fund manager", "appoints", "resigns", "steps down", "takes charge", "new manager"),
    "regulatory": ("sebi", "circular", "exit load", "addendum", "regulation", "regulatory", "notice", "tax"),
    "flows": ("inflow", "inflows", "outflow", "outflows", "redemption", "redemptions", "net flows", "sip flows", "aum"),
    "portfolio": ("adds", "trims", "stake", "portfolio", "holdings", "buys", "sells", "exits"),
    "strategy": ("strategy", "mandate", "merger", "merge", "reclassification", "rebrand", "renamed", "name change", "new fund offer", "nfo"),
}
_MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MANAGER_SOURCE = "Unifolio data from the fund factsheet"
_TER_SOURCE = "Unifolio data from AMFI"
_HOLDINGS_SOURCE = "Unifolio data from the monthly disclosure"


class UpdateItem(BaseModel):
    id: str
    origin: Literal["news", "unifolio"]
    kind: NewsKind
    official: bool
    headline: str
    code: UpdateCode | None
    facts: dict[str, str | int] | None
    source_label: str
    occurred_on: date
    url: str | None

    @computed_field
    @property
    def link_kind(self) -> Literal["source", "fund_page", "none"]:
        if not self.url:
            return "none"
        if self.url.startswith("/"):
            return "fund_page"
        parsed = urlsplit(self.url)
        return "source" if parsed.scheme in {"http", "https"} and parsed.netloc else "none"


class KindCounts(BaseModel):
    all: int = 0
    manager_change: int = 0
    strategy: int = 0
    portfolio: int = 0
    regulatory: int = 0
    flows: int = 0
    other: int = 0


class FundUpdates(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    kind: FilterKind | None
    kind_counts: KindCounts
    items: list[UpdateItem]


def classify_news_kind(title: str) -> NewsKind:
    text = normalise_title(title)
    for kind, phrases in NEWS_KIND_PHRASES.items():
        if any(_contains_word(text, phrase) for phrase in phrases):
            return kind
    return "other"


def is_official_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        if parsed.scheme.lower() not in {"http", "https"} or not host:
            return False
        parsed.port
        return any(host == allowed or host.endswith("." + allowed) for allowed in OFFICIAL_HOSTS)
    except ValueError:
        return False


def _month_end(month: date) -> date:
    return month.replace(day=monthrange(month.year, month.month)[1])


def _update(code: UpdateCode, day: date, facts: dict[str, str | int], kind: NewsKind, source: str) -> UpdateItem:
    words = dict(facts)
    if "month" in facts:
        words["month"] = f"{_MONTH_NAMES[day.month - 1]} {day.year}"
    subject = ":" + normalise_title(str(facts["name"])) if "name" in facts else ""
    return UpdateItem(id=f"unifolio:{code}:{day.isoformat()}{subject}", origin="unifolio",
                      kind=kind, official=False, headline=UPDATE_TEXT[code].format(**words),
                      code=code, facts=facts, source_label=source, occurred_on=day, url=None)


def _manager_updates(db: Session, scheme: Scheme, today: date) -> list[UpdateItem]:
    def latest_periods(scheme_id: UUID):
        return select(SchemeFundManager.reference_period).where(
            SchemeFundManager.scheme_id == scheme_id, SchemeFundManager.reference_period <= today,
        ).distinct().order_by(SchemeFundManager.reference_period.desc()).limit(2)

    rows = db.query(SchemeFundManager).filter(
        SchemeFundManager.scheme_id == scheme.id, SchemeFundManager.reference_period <= today,
        SchemeFundManager.reference_period.in_(latest_periods(scheme.id)),
    ).order_by(SchemeFundManager.reference_period.desc(), SchemeFundManager.sequence_order,
               SchemeFundManager.id).all()
    if not rows and scheme.family_key:
        variant = db.query(SchemeFundManager.scheme_id, func.max(SchemeFundManager.reference_period).label("period")).join(
            Scheme, Scheme.id == SchemeFundManager.scheme_id,
        ).filter(Scheme.family_key == scheme.family_key, Scheme.is_active.is_(True),
                 SchemeFundManager.reference_period <= today).group_by(SchemeFundManager.scheme_id).order_by(
                     func.max(SchemeFundManager.reference_period).desc(), SchemeFundManager.scheme_id,
                 ).first()
        if variant is not None:
            rows = db.query(SchemeFundManager).filter(
                SchemeFundManager.scheme_id == variant.scheme_id, SchemeFundManager.reference_period <= today,
                SchemeFundManager.reference_period.in_(latest_periods(variant.scheme_id)),
            ).order_by(SchemeFundManager.reference_period.desc(), SchemeFundManager.sequence_order,
                       SchemeFundManager.id).all()
    periods = sorted({row.reference_period for row in rows}, reverse=True)
    if len(periods) < 2:
        return []
    latest, previous = periods[:2]
    current = {normalise_title(r.manager_name): r for r in rows if r.reference_period == latest}
    older = {normalise_title(r.manager_name): r for r in rows if r.reference_period == previous}
    items = []
    for name in sorted(current.keys() - older.keys()):
        row = current[name]
        day = row.managing_since if row.managing_since is not None and previous <= row.managing_since <= latest else latest
        items.append(_update("manager_added", day, {"name": row.manager_name}, "manager_change", _MANAGER_SOURCE))
    for name in sorted(older.keys() - current.keys()):
        items.append(_update("manager_left", latest, {"name": older[name].manager_name}, "manager_change", _MANAGER_SOURCE))
    return items


def _ter_updates(db: Session, scheme_id: UUID, today: date) -> list[UpdateItem]:
    baseline = select(func.max(SchemeTer.reference_period)).where(
        SchemeTer.scheme_id == scheme_id, SchemeTer.reference_period <= today - timedelta(days=365),
    ).scalar_subquery()
    first = select(func.min(SchemeTer.reference_period)).where(SchemeTer.scheme_id == scheme_id).scalar_subquery()
    rows = db.query(SchemeTer).filter(SchemeTer.scheme_id == scheme_id, SchemeTer.reference_period <= today,
        SchemeTer.reference_period >= func.coalesce(baseline, first)).order_by(
        SchemeTer.reference_period,
    ).all()
    items = []
    for earlier, later in zip(rows, rows[1:]):
        a, b = earlier.ter_value, later.ter_value
        if a is None or b is None or a == b:
            continue
        code = "ter_up" if b > a else "ter_down"
        items.append(_update(code, later.reference_period, {"from": plain(a, 2), "to": plain(b, 2)},
                             "regulatory", _TER_SOURCE))
    return items


def fund_updates(
    db: Session, scheme_id: UUID, kind: str | None = None, *, now: datetime | None = None,
) -> FundUpdates | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    today = now.date()
    cutoff = today - timedelta(days=365)
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    # SQLite returns naive timestamps; stored timestamps use UTC.
    start = datetime.combine(cutoff, datetime.min.time(), IST).astimezone(timezone.utc)
    end = datetime.combine(today + timedelta(days=1), datetime.min.time(), IST).astimezone(timezone.utc)
    items: list[UpdateItem] = []
    for row in db.query(FundNewsItem).filter(FundNewsItem.family_key == fund_key(scheme),
                                            FundNewsItem.published_at >= start, FundNewsItem.published_at < end):
        item_kind = classify_news_kind(row.title)
        official = is_official_url(row.url)
        if official and item_kind == "other":
            item_kind = "regulatory"
        published = row.published_at if row.published_at.tzinfo is not None else row.published_at.replace(tzinfo=timezone.utc)
        items.append(UpdateItem(id=str(row.id), origin="news", kind=item_kind, official=official,
                                headline=row.title, code=None, facts=None, source_label=row.source,
                                occurred_on=published.astimezone(IST).date(), url=row.url))
    items.extend(_manager_updates(db, scheme, today))
    items.extend(_ter_updates(db, scheme_id, today))
    held = sorted((ref for ref in months_available(db, scheme_id) if cutoff <= _month_end(ref.month) <= today),
                  key=lambda ref: ref.month, reverse=True)
    for ref in held[:12]:
        items.append(_update("month_published", _month_end(ref.month), {"month": ref.month.isoformat()},
                             "portfolio", _HOLDINGS_SOURCE))
    for ref in held[:PORTFOLIO_MOVE_MONTHS]:
        changes = holdings_changes(db, scheme_id, ref.month, now=now)
        if changes.status == "unavailable":
            continue
        counts = changes.model_dump(mode="json")["counts"]
        new, exited = counts["new"], counts["exited"]
        if new is None or exited is None or new + exited < PORTFOLIO_MOVE_MIN_NAMES:
            continue
        items.append(_update("portfolio_move", _month_end(ref.month),
                             {"month": ref.month.isoformat(), "new": new, "exited": exited}, "portfolio", _HOLDINGS_SOURCE))
    for item in items:
        if item.origin == "unifolio" and item.source_label:
            item.url = f"/explore/funds/{scheme_id}?tab=portfolio"
    items = [item for item in items if cutoff <= item.occurred_on <= today]
    if not items:
        return Unavailable(reason="no_updates")
    counts = KindCounts(all=len(items), **{key: sum(i.kind == key for i in items)
                                         for key in KindCounts.model_fields if key != "all"})
    items.sort(key=lambda item: (-item.occurred_on.toordinal(), item.origin, item.id))
    return FundUpdates(scheme_id=scheme_id, as_of=today, computed_at=now, kind=kind, kind_counts=counts,
                       items=[item for item in items if kind is None or item.kind == kind][:MAX_ITEMS])
