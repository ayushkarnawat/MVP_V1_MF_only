"""The source-check e-mail (fix2-alerts, 9 Dec 2026).

Before this change every open problem was a seven-line block, and the Monday reminder repeated all
of them, known fund-house firewall blocks included (41 blocks on 7 Dec 2026). Now: one plain line
per source, only for what is new, fixed or no longer blocked; the Monday reminder lists real open
problems only; known blocks are a single footer count. A quiet day sends nothing.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.source_watch.state import ChangeLine, CheckOutcome

_NEXT_CHECK = "Next check: tomorrow 03:00 IST."  # crontab.leapswitch: 0 3 * * * (CRON_TZ=Asia/Kolkata)
_STATUS_WORDS = {
    400: "bad request", 401: "refused (login required)", 403: "refused (access denied)", 404: "not found",
    405: "refused (wrong request type)", 406: "refused (not acceptable)", 410: "gone", 429: "too many requests",
}
_CHECK_ADDRESS = "open the page in a browser; if it moved, update the address in the code and the source registry"


def describe(reason: str) -> tuple[str, str]:
    """(what changed, what to do) in plain words for a diff reason."""
    kind, _, detail = reason.partition(":")
    if reason == "unreachable":
        return "did not answer two checks in a row", "if it is still down tomorrow, check the site from a laptop"
    if kind == "moved_to":
        return f"now sends visitors to another address ({detail})", _CHECK_ADDRESS
    if kind == "kind_changed":
        label = detail.upper() if detail in {"pdf", "csv", "json", "html", "zip"} else detail
        return f"now returns a different kind of file ({label})", "check the job that reads it still works, then correct the registry"
    if kind == "keys_missing":
        return f"its data no longer has the fields we read ({detail.replace(',', ', ')})", "the reading code needs updating; check the job that uses it"
    if reason.startswith("status_"):
        code = int(reason.removeprefix("status_")) if reason.removeprefix("status_").isdigit() else None
        if code is not None and 300 <= code < 400:
            return f"now answers with a redirect (HTTP {code})", _CHECK_ADDRESS
        if code is not None and code >= 500:
            return f"answers with a server error (HTTP {code})", "usually the site's own fault; if it lasts a week, check from a laptop"
        words = _STATUS_WORDS.get(code, "an unexpected answer")
        return f"answers {words} (HTTP {code})", _CHECK_ADDRESS if code in (404, 410) else "check the site from a laptop; if only the server is refused, record it as a known block"
    return reason, _CHECK_ADDRESS


def _source(line: ChangeLine, middle: str) -> str:
    users = " Users are sent here." if line.users_sent_here else ""
    return f"- {line.source_name} ({line.host}): {middle} Used by: {line.used_by}.{users}"


def _problem(line: ChangeLine, *, since: bool = False) -> str:
    what, todo = describe(line.reason)
    opened = f" (since {line.since.day} {line.since:%b})" if since and line.since else ""
    return _source(line, f"{what}{opened}. What to do: {todo}.")


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" + ("" if count == 1 else "s")


def build_email(outcome: CheckOutcome, *, now: datetime) -> tuple[str, str] | None:
    fixed = outcome.resolved + outcome.registry_resolved
    if not (outcome.new_changes or fixed or outcome.unblocked or outcome.reminders):
        return None
    local = now.astimezone(ZoneInfo("Asia/Kolkata"))
    day = f"{local.day} {local:%b %Y}"
    still_open = outcome.open_problems - len(outcome.new_changes)
    parts = []
    if outcome.new_changes:
        parts.append(_plural(len(outcome.new_changes), "new problem"))
    if fixed:
        parts.append(f"{len(fixed)} fixed")
    if outcome.unblocked:
        parts.append(_plural(len(outcome.unblocked), "block") + " lifted")
    if outcome.new_changes:
        subject = ", ".join(parts)
    elif outcome.reminders and not (fixed or outcome.unblocked):
        subject = f"weekly reminder, {_plural(outcome.open_problems, 'open problem')}"
    elif outcome.open_problems:
        subject = ", ".join(parts) + f", {outcome.open_problems} still open"
    else:
        subject = "all clear, " + ", ".join(parts)
    subject = f"Source check: {subject} ({day})"

    lines: list[str] = []
    if outcome.new_changes:
        lines.append("New problems:")
        lines += [_problem(line) for line in outcome.new_changes]
        lines.append("")
    if outcome.resolved:
        lines.append("Fixed:")
        lines += [_source(line, "answers normally again. Nothing to do.") for line in outcome.resolved]
        lines.append("")
    if outcome.registry_resolved:
        lines.append("Fixed by the registry update:")
        names = ", ".join(line.source_name for line in outcome.registry_resolved)
        lines.append(f"- {_plural(len(outcome.registry_resolved), 'source')} now match their corrected registry entry: {names}. Nothing to do.")
        lines.append("")
    if outcome.unblocked:
        lines.append("Block lifted:")
        lines += [_source(line, "was a known block and now answers the server normally. What to do: try the automatic download again; the hand import may no longer be needed.") for line in outcome.unblocked]
        lines.append("")
    if outcome.reminders:
        lines.append("Still open (weekly reminder):")
        lines += [_problem(line, since=True) for line in outcome.reminders]
        lines.append("")
    if outcome.open_problems == 0:
        lines.append("All clear: no other open problems.")
    elif still_open > 0 and not outcome.reminders:
        lines.append(f"{_plural(still_open, 'other problem')} still open (listed on Mondays and in Admin > Sources).")
    if outcome.known_blocked:
        lines.append(f"{_plural(len(outcome.known_blocked), 'source')} with a known block, re-tested quietly (Admin > Sources).")
    lines.append(_NEXT_CHECK)
    return subject, "\n".join(lines)
