from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.admin import AdminUser
from app.models.degraded import DegradedPart
from app.services.admin import degraded

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


@pytest.fixture()
def factory(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[DegradedPart.__table__, AdminUser.__table__])
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(degraded, "SessionLocal", session_factory)
    monkeypatch.setattr(degraded, "_THROTTLE_SECONDS", 0)  # the throttle has its own test
    degraded._last_written.clear()
    with session_factory() as db:
        db.add(AdminUser(name="Owner", email="owner@example.test", role="owner", status="active"))
        db.add(AdminUser(name="Ops", email="ops@example.test", role="ops", status="active"))
        db.commit()
    yield session_factory
    engine.dispose()


def test_same_failure_is_one_row_with_a_count(factory):
    for _ in range(3):
        degraded.record_degraded("Explore overview", "value_not_in_peer_list", "fund-1", "tile ter")
    degraded.record_degraded("Explore overview", "value_not_in_peer_list", "fund-2", "tile ter")
    with factory() as db:
        rows = db.scalars(select(DegradedPart).order_by(DegradedPart.scope_key)).all()
        assert [(r.scope_key, r.count) for r in rows] == [("fund-1", 3), ("fund-2", 1)]
        (group,) = degraded.open_groups(db, datetime.now(timezone.utc))
        assert (group.feature, group.scopes, group.count) == ("Explore overview", 2, 4)


def test_recording_never_raises_even_when_the_database_is_unusable(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("no database")
    monkeypatch.setattr(degraded, "SessionLocal", broken)
    degraded.record_degraded("PDF export", "timeout", "family", "x" * 5000)  # must not raise


def test_long_detail_is_cut(factory):
    degraded.record_degraded("PDF export", "timeout", "family", "x" * 5000)
    with factory() as db:
        assert len(db.scalars(select(DegradedPart.last_detail)).one()) == degraded.DETAIL_LIMIT


def _row(db, **values):
    base = dict(feature="PDF export", kind="timeout", scope_key="family", count=1, first_seen=NOW, last_seen=NOW)
    db.add(DegradedPart(**{**base, **values}))
    db.commit()


def test_a_new_failure_is_emailed_once_then_only_after_a_day(factory):
    with factory() as db:
        _row(db)
        sent = []
        with patch("app.services.auth.email_provider.get_email_provider") as provider:
            provider.return_value.send_email.side_effect = lambda **kw: sent.append(kw)
            assert degraded.send_digest(db, NOW) == 1
            assert degraded.send_digest(db, NOW + timedelta(hours=2)) == 0  # not again the same day
            row = db.scalars(select(DegradedPart)).one()
            row.last_seen = NOW + timedelta(hours=25)  # seen again
            row.count += 1
            db.commit()
            assert degraded.send_digest(db, NOW + timedelta(hours=26)) == 1
        assert len(sent) == 2 and sent[0]["to"] == "owner@example.test"  # owners only, never the ops admin
        assert "PDF export" in sent[0]["subject"]


def test_a_burst_emails_within_the_day_but_not_more_than_hourly(factory):
    with factory() as db:
        _row(db, last_emailed_at=NOW - timedelta(minutes=30), count_at_email=1, count=1 + degraded.BURST_COUNT, last_seen=NOW)
        assert degraded.due_for_email(db, NOW) == []  # burst, but emailed 30 minutes ago
        assert len(degraded.due_for_email(db, NOW + timedelta(minutes=40))) == 1


def test_a_part_not_seen_for_three_days_counts_as_fixed(factory):
    with factory() as db:
        _row(db, last_seen=NOW - timedelta(days=4))
        assert degraded.open_groups(db, NOW) == []
        assert degraded.due_for_email(db, NOW) == []


def test_one_email_groups_places_and_names_samples(factory):
    with factory() as db:
        for index in range(5):
            _row(db, feature="Explore overview", kind="value_not_in_peer_list", scope_key=f"fund-{index}")
        subject, body = degraded.build_email(degraded.open_groups(db, NOW), NOW)
        assert subject == "Unifolio: Explore overview is quietly failing"
        assert "5 places" in body and "fund-0" in body and "fund-3" not in body


def test_today_page_gets_a_tile_and_a_line(factory):
    with factory() as db:
        _row(db)
        result = degraded.contribution(db, NOW)
        assert result.tile.value == "1" and result.tile.tone == "warn"
        assert "PDF export" in result.lines[0].text


def test_the_same_failure_is_written_once_per_ten_minutes_by_one_worker(factory, monkeypatch):
    # Review finding M3: a hot page must not write to the database on every view.
    monkeypatch.setattr(degraded, "_THROTTLE_SECONDS", 600)
    degraded._last_written.clear()
    for _ in range(5):
        degraded.record_degraded("Explore overview", "value_not_in_peer_list", "fund-1", "tile ter")
    with factory() as db:
        assert db.scalars(select(DegradedPart.count)).one() == 1


def test_a_long_standing_part_is_reminded_daily_and_never_bursts(factory):
    with factory() as db:
        _row(db, first_seen=NOW - timedelta(days=2), last_emailed_at=NOW - timedelta(hours=2),
             count_at_email=1, count=1 + degraded.BURST_COUNT, last_seen=NOW)
        assert degraded.due_for_email(db, NOW) == []  # not new any more: only the daily reminder applies


@pytest.mark.parametrize("setting,expected", [
    ("first@example.test, second@example.test,third@example.test",
     "first@example.test,second@example.test,third@example.test"),
    ("", "owner@example.test"),
])
def test_digest_uses_all_alert_recipients_or_owners(factory, monkeypatch, setting, expected):
    monkeypatch.setenv("OPS_ALERT_EMAIL", setting)
    with factory() as db:
        _row(db)
        with patch("app.services.auth.email_provider.get_email_provider") as provider:
            assert degraded.send_digest(db, NOW) == 1
            provider.return_value.send_email.assert_called_once_with(
                to=expected, subject="Unifolio: PDF export is quietly failing",
                body=degraded.build_email(degraded.open_groups(db, NOW), NOW)[1],
            )
