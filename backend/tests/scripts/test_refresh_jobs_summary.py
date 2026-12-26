import json
from contextlib import nullcontext
from datetime import date
from unittest.mock import AsyncMock
import pytest

from app.services.analytics import amfi_factsheet_client as fc
from scripts.jobs import refresh_fund_managers_monthly as job


@pytest.mark.parametrize('holdings_success', [False, True])
def test_both_jobs_print_job_summary(db_session, monkeypatch, capsys, holdings_success):
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    monkeypatch.setattr(job, "refresh_fund_managers", AsyncMock(return_value=fc.FundManagerRefreshResult(success=True, amcs_processed=2, amcs_failed=1, amcs_waiting=3, schemes_matched=9)))
    assert job.main() == 0
    line, = capsys.readouterr().out.splitlines()
    assert json.loads(line.removeprefix("JOB_SUMMARY ")) == {"done": 2, "waiting": 3, "failed": 1, "by_hand": 0, "schemes_saved": 9, "arrived": []}
    from scripts.jobs import refresh_portfolio_disclosures_daily as holdings
    from app.services.analytics.portfolio_disclosure_client import PortfolioDisclosureRefreshResult
    monkeypatch.setattr(holdings, 'SessionLocal', lambda: nullcontext(db_session))
    monkeypatch.setattr(holdings, 'ensure_manual_queue_rows', lambda *a: None)
    monkeypatch.setattr(holdings, 'prune_old_batches', lambda *a: 0)
    monkeypatch.setattr(holdings, 'refresh_portfolio_disclosures', AsyncMock(return_value=PortfolioDisclosureRefreshResult(success=holdings_success, amcs_failed=2, by_hand=3)))
    assert holdings.main() == (0 if holdings_success else 1)
    line, = capsys.readouterr().out.splitlines()
    assert json.loads(line.removeprefix('JOB_SUMMARY ')) == {'done': 0, 'waiting': 0, 'failed': 2, 'by_hand': 3, 'schemes_saved': 0, 'arrived': []}


def test_directory_failure_exits_with_error(db_session, monkeypatch, capsys):
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    monkeypatch.setattr(fc, "house_has_factsheet", lambda *args: False)
    monkeypatch.setattr(fc, "_fetch_amfi_directory", AsyncMock(side_effect=ValueError("broken directory")))
    original = fc.refresh_fund_managers
    monkeypatch.setattr(job, "refresh_fund_managers", lambda db: original(db, today=date(2027, 1, 9)))
    assert job.main() == 1
    assert "JOB_SUMMARY " in capsys.readouterr().out
