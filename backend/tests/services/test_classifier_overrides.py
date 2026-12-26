import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import select

from app.models.app_settings import AppSetting
from app.models.reference import FundClassLog
from app.services.classifier_overrides import overrides_for
from app.services.fund_classification import AssetClass, ClassSource, DebtType, classify_fund
from scripts.jobs.classify_funds_daily import run
from tests.services.fund_page.factories import add_scheme, make_session
from app.models.enums import SchemePlanType

ON = date(2026, 2, 10)
VALUE = {"asset_class": "debt", "debt_type": "medium_long", "tax_class": "specified", "reason": "Reviewed treatment"}


def scheme(db, key="a", category="Equity Scheme - Flexi Cap Fund"):
    return add_scheme(db, key, category, SchemePlanType.DIRECT, key)


def setting(db, s, value=VALUE, *, on=ON, approved="reviewer"):
    row = AppSetting(key=f"classifier.override.{s.id}", value=json.dumps(value),
                     effective_from=on, approved_by=approved)
    db.add(row)
    db.flush()
    return row


def test_override_wins_and_sets_source_override():
    with make_session() as db:
        s = scheme(db)
        setting(db, s)
        fc = overrides_for(db, on=ON)[s.id]
        assert (fc.asset_class, fc.debt_type, fc.tax_class, fc.source) == (
            AssetClass.DEBT, DebtType.MEDIUM_LONG, "specified", ClassSource.OVERRIDE)
        assert run(db, today=ON) == 0
        log = db.scalar(select(FundClassLog))
        assert (log.asset_class, log.source) == ("debt", "override")


def test_unapproved_future_and_superseded_override_ignored():
    with make_session() as db:
        a, b, c = [scheme(db, key) for key in ("a", "b", "c")]
        setting(db, a, approved=None)
        setting(db, b, on=ON+timedelta(days=1))
        setting(db, c, on=ON-timedelta(days=1))
        setting(db, c, {**VALUE, "tax_class": "other_debt"})
        result = overrides_for(db, on=ON)
        assert set(result) == {c.id}
        assert result[c.id].tax_class == "other_debt"


def test_invalid_override_text_ignored_with_alert(caplog):
    with make_session() as db:
        a, b = scheme(db), scheme(db, "b")
        setting(db, a, {**VALUE, "asset_class": "oops"})
        row = setting(db, b)
        row.value = "not JSON"
        db.flush()
        assert overrides_for(db, on=ON) == {}
        assert caplog.text.count("CLASS_OVERRIDE_INVALID") == 2


def test_unapproved_or_expired_override_ignored():
    with make_session() as db:
        unapproved, expired, current, indefinite = [scheme(db, key) for key in ("u", "e", "c", "i")]
        setting(db, unapproved, approved=None)
        setting(db, expired, {**VALUE, "until": (ON-timedelta(days=1)).isoformat()})
        setting(db, current, {**VALUE, "until": ON.isoformat()})
        setting(db, indefinite)
        assert set(overrides_for(db, on=ON)) == {current.id, indefinite.id}
        assert set(overrides_for(db, on=ON+timedelta(days=1))) == {indefinite.id}


@pytest.mark.parametrize("until", ["2026-02-30", "20260210", "2026-2-10", "tomorrow", "", None, 20260210])
def test_invalid_until_ignored_with_alert(caplog, until):
    with make_session() as db:
        s = scheme(db)
        setting(db, s, {**VALUE, "until": until})
        assert overrides_for(db, on=ON) == {}
        assert caplog.text.count("CLASS_OVERRIDE_INVALID") == 1


def test_expired_latest_override_does_not_revive_an_older_version():
    with make_session() as db:
        s = scheme(db)
        setting(db, s, on=ON-timedelta(days=2))
        setting(db, s, {**VALUE, "until": ON.isoformat()}, on=ON-timedelta(days=1))
        assert overrides_for(db, on=ON+timedelta(days=1)) == {}


def test_classifier_override_argument_wins():
    with make_session() as db:
        s = scheme(db)
        setting(db, s)
        override = overrides_for(db, on=ON)[s.id]
        assert classify_fund(s.sebi_category, s.name, override=override) == override


def test_tax_class_override_column_still_wins_for_tax_class():
    with make_session() as db:
        s = scheme(db)
        s.tax_class_override = "other_debt"
        setting(db, s)
        assert overrides_for(db, on=ON)[s.id].tax_class == "other_debt"
        assert run(db, today=ON) == 0
        log = db.scalar(select(FundClassLog))
        assert (log.tax_class, log.asset_class) == ("other_debt", "debt")


def test_log_row_written_only_on_change():
    with make_session() as db:
        s = scheme(db)
        assert run(db, today=ON) == 0
        assert run(db, today=ON+timedelta(days=1)) == 0
        assert len(list(db.scalars(select(FundClassLog)))) == 1
        s.tax_class_override = "other_debt"
        db.flush()
        assert run(db, today=ON+timedelta(days=1)) == 0
        assert len(list(db.scalars(select(FundClassLog)))) == 2


def test_unknown_heading_alert_once(caplog):
    with make_session() as db:
        scheme(db, "a", "Invented new heading")
        scheme(db, "b", "Invented new heading")
        assert run(db, today=ON) == 0
        assert caplog.text.count("CLASS_UNKNOWN_HEADING") == 1


def test_same_day_changes_append_and_rerun_reads_the_latest():
    with make_session() as db:
        s = scheme(db)
        assert run(db, today=ON) == 0
        s.tax_class_override = "other_debt"
        db.flush()
        assert run(db, today=ON) == 0
        assert run(db, today=ON) == 0
        assert len(list(db.scalars(select(FundClassLog)))) == 2


def test_job_in_catalog_and_crontab():
    from app.services.admin.job_catalog import CATALOG
    from app.services.admin.settings_admin import setting_spec
    job = next(j for j in CATALOG if j.name == "classify-funds-daily")
    cron = (Path(__file__).resolve().parents[3]/"deploy/leapswitch/crontab.leapswitch").read_text()
    assert f"{job.schedule} $RUN classify-funds-daily scripts/jobs/classify_funds_daily.py" in cron
    assert setting_spec("classifier.override.example").kind == "str"


def test_class_log_stores_injected_run_timestamp():
    at = datetime(2026, 2, 10, 7, tzinfo=timezone.utc)
    with make_session() as db:
        scheme(db)
        assert run(db, today=ON, now=at) == 0
        row = db.scalar(select(FundClassLog))
        assert row.seen_at.replace(tzinfo=timezone.utc) == at


def test_newest_same_day_row_is_chosen_by_seen_at_not_random_id(monkeypatch):
    import uuid
    from scripts.jobs import classify_funds_daily as job
    # Random ids can sort either way; make the later row's id sort lower to prove seen_at decides.
    ids = iter([uuid.UUID(int=2**100), uuid.UUID(int=1)])
    monkeypatch.setattr(job.uuid, "uuid4", lambda: next(ids))
    with make_session() as db:
        s = scheme(db)
        assert run(db, today=ON, now=datetime(2026, 2, 10, 1, tzinfo=timezone.utc)) == 0
        s.tax_class_override = "other_debt"
        db.flush()
        assert run(db, today=ON, now=datetime(2026, 2, 10, 2, tzinfo=timezone.utc)) == 0
        # Unchanged since the second row: no third row.
        monkeypatch.setattr(job.uuid, "uuid4", lambda: uuid.UUID(int=3))
        assert run(db, today=ON, now=datetime(2026, 2, 10, 3, tzinfo=timezone.utc)) == 0
        assert len(list(db.scalars(select(FundClassLog)))) == 2
HEADING = "Invented new heading"


def _capture_categories(monkeypatch):
    from app.services.admin import degraded
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda feature, kind, scope_key="", detail="":
                        calls.append((feature, kind, scope_key, detail)))
    return calls


def test_each_unknown_heading_is_reported_with_its_count(db_session, monkeypatch):
    calls = _capture_categories(monkeypatch)
    for i in range(3):
        scheme(db_session, str(i), HEADING)
    scheme(db_session, "good")
    assert run(db_session, today=ON) == 0
    assert calls == [("fund-categories", "unknown_name", HEADING, "3 funds")]


def test_todays_amfi_headings_report_nothing(db_session, monkeypatch):
    import csv
    calls = _capture_categories(monkeypatch)
    path = Path(__file__).resolve().parents[1] / "fixtures/classification/amfi_rows_2026-11-28.tsv"
    with path.open(encoding="utf-8") as rows:
        headings = sorted({row["heading"] for row in csv.DictReader(rows, delimiter="\t")})
    for i, heading in enumerate(headings):
        scheme(db_session, str(i), heading)
    assert run(db_session, today=ON) == 0
    assert calls == []


def test_an_unknown_heading_is_reported_again_the_next_day(db_session, monkeypatch):
    calls = _capture_categories(monkeypatch)
    scheme(db_session, "a", HEADING)
    assert run(db_session, today=ON) == 0
    assert run(db_session, today=ON + timedelta(days=1)) == 0
    assert len(calls) == 2

