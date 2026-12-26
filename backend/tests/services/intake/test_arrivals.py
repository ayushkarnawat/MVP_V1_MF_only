import importlib
import json
from datetime import date, datetime, timezone

import pytest

from app.models.admin import JobExecution
from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeFundManager
from app.schemas.pipelines import DueItem, DueList, HouseHint
from app.services.admin.job_catalog import sync_registry

NOV = date(2026, 11, 30)
DEC = date(2026, 12, 31)
TODAY = date(2027, 1, 10)


def service():
    return importlib.import_module('app.services.intake.arrivals')


def due_items(holdings=0, factsheets=0):
    items = []
    for kind, count in [('holdings', holdings), ('factsheet', factsheets)]:
        for n in range(count):
            items.append(DueItem(kind=kind, amc_name=f'House {n}', short_name=f'House {n}',
                                 by_hand=True, status='saved', problem_count=0, newest_period=DEC,
                                 last_month_files=[], page_url='https://example.test/files', allowed_hosts=[],
                                 hint=HouseHint(pick='Pick the month', avoid=None), held_by_users=0,
                                 failure=None, intake_id=None, saved_at=None))
    return DueList(period=DEC, environment='staging', auto_save=False, total=len(items),
                   done=len(items), needs_look=0, to_do=0, items=items)


NONE = {'holdings': {}, 'factsheet': {}}
COUNTS = {'holdings': (38, 52), 'factsheet': (21, 55)}


def test_seven_houses(db_session):
    subject, body = service().arrivals_mail(['SBI', 'Nippon India', 'UTI', 'DSP', 'Tata'],
                                           ['Quant', 'Sundaram'], due_items(38, 21), COUNTS, NONE)
    assert subject == 'Fund house files: 7 arrived today'
    assert 'SBI, Nippon India, UTI, DSP, Tata' in body
    assert 'December holdings (38 of 52)\nSBI' in body
    assert 'December factsheets (21 of 55)\nQuant, Sundaram' in body
    assert body.endswith('Admin, Data pipelines has the full list.')


def test_nothing_arrived_sends_nothing(db_session):
    assert service().arrivals_mail([], [], due_items(), COUNTS, NONE) is None


def saved_run(db, job, status, houses, stamp=datetime(2027, 1, 10, 0, tzinfo=timezone.utc)):
    sync_registry(db)
    db.add(JobExecution(job=job, status=status, counts={'arrived': houses}, started_at=stamp,
                        ended_at=stamp, triggered_by='cron'))
    db.flush()


def run_mail(db, monkeypatch):
    module = service()
    sent = []
    monkeypatch.setattr(module, 'due_list', lambda db, period, today: due_items(2, 1))
    monkeypatch.setattr(module, 'alert_recipients', lambda db: ['operator@example.test'])

    class Provider:
        def send_email(self, **kwargs):
            sent.append(kwargs)

    monkeypatch.setattr(module, 'get_email_provider', lambda: Provider())
    module.send_arrivals(db, TODAY)
    return sent


def test_one_morning_job_failed_still_reports_the_other(db_session, monkeypatch):
    saved_run(db_session, 'fund-managers-monthly', 'failed', [])
    saved_run(db_session, 'portfolio-disclosures-daily', 'ok', ['SBI Mutual Fund'])
    mail, = run_mail(db_session, monkeypatch)
    assert 'The factsheet job failed this morning.' in mail['body']
    assert 'SBI' in mail['body']
    assert mail['to'] == 'operator@example.test'
    assert 'html_body' not in mail


def test_both_failed_and_nothing_arrived_sends_nothing(db_session, monkeypatch):
    saved_run(db_session, 'fund-managers-monthly', 'failed', [])
    saved_run(db_session, 'portfolio-disclosures-daily', 'failed', [])
    assert run_mail(db_session, monkeypatch) == []


def test_a_house_saved_again_for_the_same_month_is_not_new():
    assert service().arrived({'SBI': NOV}, {'SBI': NOV}) == []
    assert service().arrived({'SBI': NOV, 'Old': DEC}, {'SBI': DEC, 'Quant': NOV, 'Old': NOV}) == ['Quant', 'SBI']


def test_counts_match_the_due_list(db_session):
    # The real due list: it leaves out automatic houses that arrived, and still they count.
    from app.services.intake.due import due_list
    for house, month, status in [
        ('SBI Mutual Fund', DEC, DisclosureBatchStatus.WRITTEN), ('UTI Mutual Fund', DEC, DisclosureBatchStatus.WRITTEN),
        ('DSP Mutual Fund', NOV, DisclosureBatchStatus.WRITTEN), ('Kotak Mahindra Mutual Fund', NOV, DisclosureBatchStatus.WRITTEN),
        ('Not In Our List', DEC, DisclosureBatchStatus.WRITTEN)]:
        fund = Scheme(name=f'Synthetic {house}', amc_name=house, sebi_category='Equity')
        db_session.add(fund)
        db_session.flush()
        db_session.add(DisclosureBatch(scheme_id=fund.id, amc_name=house, as_of_date=month, status=status))
    db_session.flush()
    module = service()
    due = due_list(db_session, DEC, TODAY)
    assert 'SBI Mutual Fund' not in {item.amc_name for item in due.items}
    newest = {kind: module.newest_months(db_session, kind) for kind in ('holdings', 'factsheet')}
    counts = module.progress(db_session, due, newest)
    assert counts['holdings'] == (2, 4)
    _, body = module.arrivals_mail(['DSP Mutual Fund', 'SBI Mutual Fund'], [], due, counts, newest)
    assert 'December holdings (2 of 4)\nDSP (only November), SBI' in body
    assert 'December factsheets' not in body


def test_a_month_that_needs_a_look_does_not_count(db_session):
    db_session.add(Scheme(name='Synthetic Fund', amc_name='SBI Mutual Fund', sebi_category='Equity'))
    db_session.flush()
    due = due_items(1)
    due.items[0] = due.items[0].model_copy(update={'amc_name': 'SBI Mutual Fund', 'status': 'needs_look'})
    newest = {'holdings': {'SBI Mutual Fund': DEC}, 'factsheet': {}}
    assert service().progress(db_session, due, newest) == {'holdings': (0, 1), 'factsheet': (0, 1)}


def test_by_hand_lines_group_kinds_and_omit_other_states(db_session):
    due = due_items(1, 1)
    due.items[0] = due.items[0].model_copy(update={'status': 'due', 'short_name': 'Invesco'})
    due.items[1] = due.items[1].model_copy(update={'status': 'late', 'short_name': 'Invesco'})
    _, body = service().arrivals_mail(['SBI'], [], due, COUNTS, NONE)
    assert 'Still due by hand\nInvesco holdings and factsheet: https://example.test/files' in body


def test_newest_months_uses_saved_rows_and_factsheet_data_month(db_session):
    fund = Scheme(name='Synthetic Fund', amc_name='SBI Mutual Fund', sebi_category='Equity')
    db_session.add(fund)
    db_session.flush()
    db_session.add_all([
        DisclosureBatch(scheme_id=fund.id, amc_name=fund.amc_name, as_of_date=NOV,
                        status=DisclosureBatchStatus.WRITTEN),
        DisclosureBatch(scheme_id=fund.id, amc_name=fund.amc_name, as_of_date=DEC,
                        status=DisclosureBatchStatus.FAILED),
        SchemeFundManager(scheme_id=fund.id, manager_name='Synthetic Manager',
                          reference_period=date(2027, 1, 1), match_method='MANUAL'),
    ])
    db_session.flush()
    assert service().newest_months(db_session, 'holdings') == {'SBI Mutual Fund': NOV}
    assert service().newest_months(db_session, 'factsheet') == {'SBI Mutual Fund': DEC}


@pytest.mark.parametrize('kind', ['factsheet', 'holdings'])
def test_job_adds_arrived_to_its_record(monkeypatch, db_session, capsys, kind):
    from app.services.analytics.amfi_factsheet_client import FundManagerRefreshResult
    from app.services.analytics.portfolio_disclosure_client import PortfolioDisclosureRefreshResult
    name = 'refresh_fund_managers_monthly' if kind == 'factsheet' else 'refresh_portfolio_disclosures_daily'
    job = importlib.import_module('scripts.jobs.' + name)
    fund = Scheme(name='Synthetic Fund', amc_name='Quant', sebi_category='Equity')
    other = Scheme(name='Synthetic Other', amc_name='Sundaram', sebi_category='Equity')
    db_session.add_all([fund, other])
    db_session.flush()

    async def refresh(db, *args):
        for row in [fund, other]:
            if kind == 'factsheet':
                db.add(SchemeFundManager(scheme_id=row.id, manager_name='Synthetic Manager',
                                        reference_period=date(2027, 1, 1), match_method='MANUAL'))
            else:
                db.add(DisclosureBatch(scheme_id=row.id, amc_name=row.amc_name, as_of_date=DEC,
                                       status=DisclosureBatchStatus.WRITTEN))
        db.commit()
        return (FundManagerRefreshResult(success=True) if kind == 'factsheet'
                else PortfolioDisclosureRefreshResult(success=True))

    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr(job, 'refresh_fund_managers' if kind == 'factsheet' else 'refresh_portfolio_disclosures', refresh)
    if kind == 'holdings':
        monkeypatch.setattr(job, 'ensure_manual_queue_rows', lambda *args: None)
        monkeypatch.setattr(job, 'prune_old_batches', lambda *args: 0)
        monkeypatch.setattr(job, '_alert_due', lambda *args: False)
        monkeypatch.setattr(job, 'monthly_zero_batch_summary', lambda *args: [])
    job.main()
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith('JOB_SUMMARY '))
    assert json.loads(line.removeprefix('JOB_SUMMARY '))['arrived'] == ['Quant', 'Sundaram']


def test_runs_use_ist_started_day_and_finished_only(db_session, monkeypatch):
    saved_run(db_session, 'fund-managers-monthly', 'ok', ['Quant'],
              datetime(2027, 1, 9, 18, 30, tzinfo=timezone.utc))
    saved_run(db_session, 'fund-managers-monthly', 'ok', ['Old'],
              datetime(2027, 1, 9, 18, 29, tzinfo=timezone.utc))
    saved_run(db_session, 'portfolio-disclosures-daily', 'running', ['Running'])
    mail, = run_mail(db_session, monkeypatch)
    assert mail['subject'] == 'Fund house files: 1 arrived today'
    assert 'Quant' in mail['body'] and 'Old' not in mail['body'] and 'Running' not in mail['body']
