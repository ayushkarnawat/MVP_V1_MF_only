from datetime import date
from decimal import Decimal as D
from uuid import UUID

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.models.reference import DisclosureBatch, SchemeHolding, SchemeHoldingHistory
from app.services.analytics.scorer_v2.inputs import SeriesBundle
from app.services.analytics.scorer_v2.persist import WriteSummary
from app.services.analytics.scorer_v2.report import input_status, sanity_report
from app.services.analytics.scorer_v2.universe import PeerGroup, SchemeRef
from scripts import scorer_v2_input_check as check

MONTH = date(2026, 11, 30)


def sample(count=1):
    refs = [SchemeRef(UUID(int=i+1), str(i+1), 'DIRECT', 85) for i in range(count)]
    group = PeerGroup('Equity Scheme - Large Cap Fund', 'DIRECT', refs, [], 'none', {})
    bundle = SeriesBundle([MONTH] * 85, {ref.scheme_id: [D(100)] * 85 for ref in refs},
                          [D(100)] * 85, D('.06'), {ref.scheme_id: D(20) for ref in refs},
                          D(20), {ref.scheme_id: D(1) for ref in refs}, D('.06'))
    return group, bundle


def test_input_check_reports_each_input_pass_fail():
    group, bundle = sample()
    good = input_status(group, bundle, set())
    assert set(good['inputs']) == {'nav_85', 'tri', 'risk_free', 'fund_pe', 'index_pe', 'ter'}
    assert all(row['status'] == 'PASS' for row in good['inputs'].values())
    bundle.nav[group.full[0].scheme_id][-1] = None
    bundle.bench[-1] = None
    bundle.rf_annual = bundle.pe_bench_3m = None
    bundle.pe_fund_3m[group.full[0].scheme_id] = None
    bundle.ter[group.full[0].scheme_id] = None
    bad = input_status(group, bundle, {group.full[0].scheme_id})
    assert all(row['status'] == 'FAIL' for row in bad['inputs'].values())
    assert bad['no_holdings'] == 1


def test_report_lists_count_differences_over_1():
    group, _ = sample(22)
    summary = WriteSummary(MONTH, 0, 0, 3, {}, [], [])
    report = sanity_report([group], [], summary)
    assert report['peer_counts'][0]['expected'] == 24
    assert report['differences_over_1'][0]['actual'] == 22
    assert report['rows_held'] == 3
    group.full.append(SchemeRef(UUID(int=30), '30', 'DIRECT', 85))
    assert not any(row['category'] == group.category_key and row['plan'] == group.plan_type
                   for row in sanity_report([group], [], summary)['differences_over_1'])


def test_report_is_read_only(monkeypatch, capsys):
    group, bundle = sample()
    engine = create_engine('sqlite://')
    for model in (DisclosureBatch, SchemeHolding, SchemeHoldingHistory):
        model.__table__.create(engine)
    statements = []
    event.listen(engine, 'before_cursor_execute', lambda conn, cursor, statement, *args: statements.append(statement))
    calls = []
    def universe(db, month):
        calls.append(month)
        return [group]
    monkeypatch.setattr(check, 'build_universe', universe)
    monkeypatch.setattr(check, 'load_inputs', lambda *_: bundle)
    with Session(engine) as db:
        monkeypatch.setattr(db, 'commit', lambda: (_ for _ in ()).throw(AssertionError('commit')))
        assert check.run(db, MONTH) == 0
    assert calls == [MONTH, date(2026, 10, 31), date(2026, 9, 30)]
    assert all(statement.lstrip().upper().startswith('SELECT') for statement in statements)
    assert capsys.readouterr().out.count('INPUT_CHECK') == 3
    engine.dispose()


def test_input_check_empty_universe_is_failure(monkeypatch, capsys):
    monkeypatch.setattr(check, 'build_universe', lambda *_: [])
    engine = create_engine('sqlite://')
    with Session(engine) as db:
        assert check.run(db, MONTH) == 1
    assert 'FAIL' in capsys.readouterr().out
    engine.dispose()


def test_diagnostic_small_group_recovers_full_peers_without_unknown_plan():
    from app.services.analytics.scorer_v2.report import diagnostic_group, full_nav_count
    group, bundle = sample(4)
    group.not_scored = {ref.scheme_id: 'not_scored.small_group' for ref in group.full}
    group.not_scored[UUID(int=99)] = 'not_scored.plan_unknown'
    group.full = []
    diagnostic = diagnostic_group(group)
    assert len(diagnostic.full) == 4
    assert full_nav_count(diagnostic, bundle) == 4
    assert group.full == []


def test_relpe_band_and_flags_report():
    from app.services.analytics.scorer_v2.pipeline import FundResult
    group, _ = sample(2)
    rows = [FundResult(ref.scheme_id, 'FULL', {'relpe': value}, {}, D(70), 'Good',
                       1, 24, ['DATA_INCOMPLETE:ter'], {}, None)
            for ref, value in zip(group.full, (D('.8'), D('1.4')))]
    report = sanity_report([group], rows, WriteSummary(MONTH, 2, 2, 0, {}, [], []))
    assert report['RelPE'] == {'min': '0.8', 'median': '1.1', 'max': '1.4'}
    assert report['band_spread'][0]['bands'] == {'Good': 2}
    assert report['flags_by_component'] == {'DATA_INCOMPLETE:ter': 2}


def test_report_lists_renamed_funds_with_short_history():
    from app.models.reference import NavHistory, Scheme
    from app.services.analytics.scorer_v2.report import renamed_short_history
    engine = create_engine('sqlite://')
    Scheme.__table__.create(engine)
    NavHistory.__table__.create(engine)
    group, _ = sample()
    with Session(engine) as db:
        db.add(Scheme(id=group.full[0].scheme_id, amfi_code='100001',
                      name='Cedar Growth (Formerly Pine Growth)', amc_name='Cedar',
                      sebi_category=group.category_key))
        db.add(NavHistory(scheme_id=group.full[0].scheme_id, date=date(2021, 1, 1), nav=D(100)))
        db.commit()
        rows = renamed_short_history(db, [group], MONTH)
        assert rows == [{'scheme_id': str(group.full[0].scheme_id),
                         'name': 'Cedar Growth (Formerly Pine Growth)', 'first_nav': '2021-01-01'}]
    engine.dispose()
