import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme, SchemeFacts, SchemeFundManager

SID = UUID(int=101)
UID = UUID(int=1)
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
PERIOD = date(2026, 10, 31)
GOLDEN = Path(__file__).parents[2] / 'golden/explore/manager.json'


def add_scheme(db, number, name, category='Equity Scheme - Flexi Cap Fund', **kwargs):
    row = Scheme(id=UUID(int=number), name=name, amc_name='Meridian AMC',
                 sebi_category=category, plan_type=kwargs.pop('plan_type', SchemePlanType.DIRECT),
                 option_kind=kwargs.pop('option_kind', 'growth'), family_key=kwargs.pop('family_key', str(number)), **kwargs)
    db.add(row)
    db.flush()
    return row


def add_manager(db, sid, name='Asha Rao', since=date(2024, 12, 8), period=PERIOD, **kwargs):
    row = SchemeFundManager(scheme_id=sid, manager_name=name, managing_since=since,
                            reference_period=period, match_method='ISIN', **kwargs)
    db.add(row)
    return row


def prices(db, sid, rows):
    db.add_all([NavHistory(scheme_id=sid, date=date.fromisoformat(day), nav=Decimal(value)) for day, value in rows])


def tri(db, key, rows):
    db.add_all([BenchmarkIndexHistory(index_name=key, return_type=BenchmarkReturnType.TRI,
                                    date=date.fromisoformat(day), value=Decimal(value)) for day, value in rows])


@pytest.fixture
def fund(db_session):
    db = db_session
    data = [
        (101, 'Flexi Cap', 'Equity Scheme - Flexi Cap Fund', 'Asha Rao', date(2025,12,8)),
        (102, 'Large Cap', 'Equity Scheme - Large Cap Fund', 'Ms. Asha  Rao', date(2024,12,8)),
        (103, 'Liquid', 'Debt Scheme - Liquid Fund', 'ASHA RAO', date(2024,12,8)),
        (104, 'Focused', 'Equity Scheme - Focused Fund', 'Asha Rao', date(2026,6,8)),
        (105, 'Balanced', 'Hybrid Scheme - Balanced Hybrid Fund', 'Asha Rao', None),
        (106, 'Mid Cap', 'Equity Scheme - Mid Cap Fund', 'Asha Rao', date(2022,1,3)),
    ]
    for number, name, category, manager, since in data:
        scheme = add_scheme(db, number, f'Meridian {name} Fund', category)
        add_manager(db, scheme.id, manager, since, date(2026,6,30) if number == 106 else PERIOD,
                    role='Fund Manager' if number == 101 else None)
    add_manager(db, SID, 'Vikram Shah', date(2026,3,8), role='Assistant Fund Manager', sequence_order=1)
    add_manager(db, SID, 'Old Mgr', date(2020,1,1), date(2026,9,30))
    prices(db, SID, [('2025-12-08','100'), ('2026-03-08','104'), ('2026-12-08','112')])
    prices(db, UUID(int=102), [('2024-12-08','100'), ('2026-12-08','121')])
    prices(db, UUID(int=103), [('2024-12-08','100'), ('2026-12-08','106.09')])
    prices(db, UUID(int=104), [('2026-06-08','100'), ('2026-12-08','103')])
    tri(db, 'nifty_500', [('2025-12-08','30000'), ('2026-12-08','32400')])
    tri(db, 'nifty_100', [('2024-12-08','20000'), ('2026-12-08','22898')])
    db.add(SchemeFacts(scheme_id=SID, extraction_status='extracted', as_of=PERIOD,
                       manager_quals=[{'name':'Asha Rao', 'qualifications':'MBA (Finance); CFA'}]))
    db.flush()
    return db


def payload(db, sid=SID):
    from app.services.explore.manager import manager_section
    return manager_section(db, sid, now=NOW).model_dump(mode='json')


def records(db):
    return payload(db)['managers'][0]['track_record']


def test_tenure_computed(fund):
    result = payload(fund)
    assert [m['tenure_years'] for m in result['managers']] == ['1.0', '0.8']
    assert [r['tenure_years'] for r in records(fund)] == ['1.0','2.0','2.0','0.5',None]
    fund.query(SchemeFundManager).filter_by(scheme_id=SID, manager_name='Asha Rao').update({'managing_since':date(2027,1,1)})
    row = records(fund)[0]
    assert (row['tenure_years'], row['reason']) == ('0.0','tenure_not_started')


def test_other_funds_return_vs_benchmark(fund):
    assert payload(fund)['managers'][0]['other_funds_count'] == 4
    assert [(r['name'],r['fund_return_pct'],r['benchmark_return_pct'],r['excess_pts']) for r in records(fund)] == [
        ('Meridian Flexi Cap Fund','12.0000','8.0000','4.0000'),
        ('Meridian Large Cap Fund','10.0000','7.0000','3.0000'),
        ('Meridian Liquid Fund','3.0000',None,None),
        ('Meridian Focused Fund',None,None,None), ('Meridian Balanced Fund',None,None,None)]


def test_no_manager_rows_reason(fund):
    fund.query(SchemeFundManager).delete()
    assert payload(fund) == {'status':'unavailable','reason':'no_manager_data'}


def test_no_photo_or_social_fields(fund):
    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                assert not any(word in key.casefold() for word in ('photo','image','avatar','linkedin','twitter','social','bio'))
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(payload(fund))


def test_stale_scheme_excluded_and_left_manager_not_counted(fund):
    add_manager(fund, UUID(int=102), 'Someone Else', date(2026,1,1), date(2026,11,30))
    fund.flush()
    assert payload(fund)['managers'][0]['other_funds_count'] == 3
    assert not {str(UUID(int=102)), str(UUID(int=106))} & {r['scheme_id'] for r in records(fund)}


def test_name_normalisation_joins_variants(fund):
    different = add_scheme(fund, 203, 'Different Manager Fund')
    add_manager(fund, different.id, 'Asha Rane')
    fund.flush()
    assert payload(fund)['managers'][0]['other_funds_count'] == 4


def test_normalise_manager_name_cases():
    from app.services.explore.manager import normalise_manager_name
    assert [normalise_manager_name(n) for n in ['Ms. Asha  Rao','ASHA RAO','Asha Rao']] == ['asha rao'] * 3
    assert normalise_manager_name('Dr. A. B. Rao') == 'a b rao'
    assert normalise_manager_name('Shri \u00c9mile_Rao2') == '\u00e9mile rao2'


def test_each_fund_counted_once(fund):
    twin = add_scheme(fund, 202, 'Large Regular', family_key='102', plan_type=SchemePlanType.REGULAR)
    add_manager(fund, twin.id)
    prices(fund, twin.id, [('2024-12-08','100'), ('2026-12-08','144')])
    fund.flush()
    assert payload(fund)['managers'][0]['other_funds_count'] == 4
    assert records(fund)[1]['scheme_id'] == str(UUID(int=102))


def test_idcw_page_uses_growth_nav_and_family_rows(fund):
    twin = add_scheme(fund, 201, 'Meridian Flexi Cap Fund', family_key='101', option_kind='idcw_payout')
    prices(fund, twin.id, [('2025-12-08','100'),('2026-12-08','50')])
    fund.flush()
    expected = payload(fund)
    expected['scheme_id'] = str(twin.id)
    for manager in expected['managers']:
        manager['track_record'][0]['scheme_id'] = str(twin.id)
    assert payload(fund, twin.id) == expected


def test_window_clipped_to_first_price(fund):
    fund.query(NavHistory).filter_by(scheme_id=UUID(int=102)).delete()
    fund.query(BenchmarkIndexHistory).filter_by(index_name='nifty_100').delete()
    prices(fund, UUID(int=102), [('2025-12-08','100'),('2026-12-08','112')])
    tri(fund, 'nifty_100', [('2025-12-08','25000'),('2026-12-08','27500')])
    fund.flush()
    row = records(fund)[1]
    assert (row['window_clipped'],row['window_start'],row['window_end']) == (True,'2025-12-08','2026-12-08')
    assert (row['fund_return_pct'],row['benchmark_return_pct'],row['excess_pts']) == ('12.0000','10.0000','2.0000')


def test_short_window_never_annualised(fund):
    row = records(fund)[3]
    assert row['reason'] == 'tenure_under_1_year'
    assert row['window_start'] == '2026-06-08'
    assert row['fund_return_pct'] is row['benchmark_return_pct'] is row['excess_pts'] is None


def test_benchmark_history_short(fund):
    fund.query(BenchmarkIndexHistory).filter_by(index_name='nifty_500', date=date(2025,12,8)).delete()
    row = records(fund)[0]
    assert (row['fund_return_pct'],row['benchmark_return_pct'],row['reason']) == ('12.0000',None,'benchmark_history_short')


def test_benchmark_stale(fund):
    fund.query(BenchmarkIndexHistory).filter_by(index_name='nifty_500',date=NOW.date()).update({'date':date(2026,11,28)})
    row = records(fund)[0]
    assert (row['fund_return_pct'],row['benchmark_return_pct'],row['reason']) == ('12.0000',None,'benchmark_stale')


def test_no_price_history(fund):
    fund.query(NavHistory).filter_by(scheme_id=UUID(int=103)).delete()
    row = records(fund)[2]
    assert row['fund_return_pct'] is None and row['reason'] == 'no_price_history'


def test_qualifications_cases(fund):
    managers = payload(fund)['managers']
    assert managers[0]['qualifications'] == 'MBA (Finance); CFA'
    assert managers[1]['qualifications_reason'] == 'not_in_factsheet'
    facts = fund.get(SchemeFacts, SID)
    facts.extraction_status = 'no_source'
    fund.flush()
    assert payload(fund)['managers'][0]['qualifications_reason'] == 'no_source'
    fund.delete(facts)
    fund.flush()
    assert payload(fund)['managers'][0]['qualifications_reason'] == 'no_source'


def test_role_verbatim_never_invented(fund):
    fund.query(SchemeFundManager).filter_by(scheme_id=SID,manager_name='Asha Rao').update({'role':None})
    assert payload(fund)['managers'][0]['role'] is None


def test_track_record_capped_at_8_keeps_this_fund(fund):
    for i in range(7):
        scheme = add_scheme(fund, 300+i, f'Additional Fund {i}')
        add_manager(fund, scheme.id, since=date(2020,1,1))
    fund.flush()
    manager = payload(fund)['managers'][0]
    assert manager['other_funds_count'] == 11
    assert len(manager['track_record']) == 8 and manager['track_record'][0]['is_this_fund']


def test_main_period_uses_latest_rows_only(fund):
    assert [m['name'] for m in payload(fund)['managers']] == ['Asha Rao','Vikram Shah']


def test_family_fallback_for_manager_rows(fund):
    twin = add_scheme(fund, 201, 'Regular', family_key='101', plan_type=SchemePlanType.REGULAR)
    fund.query(SchemeFundManager).filter_by(scheme_id=SID).update({'scheme_id':twin.id})
    assert payload(fund)['status'] == 'ready'


def test_unknown_scheme_404(fund):
    with pytest.raises(HTTPException) as error:
        payload(fund, UID)
    assert error.value.status_code == 404 and error.value.detail == 'Scheme not found.'


def test_no_float_and_no_write(fund):
    seen = []
    def before_flush(session, *_):
        seen.append((list(session.new),list(session.dirty),list(session.deleted)))
    event.listen(fund, 'before_flush', before_flush)
    try:
        result = payload(fund)
        fund.flush()
        assert seen == [] and not fund.new and not fund.dirty and not fund.deleted
    finally:
        event.remove(fund, 'before_flush', before_flush)
    def walk(value):
        assert not isinstance(value, float)
        for child in value.values() if isinstance(value,dict) else value if isinstance(value,list) else []:
            walk(child)
    walk(result)
    import re
    assert not re.search(r'\bfloat\b', (Path(__file__).parents[3] / 'app/services/explore/manager.py').read_text())


def test_golden_payload(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text())
