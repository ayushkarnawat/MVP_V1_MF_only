"""Fix round 2 review (10 Dec 2026): run-job.sh e-mails a successful run only when a log line matches its
ATTENTION_PATTERN. These tests run the real pattern from the script (through `sh` and `grep -E`, exactly as cron
does) against the lines the jobs print, so a renamed token cannot silently start or stop the e-mails."""
import subprocess
import os
from pathlib import Path

import pytest

RUN_JOB = Path(__file__).resolve().parents[3] / "deploy/leapswitch/scripts/run-job.sh"


def _pattern_lines() -> str:
    return "\n".join(line for line in RUN_JOB.read_text().splitlines() if line.startswith("ATTENTION_PATTERN="))


def matches_attention(line: str) -> bool:
    """True when run-job.sh's ATTENTION_PATTERN matches `line` (so a successful run printing it e-mails)."""
    script = _pattern_lines() + '\nprintf "%s\\n" "$1" | grep -q -E "$ATTENTION_PATTERN"\n'
    result = subprocess.run(["sh", "-c", script, "sh", line], capture_output=True, text=True)
    assert result.returncode in (0, 1), result.stderr
    return result.returncode == 0


def test_the_pattern_is_read_from_the_script():
    assert "BENCHMARK_ALERT" in _pattern_lines()
    assert matches_attention("BENCHMARK_ALERT index=nifty_50 reason=fetch_failed")
    assert not matches_attention("BENCHMARK_FETCH_FAILED index=nifty_50 reason=fetch_failed")


# M1: the per-house footer-gap line is a job-record warning only; it must not e-mail every run.
def test_the_per_house_footer_gap_line_does_not_email(caplog):
    line = ("WARNING:app.services.analytics.debt_file_alerts:PORTFOLIO_DISCLOSURE_ALERT amc=HDFC Mutual Fund "
            "reason=debt_footer_gap detail=DEBT_FOOTER_GAP house=HDFC Mutual Fund month=2026-11 share=100 "
            "expected=printed")
    assert not matches_attention(line)


def test_the_real_footer_gap_log_line_does_not_email(db_session, monkeypatch, caplog):
    # The line debt_house_alerts actually logs, not a copy of it.
    import logging
    from tests.services.analytics.test_debt_file_alerts import HOUSE, OCTOBER, _month, _registry, seed
    from app.services.analytics.debt_file_alerts import debt_house_alerts

    _registry(monkeypatch, False)
    _month(db_session, seed(db_session), OCTOBER, footer=False)
    with caplog.at_level(logging.WARNING):
        debt_house_alerts(db_session, HOUSE, OCTOBER)
    gap_lines = [r.getMessage() for r in caplog.records if "debt_footer_gap" in r.getMessage()]
    assert gap_lines
    assert not any(matches_attention(line) for line in gap_lines)


@pytest.mark.parametrize("token", ["DEBT_FOOTER_STOPPED", "DEBT_FOOTER_FIRST_SEEN", "DEBT_FILE_NO_RATING_COLUMN"])
def test_house_level_debt_lines_sent_as_amc_all_do_email(token):
    line = (f"PORTFOLIO_DISCLOSURE_ALERT amc=ALL reason=debt_columns detail={token} house=HDFC Mutual Fund "
            "month=2026-11 share=100 - text")
    assert matches_attention(line)


# Minor: the stock-fundamentals warnings that mean the whole morning's data is degraded.
@pytest.mark.parametrize("line", [
    "STOCK_FUNDAMENTALS_ALERT pb_unavailable_many count=40 of 300 isins=INE000000001",
    "STOCK_FUNDAMENTALS_ALERT bse_file_unusable reason=no_file_in_seven_days",
    "STOCK_FUNDAMENTALS_ALERT bse_file_unusable reason=ValueError",
    "STOCK_FUNDAMENTALS_ALERT bse_file_stale file=2026-12-04 days=6",
])
def test_degraded_stock_fundamentals_lines_email(line):
    assert matches_attention(line)


def test_a_single_stock_line_still_does_not_email():
    assert not matches_attention("STOCK_FUNDAMENTALS_ALERT index_failed index=nifty_50 reason=HTTPError")


@pytest.mark.parametrize("job,minutes,status", [
    ("unknown-job", 90, 0), ("notification-outbox", 3, 0),
    ("notification-outbox", 3, 124), ("notification-outbox", 3, 7),
])
def test_job_timeout_preserves_output_recording_and_exit_code(tmp_path, job, minutes, status):
    calls = tmp_path / "calls"
    recorded = tmp_path / "recorded"
    alerted = tmp_path / "alerted"
    script = '''
docker() {
    printf '%s\\n' "$*" >> "$DOCKER_CALLS"
    case "$*" in
        *'scripts/record_job.py start '*) printf '42\\n' ;;
        *'scripts/record_job.py end '*) cat > "$RECORDED_OUTPUT" ;;
        *'scripts/send_job_failure_alert.py '*) cat > "$ALERTED_OUTPUT" ;;
        *) printf 'job output\\n'; printf 'job error\\n' >&2; return "$JOB_STATUS" ;;
    esac
}
. "$0"
'''
    result = subprocess.run(
        ["sh", "-c", script, RUN_JOB.as_posix(), job, "scripts/example.py", "two words"],
        capture_output=True, text=True,
        env={**os.environ, "DOCKER_CALLS": calls.as_posix(), "RECORDED_OUTPUT": recorded.as_posix(),
             "ALERTED_OUTPUT": alerted.as_posix(), "JOB_STATUS": str(status),
             "UNIFOLIO_LOCK_DIR": (tmp_path / "no-lock-dir").as_posix()},
    )
    assert result.returncode == status, result.stderr
    assert result.stdout == "job output\njob error\n"
    assert recorded.read_text() == "job output\njob error"
    expected = [
        f"compose run --rm -T backend python scripts/record_job.py start {job} --triggered-by cron",
        f"compose run --rm -T backend timeout --kill-after=60 {minutes}m python scripts/example.py two words",
        f"compose run --rm -T backend python scripts/record_job.py end 42 --exit-code {status}",
    ]
    if status:
        expected.append(f"compose run --rm -T backend python scripts/send_job_failure_alert.py {job} {status}")
        assert alerted.read_text() == "job output\njob error"
    else:
        assert not alerted.exists()
    assert calls.read_text().splitlines() == expected
