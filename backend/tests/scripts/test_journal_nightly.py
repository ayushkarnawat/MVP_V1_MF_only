import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select

from app.models.journal import JournalNote
from app.models.notifications import Notification, NotificationKind
from app.services.journal.notes import create_note, soft_delete
from app.services.notifications.kinds import KIND_SEED
from dataclasses import asdict
from tests.services.events.test_worth_noting import account

ROOT = Path(__file__).resolve().parents[3]


def test_nightly_generates_purges_and_notifies(db_session, account):
    path = ROOT / "backend/scripts/jobs/journal_nightly.py"
    assert path.is_file(), "Journal nightly entrypoint missing"
    spec = importlib.util.spec_from_file_location("journal_nightly", path)
    job = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(job)
    now = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)
    db_session.add_all(NotificationKind(**asdict(k)) for k in KIND_SEED if k.key != "security_account")
    for title in ("Review", "Trash"):
        note = create_note(db_session, user_id=account.user_id, member_id=account.member_id,
            type_key="free_note", title=title, body_doc={"type": "doc"}, links=[], review_on=now.date())
        if title == "Trash":
            soft_delete(db_session, user_id=account.user_id, note_id=note.id, now=now-timedelta(days=31))
    assert job.main(db_session, now=now) == 0
    assert [n.title for n in db_session.scalars(select(JournalNote))] == ["Review"]
    assert len(list(db_session.scalars(select(Notification)))) == 1
    assert job.main(db_session, now=now) == 0
    assert len(list(db_session.scalars(select(Notification)))) == 1


def test_cron_and_registry_seed():
    cron = (ROOT / "deploy/leapswitch/crontab.leapswitch").read_text()
    assert "30 2 * * * $RUN journal-nightly scripts/jobs/journal_nightly.py" in cron
    seed = ROOT / "deploy/leapswitch/journal-job-registry.sql"
    assert seed.is_file()
    sql = seed.read_text()
    assert "journal-nightly" in sql and "30 2 * * *" in sql
    assert "late_after_minutes" in sql and "60" in sql
