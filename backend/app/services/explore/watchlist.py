"""Account watchlists and public fund-change alerts; callers own commits."""
import hashlib
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.enums import SchemePlanType
from app.models.journal import PortfolioEvent
from app.models.reference import NavHistory, Scheme
from app.models.user import User, UserWatchlist
from app.services.analytics.risk_metrics import years_ago
from app.services.explore.held import _held_members, held_scheme_ids, resolve_scope
from app.services.fund_page.returns import _return_pct
from app.services.fund_page.summary import _latest_cached_on_or_before, _latest_ter_for_scheme
from app.services.notifications.service import notify

# Only public, fund-level changes. "xray_big_change" is excluded on purpose: it is generated from one
# household's holdings, so showing it to a watcher would reveal that someone holds the fund. The cost
# and exit-load kinds join when their producers exist (X2-12b); the proper long-term source for all of
# these is a public reference table, not the journal.
_CHANGE_LINES = {
    "manager_changed": "Fund manager changed.",
    "month_published": "A new fund month was published.",
}


class WatchlistItem(BaseModel):
    scheme_id: UUID
    added_at: datetime
    alerts: bool

    @field_validator("added_at")
    @classmethod
    def utc_added_at(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class WatchlistRow(WatchlistItem):
    held: bool = False
    name: str
    amc_name: str
    category: str | None = None
    plan: SchemePlanType | None = None
    nav: Decimal | None = None
    nav_date: date | None = None
    return_1y_pct: Decimal | None = None
    return_3y_pct: Decimal | None = None
    cost: Decimal | None = None
    what_changed: list[str] = Field(default_factory=list)
    data_flags: list[str] = Field(default_factory=list)


class WatchlistResult(BaseModel):
    as_of: date
    computed_at: datetime
    rows: list[WatchlistRow] = Field(default_factory=list)


def put_watchlist(db: Session, user_id: UUID, scheme_id: UUID, *, alerts: bool | None, now: datetime) -> WatchlistItem:
    now = now.replace(tzinfo=timezone.utc) if now.tzinfo is None else now.astimezone(timezone.utc)
    if db.get(Scheme, scheme_id) is None:
        raise HTTPException(404, "Scheme not found.")
    # A single upsert also handles concurrent stars without a uniqueness error.
    if db.get_bind().dialect.name == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    statement = insert(UserWatchlist).values(user_id=user_id, scheme_id=scheme_id, added_at=now, alerts=bool(alerts))
    # alerts=None means "not said": a repeat star must not switch an existing row's alerts off.
    if alerts is None:
        db.execute(statement.on_conflict_do_nothing(index_elements=["user_id", "scheme_id"]))
    else:
        db.execute(statement.on_conflict_do_update(index_elements=["user_id", "scheme_id"], set_={"alerts": alerts}))
    row = db.get(UserWatchlist, (user_id, scheme_id), populate_existing=True)
    return WatchlistItem(scheme_id=row.scheme_id, added_at=row.added_at, alerts=row.alerts)


def delete_watchlist(db: Session, user_id: UUID, scheme_id: UUID) -> None:
    deleted = db.execute(delete(UserWatchlist).where(
        UserWatchlist.user_id == user_id, UserWatchlist.scheme_id == scheme_id,
    ).returning(UserWatchlist.scheme_id)).scalar_one_or_none()
    if deleted is None:
        raise HTTPException(404, "Watchlist entry not found.")


def get_watchlist(db: Session, user_id: UUID, *, now: datetime, scope: str = "family") -> WatchlistResult:
    member = resolve_scope(db, user_id, scope)
    if member is None:
        held = held_scheme_ids(db, user_id)
    else:
        members = _held_members(user_id).subquery()
        held = frozenset(db.scalars(select(members.c.scheme_id).where(members.c.member_id == member.id)))
    today = now.date()
    entries = db.execute(select(UserWatchlist, Scheme).join(Scheme, Scheme.id == UserWatchlist.scheme_id)
                         .where(UserWatchlist.user_id == user_id)
                         .order_by(UserWatchlist.added_at.desc(), UserWatchlist.scheme_id)).all()
    ids = {str(scheme.id) for _, scheme in entries}
    # Only public fund changes can cross account boundaries. Never return an
    # event's user, member, facts or account-specific portfolio wording.
    changes: dict[str, list[str]] = {}
    if ids:
        events = db.execute(select(PortfolioEvent.subject, PortfolioEvent.kind).where(
            PortfolioEvent.subject.in_(ids), PortfolioEvent.kind.in_(_CHANGE_LINES), PortfolioEvent.from_history.is_(False),
            PortfolioEvent.occurred_on >= today.replace(day=1), PortfolioEvent.occurred_on <= today,
        ).order_by(PortfolioEvent.occurred_on.desc(), PortfolioEvent.id)).all()
        for subject, kind in events:
            lines = changes.setdefault(subject, [])
            if _CHANGE_LINES[kind] not in lines:
                lines.append(_CHANGE_LINES[kind])
    rows = []
    for entry, scheme in entries:
        latest = _latest_cached_on_or_before(db, scheme.id, today)
        first = db.scalar(select(NavHistory.date).where(NavHistory.scheme_id == scheme.id,
                          NavHistory.date <= today).order_by(NavHistory.date).limit(1))
        returns: dict[int, Decimal | None] = {1: None, 3: None}
        if latest is not None and first is not None:
            for years in returns:
                start = years_ago(latest.date, years)
                if first <= start:
                    base = _latest_cached_on_or_before(db, scheme.id, start)
                    value = _return_pct((base.date, base.nav), (latest.date, latest.nav), annualised=years > 1) if base else None
                    returns[years] = Decimal(value) if value is not None else None
        ter = _latest_ter_for_scheme(db, scheme.id)
        rows.append(WatchlistRow(scheme_id=scheme.id, held=scheme.id in held, name=scheme.name, amc_name=scheme.amc_name,
            category=scheme.sebi_category, plan=scheme.plan_type, added_at=entry.added_at, alerts=entry.alerts,
            nav=latest.nav if latest else None, nav_date=latest.date if latest else None,
            return_1y_pct=returns[1], return_3y_pct=returns[3], cost=ter[0] if ter else None,
            what_changed=changes.get(str(scheme.id), []),
            data_flags=["missing_price"] if latest is None else ["stale_price"] if (today - latest.date).days > 3 else []))
    return WatchlistResult(as_of=today, computed_at=now, rows=rows)


def emit_watchlist_alerts(db: Session, event: PortfolioEvent) -> int:
    if event.kind != "manager_changed" or event.from_history:
        return 0
    try:
        scheme_id = UUID(event.subject)
    except ValueError:
        return 0
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        return 0
    # Journal generates the same reference change for multiple households.
    # Deduplicate by public change, rather than the account-owned event ID.
    signature = hashlib.sha256(str(event.facts.get("managers", "")).encode()).hexdigest()
    dedupe_key = f"watchlist:manager:{scheme_id}:{event.occurred_on}:{signature}"
    watchers = db.scalars(select(UserWatchlist).join(User, User.id == UserWatchlist.user_id).where(
        UserWatchlist.scheme_id == scheme_id, UserWatchlist.alerts.is_(True), User.pending_deletion.is_(False),
    )).all()
    emitted = 0
    for watcher in watchers:
        # occurred_on is an IST date; added_at is stored in UTC, so compare in IST.
        if event.occurred_on < (watcher.added_at if watcher.added_at.tzinfo else watcher.added_at.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo("Asia/Kolkata")).date():
            continue
        notification = notify(db, account_id=watcher.user_id, kind="watchlist_manager_change",
            facts={"scheme_id": str(scheme_id), "fund": scheme.name, "link": f"/explore/funds/{scheme_id}"},
            dedupe_key=dedupe_key, now=event.created_at)
        emitted += notification is not None
    # TODO(X2-12b): producers for cost, exit-load, big portfolio change and fund month published.
    return emitted
