from importlib import import_module

from app.models.mira import MiraJob
from tests.services.mira.test_jobs import setup, start
from datetime import datetime, timedelta, timezone
from uuid import UUID


def test_expiry_script_runs_without_mira_enabled(setup, monkeypatch, capsys):
    db, _, _, _, _, _ = setup
    job = start(setup)
    row = db.get(MiraJob, UUID(job.id))
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    script = import_module('app.scripts.mira_jobs_expire')
    from contextlib import contextmanager
    @contextmanager
    def session():
        yield db
    monkeypatch.setattr(script, 'SessionLocal', session)
    script.main()
    db.refresh(row)
    assert row.status == 'expired' and row.preview_encrypted is None
    assert capsys.readouterr().out.strip() == 'expired=1'
