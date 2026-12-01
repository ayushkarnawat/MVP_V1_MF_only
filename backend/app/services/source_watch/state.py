from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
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


@dataclass(frozen=True)
class CheckOutcome:
    new_changes: list[ChangeLine]
    resolved: list[ChangeLine]
    reminders: list[ChangeLine]
    unchanged: int


def apply_results(db: Session, results: Mapping[str, ProbeResult], *, now: datetime,
                  entries: Iterable[SourceEntry] = REGISTRY) -> CheckOutcome:
    entries = tuple(entries)
    rows = {row.source_name: row for row in db.scalars(select(SourceCheck).where(SourceCheck.source_name.in_([entry.name for entry in entries])))}
    local = now.astimezone(ZoneInfo("Asia/Kolkata"))
    monday = local.weekday() == 0
    new_changes, resolved, reminders = [], [], []
    unchanged = 0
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
                reason = previous_reason if previous_state == "changed" else None
            if reason is None:
                if previous_state == "changed":
                    resolved.append(ChangeLine(entry.name, previous_reason or "resolved", entry.used_by, entry.users_sent_here, entry.expected_host))
                    notify = True
                row.state, row.reason = "ok", None
                if not result.error:
                    row.last_ok_at, row.first_seen_at = now, None
                    unchanged += int(previous_state == "ok")
            else:
                row.state, row.reason = "changed", reason
                if row.first_seen_at is None:
                    row.first_seen_at = now
                if not rebaseline and (previous_state != "changed" or previous_reason != reason):
                    new_changes.append(ChangeLine(entry.name, reason, entry.used_by, entry.users_sent_here, entry.expected_host))
                    notify = True
        if monday and (notify or rebaseline):
            row.reminder_sent_on = local.date()
        if monday and not notify and not rebaseline and row.state == "changed" and row.reminder_sent_on != local.date():
            reminders.append(ChangeLine(entry.name, row.reason or "changed", entry.used_by, entry.users_sent_here, entry.expected_host))
            row.reminder_sent_on = local.date()
    db.flush()
    return CheckOutcome(new_changes, resolved, reminders, unchanged)
