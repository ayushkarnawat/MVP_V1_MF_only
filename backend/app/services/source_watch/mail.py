from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.source_watch.state import CheckOutcome


def build_email(outcome: CheckOutcome, *, now: datetime) -> tuple[str, str] | None:
    count = len(outcome.new_changes) + len(outcome.resolved) + len(outcome.reminders)
    if not count:
        return None
    local = now.astimezone(ZoneInfo("Asia/Kolkata"))
    subject = f"ATTENTION: {count} outside sources changed (source check, {local.day} {local:%b %Y})"
    lines = []
    number = 0
    for status, changes in (("Changed", outcome.new_changes), ("Resolved", outcome.resolved), ("Monday reminder", outcome.reminders)):
        for change in changes:
            number += 1
            action = "None. The source matches its registry expectation again." if status == "Resolved" else "Check the source address and format. Verify the change before updating the registry."
            lines.extend((
                f"{number}. {change.source_name} ({change.host})",
                f"Status: {status}", f"Reason: {change.reason}",
                f"Used by: {change.used_by}",
                f"Users sent here: {'yes' if change.users_sent_here else 'no'}",
                f"What to do: {action}", "",
            ))
    lines.append(f"{outcome.unchanged} other sources unchanged. Next check: tomorrow 05:15 IST.")
    return subject, "\n".join(lines)
