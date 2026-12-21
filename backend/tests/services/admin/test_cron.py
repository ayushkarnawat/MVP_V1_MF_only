from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.services.admin.cron import CronEntry, describe, drift, fires_between, next_fire, parse_crontab


IST = ZoneInfo("Asia/Kolkata")


def test_manual_jobs_have_no_schedule_or_crontab_drift():
    now = datetime(2026, 12, 1)
    assert fires_between("@manual", now, now) == []
    assert next_fire("@manual", now) is None
    assert describe("@manual") == "By hand"
    assert drift([SimpleNamespace(name="manual", schedule="@manual", recorded=True)], []).missing_in_crontab == []


@pytest.mark.parametrize("schedule,start,end,count", [
    ("0 6 10 * *", "2026-11-01", "2026-12-01", 1),
    ("15 7,10,13,16,19,22 * * *", "2026-11-30", "2026-12-01", 6),
    ("45 5 1-20 * *", "2026-11-01", "2026-12-01", 20),
    ("0 6 1 1,4,7,10 *", "2026-10-01", "2026-10-02", 1),
    ("30 4 * * 0", "2026-11-23", "2026-12-01", 1),
    ("*/15 * * * *", "2026-11-30", "2026-12-01", 96),
    ("0-30/10 6 * * *", "2026-11-30", "2026-12-01", 4),
    ("0 6 1 * 0", "2026-11-01", "2026-11-03", 1),
])
def test_fires_between(schedule, start, end, count):
    result = fires_between(schedule, datetime.fromisoformat(start), datetime.fromisoformat(end))
    assert len(result) == count
    assert all(row.tzinfo == IST for row in result)


def test_boundaries_timezone_and_sunday_alias():
    start = datetime.fromisoformat("2026-11-29T00:00:00+00:00")
    end = datetime.fromisoformat("2026-11-29T01:00:00+00:00")
    assert fires_between("30 5 * * 7", start, end) == [start.astimezone(IST)]
    assert fires_between("30 6 * * 0", start, end) == []
    assert next_fire("30 5 * * 7", start).isoformat() == "2026-12-06T05:30:00+05:30"


@pytest.mark.parametrize("schedule", ["* * * *", "60 * * * *", "*/0 * * * *", "5-1 * * * *", "0 0 0 * *", "0 0 * 13 *"])
def test_invalid_schedule_is_refused(schedule):
    with pytest.raises(ValueError):
        next_fire(schedule, datetime(2026, 12, 1))


@pytest.mark.parametrize("schedule,expected", [("0 6 * * *", "06:00"), ("45 5 1-20 * *", "05:45, days 1–20"), ("0 6 10 * *", "10th, 06:00")])
def test_describe_matches_jobs_screen(schedule, expected):
    assert describe(schedule) == expected


def test_parse_expands_variables_and_ignores_nonrecorded_monitors():
    entries = parse_crontab('CRON_TZ=Asia/Kolkata\nRUN=/opt/run-job.sh\nBACKUP=/opt/backup.sh\n# comment\n0 6 * * * $RUN nav-daily scripts/nav.py --held-only >> /tmp/log 2>&1\n0 1 * * * ${BACKUP}\n0 9 * * * /opt/check-disk.sh\n')
    assert [(row.name, row.schedule, row.argv) for row in entries] == [
        ("nav-daily", "0 6 * * *", ("scripts/nav.py", "--held-only")), ("backup", "0 1 * * *", ("/opt/backup.sh",))]


def test_drift_reports_missing_extra_and_changed():
    registry = [SimpleNamespace(name="missing", schedule="0 6 * * *", recorded=True),
                SimpleNamespace(name="changed", schedule="0 6 * * *", recorded=True)]
    report = drift(registry, [CronEntry("extra", "0 1 * * *", ()), CronEntry("changed", "0 7 * * *", ())])
    assert report.missing_in_crontab == ["missing"]
    assert report.extra_in_crontab == ["extra"]
    assert report.schedule_differs == [("changed", "0 6 * * *", "0 7 * * *")]
