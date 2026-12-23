import gzip
import io
import uuid
from datetime import date
from pathlib import Path

import openpyxl
import pytest

from app.models.enums import DisclosureBatchStatus as Status
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics import portfolio_disclosure_manual as manual


def _dated_workbook(day):
    wb = openpyxl.load_workbook(io.BytesIO(workbook()))
    wb.active.insert_rows(1)
    wb.active.cell(1, 1, f'Portfolio as on {day}')
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def test_f4_wrong_month_stops_the_file(db_session):
    with pytest.raises(ValueError, match='file.xlsx: the file says 31 October 2026, expected 30 November 2026'):
        manual.import_manual_files(db_session, 'ITI Mutual Fund',
            [('file.xlsx', _dated_workbook('31 October 2026'))], date(2026, 11, 30), date(2026, 12, 3))
    assert db_session.query(DisclosureBatch).count() == 0


def test_f4_no_date_in_sheet_uses_the_file_name():
    sheets = manual.parse_workbook(workbook())
    assert manual.check_file_date('file.xlsx', date(2026, 11, 30), sheets) == (date(2026, 11, 30), 'file_name')


def test_f4_two_dates_in_one_file_stops(db_session):
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as archive:
        archive.writestr('a.xlsx', _dated_workbook('31 October 2026'))
        archive.writestr('b.xlsx', _dated_workbook('30 November 2026'))
    with pytest.raises(ValueError, match='file.zip: has two different dates, 31 October 2026 and 30 November 2026'):
        manual.import_manual_files(db_session, 'ITI Mutual Fund', [('file.zip', buf.getvalue())],
            date(2026, 11, 30), date(2026, 12, 3))
    assert db_session.query(DisclosureBatch).count() == 0


def test_f4_sheet_date_without_filename_and_business_day(db_session):
    seed(db_session)
    result = manual.import_manual_files(db_session, 'ITI Mutual Fund',
        [('file.xlsx', _dated_workbook('29 January 2027'))], None, date(2027, 2, 3))
    assert result == {'matched': 1, 'unmatched': 0, 'schemes_written': 1}
    assert db_session.query(DisclosureBatch).one().as_of_date == date(2027, 1, 31)


def test_f4_allow_any_date_uses_named_date(db_session):
    seed(db_session)
    manual.import_manual_files(db_session, 'ITI Mutual Fund',
        [('file.xlsx', _dated_workbook('31 October 2026'))], date(2026, 11, 30), date(2026, 12, 3), allow_any_date=True)
    assert db_session.query(DisclosureBatch).one().as_of_date == date(2026, 11, 30)


def _cached_navall_text():
    """The committed real AMFI NAVAll snapshot (16 Dec 2026) that the run4c client checks read too, instead of
    the hand-kept, git-ignored backend/.cache copy (skipped in a clean checkout, drifted with every refresh)."""
    path = Path(__file__).parents[2] / "fixtures/portfolio_disclosures/amfi_navall_2026-12-16.txt.gz"
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return handle.read()


def seed(db, base='ITI Flexi Cap Fund', amc='ITI Mutual Fund'):
    scheme = Scheme(id=uuid.uuid4(), name=base+' - Direct Growth', base_name=base,
                    amc_name=amc, sebi_category='Equity Scheme - Flexi Cap Fund')
    db.add(scheme)
    db.commit()
    return scheme


def workbook(name='ITI Flexi Cap Fund'):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = name
    ws.append(['Name of the Instrument', 'ISIN', 'Industry', 'Quantity', 'Market Value (Rs. in Lakhs)', '% to NAV'])
    ws.append(['Equity & Equity related'])
    ws.append(['Bank', 'INE040A01034', 'Banks', 10, 10, 100])
    ws.append(['Grand Total', None, None, None, 10, 100])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def test_queue_idempotent_and_summary_latest_only(db_session):
    scheme = seed(db_session)
    assert manual.ensure_manual_queue_rows(db_session, date(2026, 10, 3)) == 1
    assert manual.ensure_manual_queue_rows(db_session, date(2026, 10, 3)) == 0
    db_session.add(DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, 8, 31),
                                  amc_name=scheme.amc_name, status=Status.AWAITING_MANUAL_UPLOAD))
    db_session.flush()
    assert manual.manual_queue_summary(db_session, date(2026, 10, 3)) == {'ITI Mutual Fund': 1}
    result = manual.import_manual_files(db_session, scheme.amc_name,
        [('portfolio-30-Sep-26.xls', workbook())], None, date(2026, 10, 3))
    assert result == {'matched': 1, 'unmatched': 0, 'schemes_written': 1}
    assert manual.manual_queue_summary(db_session, date(2026, 10, 3)) == {}
    assert db_session.query(SchemeHolding).count() == 1
    assert db_session.query(DisclosureBatch).filter_by(as_of_date=date(2026, 9, 30)).one().source_url == 'manual:portfolio-30-Sep-26.xls'


@pytest.mark.parametrize('files,as_of,allow_old', [
    ([('good.xlsx', workbook()), ('bad.xlsx', b'%PDF-bad')], date(2026, 9, 30), False),
    ([('undated.xlsx', workbook())], None, False),
    ([('good.xlsx', workbook())], date(2026, 10, 31), True),
    ([('good.xlsx', workbook())], date(2026, 7, 31), False),
])
def test_invalid_call_writes_nothing(db_session, files, as_of, allow_old):
    seed(db_session)
    with pytest.raises(ValueError):
        manual.import_manual_files(db_session, 'ITI Mutual Fund', files, as_of,
                                   date(2026, 10, 3), allow_old=allow_old)
    assert db_session.query(DisclosureBatch).count() == 0


def test_f3_unknown_house_refused(db_session):
    with pytest.raises(ValueError, match='known fund house'):
        manual.import_manual_files(db_session, 'Unknown Mutual Fund', [], None, date(2026, 10, 3))


def test_old_date_requires_override_and_empty_input_rejected(db_session):
    seed(db_session)
    with pytest.raises(ValueError):
        manual.import_manual_files(db_session, 'ITI Mutual Fund', [], date(2026, 9, 30), date(2026, 10, 3))
    assert manual.import_manual_files(db_session, 'ITI Mutual Fund', [('old.xlsx', workbook())],
        date(2026, 7, 31), date(2026, 10, 3), allow_old=True)['schemes_written'] == 1


@pytest.mark.parametrize('filename,amc,base,as_of', [
    ('edelweiss_asof_2026-09-30.xlsx', 'Edelweiss Mutual Fund', 'Edelweiss Flexi Cap Fund', date(2026, 9, 30)),
    ('iti_asof_2026-08-31.xlsx', 'ITI Mutual Fund', 'ITI Flexi Cap Fund', date(2026, 8, 31)),
    ('jm-financial-large-cap_asof_2026-09-30.xlsx', 'JM Financial Mutual Fund', 'JM Large Cap Fund', date(2026, 9, 30)),
    ('jm-financial-mid-cap_asof_2026-09-30.xlsx', 'JM Financial Mutual Fund', 'JM Midcap Fund', date(2026, 9, 30)),
])
def test_real_manual_fixtures_end_to_end(db_session, filename, amc, base, as_of):
    scheme = seed(db_session, base, amc)
    data = (Path(__file__).parents[2] / 'fixtures/portfolio_disclosures' / filename).read_bytes()
    if amc == 'Edelweiss Mutual Fund':
        # A realistic family pool prevents other disclosed names fuzzily falling
        # into the only seeded family. Names come directly from the real Index.
        from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
        from app.services.analytics.portfolio_disclosure_matching import _canonical_name
        for name in set(read_index_sheet(data).values()):
            if _canonical_name(name) != _canonical_name(base):
                seed(db_session, name, amc)
    result = manual.import_manual_files(db_session, amc, [(filename, data)], as_of,
                                       date(2026, 10, 13), allow_old=True)
    expected=76 if amc=='Edelweiss Mutual Fund' else 1
    assert result['matched'] == expected and result['schemes_written'] == expected
    batch = db_session.query(DisclosureBatch).filter_by(scheme_id=scheme.id).one()
    assert batch.status is Status.WRITTEN
    assert batch.as_of_date == as_of and batch.source_url == 'manual:'+filename
    assert db_session.query(SchemeHolding).filter_by(batch_id=batch.id).count() > 0
def test_manual_zip_and_cli_run_commit_queue(db_session,tmp_path):
    import importlib.util
    import zipfile
    scheme=seed(db_session)
    manual.ensure_manual_queue_rows(db_session,date(2026,10,3))
    db_session.commit()
    bundle=io.BytesIO()
    with zipfile.ZipFile(bundle,'w') as archive:
        archive.writestr('holdings.xls',workbook())
    path=tmp_path/'manual-30-Sep-26.zip'
    path.write_bytes(bundle.getvalue())
    script=Path(__file__).parents[3]/'scripts/jobs/import_manual_portfolio_disclosures.py'
    spec=importlib.util.spec_from_file_location('manual_portfolio_job',script)
    job=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(job)
    assert job.run(db_session,'ITI Mutual Fund',[path],None,date(2026,10,3)) == {'matched':1,'unmatched':0,'schemes_written':1}
    db_session.rollback()
    assert db_session.query(DisclosureBatch).filter_by(scheme_id=scheme.id).one().status is Status.WRITTEN


def test_manual_parse_failure_in_second_file_leaves_existing_queue(db_session):
    seed(db_session)
    manual.ensure_manual_queue_rows(db_session,date(2026,10,3))
    db_session.commit()
    bad=workbook()
    wb=openpyxl.load_workbook(io.BytesIO(bad))
    wb.active.cell(1,5,'Market Value (Rs. in Millions)')
    buf=io.BytesIO()
    wb.save(buf)
    wb.close()
    with pytest.raises(ValueError):
        manual.import_manual_files(db_session,'ITI Mutual Fund',
            [('valid.xlsx',workbook()),('invalid.xlsx',buf.getvalue())],date(2026,9,30),date(2026,10,3))
    assert db_session.query(DisclosureBatch).one().status is Status.AWAITING_MANUAL_UPLOAD
    assert db_session.query(SchemeHolding).count()==0
def test_run4c_bandhan_titles_no_contra_and_inactive_queue(db_session):
    from app.services.analytics.scheme_master import refresh_scheme_master
    import asyncio
    text=_cached_navall_text()
    asyncio.run(refresh_scheme_master(db_session,text=text))
    path=Path(__file__).parents[2]/'fixtures/portfolio_disclosures/bandhan-debt-funds_asof_2026-09-30.xlsx'
    result=manual.import_manual_files(db_session,'Bandhan Mutual Fund',[(path.name,path.read_bytes())],
                                     date(2026,9,30),date(2026,10,14))
    batches=db_session.query(DisclosureBatch).all()
    names={db_session.get(Scheme,b.scheme_id).base_name.lower() for b in batches}
    assert 'bandhan credit risk fund' in names and 'bandhan overnight fund' in names
    assert 'bandhan contra fund' not in names
    # The four names that used to tie (Money Market, Gilt, 10 year Constant Maturity Gilt, Dynamic
    # Term) were AMFI whitespace twins such as "Bandhan Money  Market Fund"; disclosure_families
    # merges them, so every sheet now matches.
    assert result['matched'] == 23 and result['unmatched'] == 0
    assert 'bandhan money market fund' in names and 'bandhan gilt fund' in names


def test_run4c_manual_non_month_end_requires_explicit_override(db_session):
    seed(db_session)
    with pytest.raises(ValueError,match='month.end'):
        manual.import_manual_files(db_session,'ITI Mutual Fund',[('file.xlsx',workbook())],date(2026,9,15),date(2026,10,3))
    assert manual.import_manual_files(db_session,'ITI Mutual Fund',[('file.xlsx',workbook())],date(2026,9,15),date(2026,10,3),allow_any_date=True)['matched']==1


def test_run4c_inactive_scheme_not_queued_or_matched(db_session):
    scheme=seed(db_session)
    scheme.is_active=False;db_session.commit()
    assert manual.ensure_manual_queue_rows(db_session,date(2026,10,3))==0
    result=manual.import_manual_files(db_session,'ITI Mutual Fund',[('file.xlsx',workbook())],date(2026,9,30),date(2026,10,3))
    assert result=={'matched':0,'unmatched':1,'schemes_written':0}
def test_run4c_zip_member_date_cannot_override_batch_date(db_session):
    import zipfile
    seed(db_session)
    bundle=io.BytesIO()
    with zipfile.ZipFile(bundle,'w') as archive:
        archive.writestr('ITI Flexi Cap Fund-31-Aug-2026.xlsx',workbook())
    result=manual.import_manual_files(db_session,'ITI Mutual Fund',[('batch.zip',bundle.getvalue())],date(2026,9,30),date(2026,10,3))
    assert result['matched']==1 and db_session.query(DisclosureBatch).one().as_of_date==date(2026,9,30)


def test_run4c_manual_duplicate_title_writes_neither(db_session,caplog):
    seed(db_session)
    wb=openpyxl.load_workbook(io.BytesIO(workbook()))
    clone=wb.copy_worksheet(wb.active);clone.title='OTHER'
    for ws in wb:
        ws.insert_rows(1);ws.cell(1,1,'ITI Flexi Cap Fund')
    buf=io.BytesIO();wb.save(buf);wb.close()
    result=manual.import_manual_files(db_session,'ITI Mutual Fund',[('file.xlsx',buf.getvalue())],date(2026,9,30),date(2026,10,3))
    assert result=={'matched':0,'unmatched':2,'schemes_written':0}
    assert db_session.query(DisclosureBatch).count()==0 and 'reason=duplicate_match' in caplog.text


def test_f3_automatic_house_loads_by_hand_and_stays_automatic(db_session):
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS, DisclosureResolverKind
    seed(db_session, 'SBI Flexi Cap Fund', 'SBI Mutual Fund')
    result = manual.import_manual_files(db_session, 'SBI Mutual Fund',
        [('portfolio.xlsx', workbook('SBI Flexi Cap Fund'))], date(2026, 11, 30), date(2026, 12, 29))
    assert result['schemes_written'] == 1
    assert AMC_DISCLOSURE_RESOLVERS['SBI Mutual Fund'].kind is DisclosureResolverKind.JSON_API


def test_f3_daily_job_keeps_the_by_hand_month(db_session, monkeypatch):
    import asyncio
    from app.services.analytics import portfolio_disclosure_client as client
    seed(db_session, 'SBI Flexi Cap Fund', 'SBI Mutual Fund')
    manual.import_manual_files(db_session, 'SBI Mutual Fund',
        [('portfolio.xlsx', workbook('SBI Flexi Cap Fund'))], date(2026, 11, 30), date(2026, 12, 29))
    before = [(b.id, b.status, b.source_url) for b in db_session.query(DisclosureBatch)]
    async def no_files(*args, **kwargs):
        if False:
            yield
    monkeypatch.setattr(client, '_iter_located_files', no_files)
    monkeypatch.setattr(client, 'AMC_DISCLOSURE_RESOLVERS', {'SBI Mutual Fund': client.AMC_DISCLOSURE_RESOLVERS['SBI Mutual Fund']})
    asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 29)))
    assert [(b.id, b.status, b.source_url) for b in db_session.query(DisclosureBatch)] == before
    assert db_session.query(SchemeHolding).count() == 1


def _run_daily_with_listed_file(db, monkeypatch, body, as_of=date(2026, 11, 30)):
    import asyncio
    from app.services.analytics import portfolio_disclosure_client as client
    opened = []
    async def listed(*args, **kwargs):
        opened.append(as_of)
        yield client.LocatedFile(body, 'https://house.test/november.xlsx', as_of)
    monkeypatch.setattr(client, '_iter_located_files', listed)
    monkeypatch.setattr(client, 'AMC_DISCLOSURE_RESOLVERS', {'SBI Mutual Fund': client.AMC_DISCLOSURE_RESOLVERS['SBI Mutual Fund']})
    asyncio.run(client.refresh_portfolio_disclosures(db, today=date(2026, 12, 29)))
    return opened


def test_f3_daily_job_does_not_open_a_house_loaded_by_hand(db_session, monkeypatch):
    seed(db_session, 'SBI Flexi Cap Fund', 'SBI Mutual Fund')
    manual.import_manual_files(db_session, 'SBI Mutual Fund',
        [('portfolio.xlsx', workbook('SBI Flexi Cap Fund'))], date(2026, 11, 30), date(2026, 12, 29))
    assert _run_daily_with_listed_file(db_session, monkeypatch, workbook('SBI Flexi Cap Fund')) == []
    assert db_session.query(DisclosureBatch).one().source_url == 'manual:portfolio.xlsx'


@pytest.mark.parametrize('loaded', [date(2026, 11, 30), date(2026, 10, 31)])
def test_f3_listed_file_fills_other_funds_but_keeps_the_by_hand_one(db_session, monkeypatch, loaded):
    seed(db_session, 'SBI Flexi Cap Fund', 'SBI Mutual Fund')
    manual.import_manual_files(db_session, 'SBI Mutual Fund',
        [('portfolio.xlsx', workbook('SBI Flexi Cap Fund'))], loaded, date(2026, 12, 29), allow_old=True)
    from app.models.reference import NavHistory, Scheme
    seed(db_session, 'SBI Small Cap Fund', 'SBI Mutual Fund')
    small = db_session.query(Scheme).filter_by(base_name='SBI Small Cap Fund').one()
    db_session.add(NavHistory(scheme_id=small.id, date=loaded, nav=10))  # live, so the month is not complete
    db_session.commit()
    by_hand = db_session.query(DisclosureBatch).one().id
    for name in ('SBI Flexi Cap Fund', 'SBI Small Cap Fund'):
        assert _run_daily_with_listed_file(db_session, monkeypatch, workbook(name), loaded) == [loaded]
    rows = {b.source_url: b.id for b in db_session.query(DisclosureBatch)}
    assert rows['manual:portfolio.xlsx'] == by_hand
    assert set(rows) == {'manual:portfolio.xlsx', 'https://house.test/november.xlsx'}


@pytest.mark.parametrize('zipped', [False, True])
def test_f11_by_hand_file_is_stored(db_session, monkeypatch, zipped):
    import zipfile
    from unittest.mock import Mock
    from app.services.analytics import portfolio_disclosure_client as client
    seed(db_session)
    body = workbook()
    filename = 'portfolio.xlsx'
    if zipped:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as archive:
            archive.writestr('holdings.xlsx', body)
        body, filename = buf.getvalue(), 'portfolio.zip'
    storage = Mock()
    states = []
    def store(**kwargs):
        states.append((db_session.in_nested_transaction(), db_session.query(SchemeHolding).count()))
    storage.put_object.side_effect = store
    monkeypatch.setenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', 'test-private')
    monkeypatch.setattr(client, 'build_s3_client', lambda: storage)
    monkeypatch.setattr(client, '_RAW_ARCHIVE_DISABLED', True)
    manual.import_manual_files(db_session, 'ITI Mutual Fund', [(filename, body)], date(2026, 11, 30), date(2026, 12, 29))
    assert states == [(False, 1)]
    storage.put_object.assert_called_once_with(Bucket='test-private', Key='portfolio-disclosures/iti-mutual-fund/2026-11/'+filename, Body=body)


@pytest.mark.parametrize('bucket', [True, False])
def test_f11_storage_failure_alerts_and_still_loads(db_session, monkeypatch, bucket):
    from unittest.mock import Mock
    from app.services.analytics import portfolio_disclosure_client as client
    from app.services.admin import degraded
    seed(db_session)
    if bucket:
        monkeypatch.setenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', 'test-private')
    else:
        monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', raising=False)
    monkeypatch.setattr(client, 'build_s3_client', Mock(side_effect=RuntimeError('offline')))
    calls = []
    monkeypatch.setattr(degraded, 'record_degraded', lambda *args: calls.append(args))
    result = manual.import_manual_files(db_session, 'ITI Mutual Fund', [('portfolio.xlsx', workbook())], date(2026, 11, 30), date(2026, 12, 29))
    assert result['schemes_written'] == 1 and db_session.query(SchemeHolding).count() == 1
    assert calls == ([('AMC holdings', 'storage_failed', 'ITI Mutual Fund')] if bucket else [])


def test_queue_rows_are_committed_house_by_house_under_the_house_lock(db_session, monkeypatch):
    from app.services.analytics import house_lock
    events = []
    monkeypatch.setattr(house_lock, 'lock_house', lambda db, name: events.append('lock'))
    real = db_session.commit
    monkeypatch.setattr(db_session, 'commit', lambda: (events.append('commit'), real())[1])
    manual.ensure_manual_queue_rows(db_session, date(2026, 10, 3))
    assert len(events) > 2 and events == ['lock', 'commit'] * (len(events) // 2)
