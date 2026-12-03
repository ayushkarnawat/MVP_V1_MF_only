import re
import shlex
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import PurePosixPath
from string import Template
from zoneinfo import ZoneInfo

from app.models.admin import JobRegistry


IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class CronEntry:
    name: str
    schedule: str
    argv: tuple[str, ...]


@dataclass(frozen=True)
class DriftReport:
    missing_in_crontab: list[str]
    extra_in_crontab: list[str]
    schedule_differs: list[tuple[str, str, str]]


def _field(value: str, minimum: int, maximum: int) -> set[int]:
    result = set()
    for item in value.split(","):
        pieces = item.split("/")
        if len(pieces) > 2:
            raise ValueError("Invalid cron step")
        base = pieces[0]
        step = int(pieces[1]) if len(pieces) == 2 else 1
        if step <= 0:
            raise ValueError("Cron step must be positive")
        if base == "*":
            low, high = minimum, maximum
        elif "-" in base:
            low, high = map(int, base.split("-"))
        else:
            low = int(base)
            high = maximum if len(pieces) == 2 else low
        if not minimum <= low <= high <= maximum:
            raise ValueError("Cron field out of range")
        result.update(range(low, high + 1, step))
    return result


def _parse(schedule: str) -> tuple[list[str], list[set[int]]]:
    fields = schedule.split()
    if len(fields) != 5:
        raise ValueError("Cron schedule needs five fields")
    values = [_field(value, low, high) for value, (low, high) in zip(fields, [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)])]
    values[4] = {value % 7 for value in values[4]}
    return fields, values


def _local(value: datetime) -> datetime:
    return value.replace(tzinfo=IST) if value.tzinfo is None else value.astimezone(IST)


def _matches(day: date, fields: list[str], values: list[set[int]]) -> bool:
    dom = day.day in values[2]
    dow = (day.weekday() + 1) % 7 in values[4]
    day_matches = dom or dow if fields[2] != "*" and fields[4] != "*" else dom and dow
    return day.month in values[3] and day_matches


def fires_between(schedule: str, start: datetime, end: datetime) -> list[datetime]:
    if schedule == "@manual":
        return []
    fields, values = _parse(schedule)
    start, end = _local(start), _local(end)
    result = []
    day = start.date()
    while day <= end.date():
        if _matches(day, fields, values):
            for hour in sorted(values[1]):
                for minute in sorted(values[0]):
                    candidate = datetime.combine(day, time(hour, minute), tzinfo=IST)
                    if start <= candidate < end:
                        result.append(candidate)
        day += timedelta(days=1)
    return result


def next_fire(schedule: str, after: datetime) -> datetime | None:
    if schedule == "@manual":
        return None
    fields, values = _parse(schedule)
    after = _local(after)
    day = after.date()
    for _ in range(366 * 8):
        if _matches(day, fields, values):
            for hour in sorted(values[1]):
                for minute in sorted(values[0]):
                    candidate = datetime.combine(day, time(hour, minute), tzinfo=IST)
                    if candidate > after:
                        return candidate
        day += timedelta(days=1)
    raise ValueError("Cron schedule has no fire time in eight years")


def describe(schedule: str) -> str:
    if schedule == "@manual":
        return "By hand"
    fields, values = _parse(schedule)
    if len(values[0]) != 1 or len(values[1]) != 1 or fields[3:] != ["*", "*"]:
        return " ".join(fields)
    clock = f"{next(iter(values[1])):02d}:{next(iter(values[0])):02d}"
    if fields[2] == "*":
        return clock
    if fields[2].isdigit():
        day = int(fields[2])
        suffix = "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
        return f"{day}{suffix}, {clock}"
    return f"{clock}, days {fields[2].replace('-', '–')}"


def parse_crontab(text: str) -> list[CronEntry]:
    variables: dict[str, str] = {}
    result = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        assignment = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)=(.*)", line)
        if assignment:
            value = shlex.split(assignment[2], comments=True)
            variables[assignment[1]] = value[0] if value else ""
            continue
        parts = line.split(maxsplit=5)
        if len(parts) != 6:
            raise ValueError("Invalid crontab line")
        schedule = " ".join(parts[:5])
        _parse(schedule)
        command = shlex.split(Template(parts[5]).safe_substitute(variables), comments=True)
        command = command[:next((index for index, value in enumerate(command) if re.match(r"\d*[<>]", value)), len(command))]
        if not command:
            continue
        executable = PurePosixPath(command[0]).name
        if executable in {"run-job.sh", "record-wrap.sh"}:
            if len(command) < 3:
                raise ValueError("Recorded cron job needs a name and command")
            result.append(CronEntry(command[1], schedule, tuple(command[2:])))
        elif executable == "backup.sh":
            result.append(CronEntry("backup", schedule, tuple(command)))
    return result


def drift(registry: Sequence[JobRegistry], entries: Sequence[CronEntry]) -> DriftReport:
    expected = {row.name: " ".join(row.schedule.split()) for row in registry if row.recorded and row.schedule != "@manual"}
    actual = {row.name: " ".join(row.schedule.split()) for row in entries}
    return DriftReport(sorted(expected.keys() - actual.keys()), sorted(actual.keys() - expected.keys()),
                       [(name, expected[name], actual[name]) for name in sorted(expected.keys() & actual.keys())
                        if expected[name] != actual[name]])
