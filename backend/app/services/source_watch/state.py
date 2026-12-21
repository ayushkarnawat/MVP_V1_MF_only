from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.source_checks import SourceCheck
from app.services.source_watch.check import ProbeResult, diff
from app.services.source_watch.registry import REGISTRY, SourceEntry, fingerprint


@dataclass(frozen=True)
class ChangeLine:
    source_name: str
    reason: str
    used_by: str
    users_sent_here: bool
    host: str
    since: date | None = None


@dataclass(frozen=True)
class CheckOutcome:
    new_changes: list[ChangeLine]
    resolved: list[ChangeLine]
    reminders: list[ChangeLine]
    unchanged: int
    # fix2-alerts (9 Dec 2026): a known block that now answers normally (good news, once).
    unblocked: list[ChangeLine] = field(default_factory=list)
    # Problems cleared because the registry was corrected: one summary line, not one each.
    registry_resolved: list[ChangeLine] = field(default_factory=list)
    # Sources answering with their known, accepted block: counted in the footer only.
    known_blocked: list[str] = field(default_factory=list)
    # Real problems still open after this run (all entries, not only the ones probed today).
    open_problems: int = 0


def _line(entry: SourceEntry, reason: str, since: datetime | None = None) -> ChangeLine:
    return ChangeLine(entry.name, reason, entry.used_by, entry.users_sent_here, entry.expected_host,
                      since.astimezone(ZoneInfo("Asia/Kolkata")).date() if since else None)


def _acknowledged(db: Session) -> dict[str, object]:
    # An Admin "Mark as known" for the exact current incident takes it out of the Monday reminder.
    # The admin module owns the incident shape, so it is imported here rather than copied.
    from app.models.admin import AdminAuditLog

    known: dict[str, object] = {}
    for log in db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "sources.acknowledge").order_by(AdminAuditLog.id.desc())):
        known.setdefault(log.target, log.after)
    return known


def apply_results(db: Session, results: Mapping[str, ProbeResult], *, now: datetime,
                  entries: Iterable[SourceEntry] = REGISTRY) -> CheckOutcome:
    """State machine per source: ok, changed (a real problem) or blocked (its known block).

    E-mail rules (fix2-alerts): a problem is e-mailed when it first appears or its reason changes;
    an open real problem is repeated only in the Monday reminder; a known block is never e-mailed
    while it gives its usual answer, but a different failure is a new problem and a normal answer
    is e-mailed once as good news.
    """
    from app.services.admin.sources_admin import _incident

    entries = tuple(entries)
    rows = {row.source_name: row for row in db.scalars(select(SourceCheck).where(SourceCheck.source_name.in_([entry.name for entry in entries])))}
    local = now.astimezone(ZoneInfo("Asia/Kolkata"))
    monday = local.weekday() == 0
    acknowledged = _acknowledged(db) if monday else {}
    new_changes: list[ChangeLine] = []
    resolved: list[ChangeLine] = []
    reminders: list[ChangeLine] = []
    unblocked: list[ChangeLine] = []
    registry_resolved: list[ChangeLine] = []
    known_blocked: list[str] = []
    unchanged = open_problems = 0
    for entry in entries:
        row = rows.get(entry.name)
        result = results.get(entry.name)
        if result is None and row is None:
            continue
        notify = False
        rebaseline = False
        if result is not None:
            current_fingerprint = fingerprint(entry)
            if row is None:
                row = SourceCheck(source_name=entry.name, state="ok", failures_in_a_row=0, registry_fingerprint=current_fingerprint)
                db.add(row)
            rebaseline = row.registry_fingerprint != current_fingerprint
            previous_state, previous_reason = row.state, row.reason
            row.registry_fingerprint = current_fingerprint
            row.last_checked_at = now
            row.last_status, row.last_host = result.status, result.host
            row.last_kind = result.kind.value if result.kind else None
            reason = diff(entry, result)
            row.failures_in_a_row = row.failures_in_a_row + 1 if reason == "unreachable" else 0
            if reason == "unreachable" and row.failures_in_a_row == 1:
                if row.first_seen_at is None:
                    row.first_seen_at = now
                # One unconfirmed network blip neither alerts nor resolves an issue.
                reason = previous_reason if previous_state in ("changed", "blocked") else None
            if reason is None:
                if previous_state == "changed":
                    (registry_resolved if rebaseline else resolved).append(_line(entry, previous_reason or "resolved"))
                    notify = True
                elif previous_state == "blocked":
                    unblocked.append(_line(entry, previous_reason or "blocked"))
                    notify = True
                row.state, row.reason = "ok", None
                if not result.error:
                    row.last_ok_at, row.first_seen_at = now, None
                    unchanged += int(previous_state == "ok")
            elif reason in entry.block_reasons:
                if previous_state == "changed":
                    # It was failing some other way and is back to its accepted block: say so once.
                    (registry_resolved if rebaseline else resolved).append(_line(entry, previous_reason or "resolved"))
                    notify = True
                if previous_state != "blocked" or row.first_seen_at is None:
                    row.first_seen_at = now
                row.state, row.reason = "blocked", reason
                known_blocked.append(entry.name)
            else:
                if previous_state == "blocked" or row.first_seen_at is None:
                    row.first_seen_at = now
                row.state, row.reason = "changed", reason
                if not rebaseline and (previous_state != "changed" or previous_reason != reason):
                    new_changes.append(_line(entry, reason, row.first_seen_at))
                    notify = True
        elif row.state == "blocked":
            known_blocked.append(entry.name)
        if monday and (notify or rebaseline):
            row.reminder_sent_on = local.date()
        # A row judged against an older registry entry (a weekly source not re-probed since the
        # registry was corrected) is not a current problem: it waits for its next probe.
        current = row.state == "changed" and row.registry_fingerprint == fingerprint(entry)
        if (monday and current and not notify and not rebaseline and row.reminder_sent_on != local.date()
                and acknowledged.get(entry.name) != _incident(row)):
            reminders.append(_line(entry, row.reason or "changed", row.first_seen_at))
            row.reminder_sent_on = local.date()
        if current:
            open_problems += 1
    db.flush()
    return CheckOutcome(new_changes, resolved, reminders, unchanged, unblocked, registry_resolved, known_blocked, open_problems)
