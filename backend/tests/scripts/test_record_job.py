import json
from decimal import Decimal
from io import StringIO

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry


def test_emit_summary_prints_one_json_line(capsys):
    from scripts.job_summary import emit_summary

    emit_summary(navs=12, amount=Decimal("1.25"))
    output = capsys.readouterr().out
    assert output.count("\n") == 1 and output.startswith("JOB_SUMMARY ")
    assert json.loads(output.removeprefix("JOB_SUMMARY ")) == {"navs": 12, "amount": "1.25"}


def test_recorder_start_and_end_cli(monkeypatch, capsys):
    from scripts import record_job

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    monkeypatch.setattr(record_job, "SessionLocal", sessionmaker(bind=engine))
    assert record_job.main(["start", "nav-daily"]) == 0
    execution_id = int(capsys.readouterr().out.strip())
    monkeypatch.setattr(record_job.sys, "stdin", StringIO('JOB_SUMMARY {"navs":12}\n'))
    assert record_job.main(["end", str(execution_id), "--exit-code", "0"]) == 0
    assert capsys.readouterr().out == ""
    with sessionmaker(bind=engine)() as db:
        row = db.get(JobExecution, execution_id)
        assert row.status == "ok" and row.counts == {"navs": 12}
    engine.dispose()


@pytest.mark.parametrize("argv", [["start", "nav-daily"], ["end", "1", "--exit-code", "1"]])
def test_recorder_database_failure_is_silent_and_successful(monkeypatch, capsys, argv):
    from scripts import record_job

    def unavailable():
        raise RuntimeError("invented private database failure")

    monkeypatch.setattr(record_job, "SessionLocal", unavailable)
    monkeypatch.setattr(record_job.sys, "stdin", StringIO("invented log"))
    assert record_job.main(argv) == 0
    assert capsys.readouterr() == ("", "")
