"""Know when a part of the app is quietly broken.

A guard that skips a failing tile keeps the page working for the user, but hides the problem from us. Every such
guard also calls `record_degraded`. A job turns the rows into one email to the alert recipients, and Admin Today shows
them. Nothing here may ever break the request that called it, and no personal data is stored."""
from __future__ import annotations

import logging
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import time

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.admin import AdminUser
from app.models.degraded import DegradedPart

logger = logging.getLogger(__name__)

DETAIL_LIMIT = 300
OPEN_WINDOW = timedelta(days=3)   # a part not seen for this long is treated as fixed
REMIND_AFTER = timedelta(hours=24)  # still failing: remind once a day
BURST_COUNT = 20                  # this many new failures since the last email ...
BURST_AFTER = timedelta(hours=1)  # ... and at least this long since it: email now, once an hour at most
BOOKKEEPING_FEATURE = "Server browser"
_FAILURES = DegradedPart.feature != BOOKKEEPING_FEATURE


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


_THROTTLE_SECONDS = 600
_last_written: dict[tuple[str, str, str], float] = {}  # per worker: a hot page must not write on every view


def record_degraded(feature: str, kind: str, scope_key: str = "", detail: str = "") -> None:
    """Record one quiet failure. Uses its own session and swallows every error, so a guard can call it freely.

    A failure repeated within ten minutes by the same worker is dropped: it is the same problem, and a page view
    must not cost a database write."""
    key = (feature, kind, scope_key)
    now = time.monotonic()
    if now - _last_written.get(key, -_THROTTLE_SECONDS) < _THROTTLE_SECONDS:
        return
    _last_written[key] = now
    try:
        with SessionLocal() as db:
            _upsert(db, feature, kind, scope_key, detail)
    except Exception as exc:  # noqa: BLE001 - recording must never turn a skipped tile into a failed request
        logger.warning("DEGRADED_RECORD_FAILED feature=%s kind=%s error=%s", feature, kind, type(exc).__name__)


def _upsert(db: Session, feature: str, kind: str, scope_key: str, detail: str) -> None:
    now = datetime.now(timezone.utc)
    detail = (detail or "")[:DETAIL_LIMIT]
    for _ in range(2):  # the second pass covers two workers inserting the same new row at once
        row = db.scalar(select(DegradedPart).where(
            DegradedPart.feature == feature, DegradedPart.kind == kind, DegradedPart.scope_key == scope_key))
        if row is not None:
            # One atomic update, so two workers never lose each other's increment.
            db.execute(update(DegradedPart).where(DegradedPart.id == row.id).values(
                count=DegradedPart.count + 1, last_seen=now, last_detail=detail))
            db.commit()
            return
        try:
            db.add(DegradedPart(feature=feature, kind=kind, scope_key=scope_key, count=1, first_seen=now,
                                last_seen=now, last_detail=detail))
            db.commit()
            return
        except IntegrityError:
            db.rollback()


@dataclass(frozen=True)
class DegradedGroup:
    feature: str
    kind: str
    scopes: int
    count: int
    first_seen: datetime
    last_seen: datetime
    samples: tuple[str, ...]
    detail: str
    houses: tuple[tuple[str, str, datetime], ...] = ()


def open_groups(db: Session, now: datetime) -> list[DegradedGroup]:
    rows = db.scalars(select(DegradedPart).where(_FAILURES, DegradedPart.last_seen >= now - OPEN_WINDOW)
                      .order_by(DegradedPart.feature, DegradedPart.kind, DegradedPart.scope_key)).all()
    return _group(rows)


def _group(rows: list[DegradedPart]) -> list[DegradedGroup]:
    grouped: dict[tuple[str, str], list[DegradedPart]] = defaultdict(list)
    for row in rows:
        grouped[(row.feature, row.kind)].append(row)
    result = []
    for (feature, kind), items in sorted(grouped.items()):
        newest = max(items, key=lambda row: _utc(row.last_seen))
        samples = tuple(row.scope_key for row in items if row.scope_key)
        result.append(DegradedGroup(
            feature=feature, kind=kind, scopes=len(items), count=sum(row.count for row in items),
            first_seen=min(_utc(row.first_seen) for row in items), last_seen=_utc(newest.last_seen),
            samples=samples if feature in {"AMC holdings", "AMC factsheets"} else samples[:3], detail=newest.last_detail,
            houses=tuple((row.scope_key, row.last_detail, _utc(row.last_seen)) for row in items)
            if feature in {"AMC holdings", "AMC factsheets"} else ()))
    return result


def due_for_email(db: Session, now: datetime) -> list[DegradedPart]:
    """Rows to put in this run's single email: new, still failing after a day, or in a burst."""
    due = []
    for row in db.scalars(select(DegradedPart).where(_FAILURES, DegradedPart.last_seen >= now - OPEN_WINDOW)):
        if row.last_emailed_at is None:
            due.append(row)
            continue
        since = now - _utc(row.last_emailed_at)
        if _utc(row.last_seen) > _utc(row.last_emailed_at) and since >= REMIND_AFTER:
            due.append(row)
        elif (row.count - row.count_at_email >= BURST_COUNT and since >= BURST_AFTER
              and _utc(row.first_seen) >= now - REMIND_AFTER):  # a burst is a new problem, not a long-standing one
            due.append(row)
    return due


def owner_emails(db: Session) -> str:
    return ",".join(db.scalars(select(AdminUser.email).where(
        AdminUser.role == "owner", AdminUser.status == "active").order_by(AdminUser.email)))


def build_email(groups: list[DegradedGroup], now: datetime) -> tuple[str, str]:
    amc_lines: dict[str, dict[str, tuple[str, datetime]]] = defaultdict(dict)
    for group in groups:
        if group.feature not in {"AMC holdings", "AMC factsheets"}:
            continue
        from app.services.analytics.house_alerts import PLAIN
        houses = group.houses or tuple((house, group.detail, group.last_seen) for house in group.samples)
        for house, detail, seen in houses:
            previous = amc_lines[group.feature].get(house)
            if previous is None or seen >= previous[1]:
                users = re.search(r"; held by \d+ of our users", detail)
                plain = PLAIN.get(group.kind, detail)
                amc_lines[group.feature][house] = (plain + (users[0] if users and group.kind in PLAIN else ""), seen)

    def held_count(detail: str) -> int:
        match = re.search(r"held by (\d+) of our users", detail)
        return int(match[1]) if match else 0

    emitted: set[str] = set()
    def line(group: DegradedGroup) -> str:
        if group.feature in amc_lines:
            if group.feature in emitted:
                return ""
            emitted.add(group.feature)
            houses = amc_lines[group.feature]
            return f"- {group.feature}:\n" + "\n".join(
                f"{house}: {detail}" for house, (detail, _) in sorted(
                    houses.items(), key=lambda item: (-held_count(item[1][0]), item[0])))
        where = f" (for example {', '.join(group.samples)})" if group.samples else ""
        return (f"- {group.feature}: {group.kind}. {group.scopes} place{'s' if group.scopes != 1 else ''}, "
                f"{group.count} time{'s' if group.count != 1 else ''}, first {group.first_seen:%d %b %Y}, "
                f"last {group.last_seen:%d %b %H:%M} UTC{where}. Last detail: {group.detail or 'none'}")
    subject = (f"Unifolio: {groups[0].feature} is quietly failing" if len(groups) == 1
               else f"Unifolio: {len(groups)} parts are quietly failing")
    body = ("These parts of the app were skipped or caught an error, so the page still worked for the user:\n\n"
            + "\n".join(filter(None, (line(group) for group in groups)))
            + "\n\nThey are also listed on Admin, Today. Each is emailed once, then once a day while it keeps "
              "failing, and once an hour at most during a burst. A part not seen for 3 days counts as fixed.")
    return subject, body


def send_digest(db: Session, now: datetime) -> int:
    """One email for everything due. Returns how many rows it covered (0: nothing sent)."""
    due = due_for_email(db, now)
    if not due:
        return 0
    from app.services.admin.recipients import alert_recipients
    recipient = ",".join(alert_recipients(db))
    if not recipient:
        return 0
    from app.services.auth.email_provider import get_email_provider
    subject, body = build_email(_group(due), now)
    get_email_provider().send_email(to=recipient, subject=subject, body=body)
    for row in due:
        row.last_emailed_at = now
        row.count_at_email = row.count
    db.commit()
    return len(due)


def contribution(db: Session, now: datetime):
    """Admin Today: one tile and one line per failing part."""
    from app.services.admin import today as view
    from app.services.admin.today_modules import _line

    groups = open_groups(db, now)
    lines = [_line("Degraded part", f"{g.feature}: {g.kind} ({g.scopes} place{'s' if g.scopes != 1 else ''}, "
                   f"last {g.last_seen:%d %b})", "jobs", "neg" if g.scopes >= 10 else "warn") for g in groups[:8]]
    tile = view.TodayTile(key="degraded", label="Quietly failing parts", value=str(len(groups)),
                          tone="warn" if groups else "pos", note="Seen in the last 3 days")
    return view.TodayContribution(tile, lines, [])


def register_provider() -> None:
    from app.services.admin import today as view
    if "degraded" not in view._PROVIDERS:
        view.register_today_provider("degraded", 95, contribution)
