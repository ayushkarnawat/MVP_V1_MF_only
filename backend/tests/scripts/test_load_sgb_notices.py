"""sgb-notices-weekly skips a notice it cannot read and loads the rest (15 Dec 2026 staging failure)."""
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import select

from app.models.metals import MetalRateAnchor
from scripts.jobs import load_sgb_notices as job

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "gre" / "rbi_notices"
GOOD = ["rbi_62345.html", "rbi_63184.html", "rbi_63822.html", "rbi_64174.html", "rbi_60904.html"]
BAD = "<p>Premature redemption due on December 09, 2026.</p><p>The redemption price shall be Rs 10,000 per gram using a new observation period of December 01 through December 03, 2026.</p>"


def notices(names):
    return [(f"https://example.invalid/{n}", (FIX / n).read_text(encoding="utf-8")) for n in names]


def anchors(db):
    return db.scalars(select(MetalRateAnchor)).all()


def test_all_real_notices_load(db_session):
    counts = job.run(db_session, notices(GOOD))
    assert counts == {2025: 1, 2026: 4}


def test_one_unreadable_notice_is_skipped_with_alert(db_session, caplog):
    with caplog.at_level("WARNING"):
        job.run(db_session, notices(GOOD) + [("https://example.invalid/bad", BAD)])
    assert len(anchors(db_session)) == len(GOOD)
    assert "SGB_NOTICE_UNPARSED source=https://example.invalid/bad" in caplog.text
    assert "SGB_NOTICE_ALERT unparsed=1 of 6" in caplog.text


def test_too_many_unreadable_notices_fail_and_store_nothing(db_session):
    # 2 of 5 = 40% > 25%.
    with pytest.raises(job.NoticesUnreadable):
        job.run(db_session, notices(GOOD[:3]) + [("https://example.invalid/b1", BAD), ("https://example.invalid/b2", BAD)])
    assert anchors(db_session) == []


def test_nothing_parsed_fails(db_session):
    with pytest.raises(job.NoticesUnreadable):
        job.run(db_session, [("https://example.invalid/bad", BAD)])
    assert anchors(db_session) == []


def test_no_notices_is_not_a_failure(db_session):
    assert job.run(db_session, []) == {}


def test_main_exits_1_when_nothing_parses(db_session, monkeypatch, tmp_path):
    bad = tmp_path / "bad.html"
    bad.write_text(BAD, encoding="utf-8")
    monkeypatch.setattr(job, "SessionLocal", lambda: db_session)
    assert job.main(["--file", str(bad), "--source-url", "https://example.invalid/bad"]) == 1


def test_main_exits_0_on_a_real_notice(db_session, monkeypatch):
    monkeypatch.setattr(job, "SessionLocal", lambda: db_session)
    assert job.main(["--file", str(FIX / "rbi_62345.html"), "--source-url", "https://example.invalid/62345"]) == 0


def test_summary_alert_emails_on_a_successful_run():
    from tests.scripts.test_run_job_attention_pattern import matches_attention
    assert matches_attention("WARNING:scripts.jobs.load_sgb_notices:SGB_NOTICE_ALERT unparsed=1 of 6 notices; skipped, nothing guessed")
    assert not matches_attention("WARNING:scripts.jobs.load_sgb_notices:SGB_NOTICE_UNPARSED source=x reason=y")
