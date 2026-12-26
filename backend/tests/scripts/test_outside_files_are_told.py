from pathlib import Path

import pytest

from app.services.admin.job_catalog import CATALOG
from tests.scripts.broken_files import ALREADY_ALERTS, CASES, GOOD, READS_NOTHING_OUTSIDE


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c.job}: {c.name}")
def test_broken_file_is_told(case, db_session, monkeypatch):
    outcome = case.run(db_session, monkeypatch)
    assert outcome.told, outcome.how


@pytest.mark.parametrize("case", GOOD, ids=lambda c: c.job)
def test_good_file_raises_nothing(case, db_session, monkeypatch):
    outcome = case.run(db_session, monkeypatch)
    assert not outcome.told, outcome.how


def test_every_job_that_reads_an_outside_file_has_a_broken_one():
    missing = {j.name for j in CATALOG} - {c.job for c in CASES} - set(READS_NOTHING_OUTSIDE) - set(ALREADY_ALERTS)
    assert missing == set()
    for filename in ALREADY_ALERTS.values():
        assert (Path(__file__).resolve().parents[2] / filename).is_file(), filename
