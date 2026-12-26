from app.models.contacts import EscalationEntry
from scripts.jobs import directory_builder_monthly as job
from tests.scripts.broken_files import _directory


def _run_job(db, monkeypatch, broken):
    codes = []
    original = job.main

    def main():
        code = original()
        codes.append(code)
        return code
    monkeypatch.setattr(job, "main", main)
    outcome = _directory("pages", broken).run(db, monkeypatch)
    return codes, outcome


def test_one_failed_source_saves_others_names_it_and_exits_1(db_session, monkeypatch):
    codes, outcome = _run_job(db_session, monkeypatch, "heading")
    assert codes == [1]
    assert "ALERT directory-builder-monthly: could not read irdai_gro_list" in outcome.how
    assert {row.kind for row in db_session.query(EscalationEntry)} == {"amc", "rta"}


def test_good_sources_exit_0(db_session, monkeypatch):
    codes, outcome = _run_job(db_session, monkeypatch, "")
    assert codes == [0]
    assert not outcome.told, outcome.how
    assert {row.kind for row in db_session.query(EscalationEntry)} == {"amc", "rta", "insurer"}
