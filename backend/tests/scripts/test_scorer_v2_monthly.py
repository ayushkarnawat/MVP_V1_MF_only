from contextlib import nullcontext
from datetime import date, datetime, timezone
from decimal import Decimal as D
from unittest.mock import Mock
from uuid import UUID

import pytest

from app.services.admin.job_catalog import CATALOG
from app.services.analytics.scorer_v2.persist import WriteSummary
from app.services.analytics.scorer_v2.inputs import TerValue
from app.services.analytics.scorer_v2.pipeline import FundResult
from app.services.analytics.scorer_v2.universe import PeerGroup, SchemeRef
from scripts.jobs import scorer_v2_monthly as job

MONTH = date(2026, 11, 30)


@pytest.fixture
def setup(monkeypatch):
    groups = [PeerGroup('Equity Scheme - Large Cap Fund', plan,
                        [SchemeRef(UUID(int=i), str(i), plan, 85)], [], 'none', {})
              for i, plan in enumerate(('DIRECT', 'REGULAR'), 1)]
    rows = [FundResult(g.full[0].scheme_id, 'FULL', {'relpe': D('1.2')}, {},
                       D(70), 'Good', 1, 24, ['DATA_INCOMPLETE:pe'], {}, None) for g in groups]
    db = Mock()
    db.begin_nested.side_effect = lambda: nullcontext()
    monkeypatch.setattr(job, 'build_universe', lambda *_: groups)
    monkeypatch.setattr(job, 'load_inputs', lambda *_: object())
    monkeypatch.setattr(job, 'score_group', lambda group, *_: [rows[groups.index(group)]])
    writer = Mock(return_value=WriteSummary(MONTH, 2, 2, 0, {}, [], []))
    monkeypatch.setattr(job, 'write_month', writer)
    monkeypatch.setattr(job, 'renamed_short_history', lambda *_: [])
    monkeypatch.setattr(job, '_latest_ters', lambda db, ids, as_of: {
        sid: TerValue(D('0.70'), MONTH, False) for sid in ids
    }, raising=False)
    return db, groups, rows, writer


def test_default_as_of_is_previous_month_end_ist():
    assert job.default_as_of(datetime(2026, 11, 30, 20, tzinfo=timezone.utc)) == MONTH
    assert job.default_as_of(datetime(2026, 11, 30, 18, tzinfo=timezone.utc)) == date(2026, 10, 31)
    assert job.default_as_of(datetime(2027, 1, 1, tzinfo=timezone.utc)) == date(2026, 12, 31)


def test_one_failing_group_does_not_block_others_and_exit_code_nonzero(setup, monkeypatch, capsys, caplog):
    db, groups, rows, writer = setup
    def score(group, *_):
        if group == groups[0]:
            raise ValueError('invented group failure')
        return [rows[1]]
    monkeypatch.setattr(job, 'score_group', score)
    assert job.run(db, MONTH) == 1
    assert writer.call_count == 1
    assert writer.call_args.args == (db, MONTH, [rows[1]])
    assert writer.call_args.kwargs['exclude_groups'] == {(groups[0].category_key, 'DIRECT')}
    db.commit.assert_called_once()
    assert 'DIRECT' in capsys.readouterr().out
    assert 'SCORER_V2_ALERT group_failed=' in caplog.text


@pytest.mark.parametrize('held', [0, 2])
def test_alert_line_printed_only_when_held(setup, held, caplog):
    db, _, _, writer = setup
    writer.return_value.held = held
    assert job.run(db, MONTH) == 0
    assert ('SCORER_V2_ALERT held=2' in caplog.text) == bool(held)


def test_gaps_alert_line(setup, caplog, capsys):
    db, _, _, writer = setup
    writer.return_value.gaps = [('Equity Scheme - Large Cap Fund', MONTH)]
    assert job.run(db, MONTH) == 0
    assert 'SCORER_V2_ALERT gaps=1' in caplog.text
    assert 'Equity Scheme - Large Cap Fund:2026-11-30' in capsys.readouterr().out


def test_risk_free_missing_alert_and_nonzero_exit(setup, monkeypatch, caplog):
    db, groups, _, writer = setup
    original = job.score_group
    def score(group, *args):
        if group == groups[1]:
            raise ValueError('risk-free input missing for scoring run')
        return original(group, *args)
    monkeypatch.setattr(job, 'score_group', score)
    assert job.run(db, MONTH) == 1
    writer.assert_not_called()
    db.commit.assert_not_called()
    assert caplog.text.count('SCORER_V2_ALERT risk_free_missing') == 1


def test_dry_run_prints_summary_writes_nothing(setup, capsys):
    db, _, _, writer = setup
    db.commit.side_effect = AssertionError('dry run committed')
    assert job.run(db, MONTH, dry_run=True) == 0
    assert writer.call_args.kwargs['dry_run'] is True
    db.commit.assert_not_called()
    output = capsys.readouterr().out
    assert 'JOB_SUMMARY' in output and 'DRY_RUN_REPORT' in output
    assert 'RelPE' in output and 'DATA_INCOMPLETE:pe' in output


def test_catalog_entry_registered_with_name_and_schedule():
    spec = next(row for row in CATALOG if row.name == 'scorer-v2-monthly')
    assert (spec.schedule, spec.expected_minutes, spec.display_name) == ('0 8 22 * *', 30, 'Scorer V2 monthly')
    assert spec.argv == ('scripts/jobs/scorer_v2_monthly.py',)


def test_invalid_as_of_rejected():
    with pytest.raises(SystemExit) as error:
        job.main(['--as-of', '2026-11-29'])
    assert error.value.code == 2


def test_partial_run_preserves_failed_group_held_rows(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.models.enums import SchemePlanType
    from app.models.reference import FundScoreV2, Scheme
    from app.services.analytics.scorer_v2 import persist
    engine = create_engine('sqlite://')
    Scheme.__table__.create(engine)
    FundScoreV2.__table__.create(engine)
    category = 'Equity Scheme - Large Cap Fund'
    group = PeerGroup(category, 'DIRECT', [], [], 'none', {})
    row = FundResult(UUID(int=1), 'FULL', {}, {}, D(60), 'Good', 1, 24, [], {}, None)
    with Session(engine) as db:
        db.add(Scheme(id=row.scheme_id, amfi_code='100001', name='Cedar Growth', amc_name='Cedar',
                      sebi_category=category, plan_type=SchemePlanType.DIRECT))
        db.commit()
        persist.write_month(db, date(2026, 10, 31), [row])
        row.score = D(80)
        persist.write_month(db, MONTH, [row])
        db.commit()
        monkeypatch.setattr(job, 'build_universe', lambda *_: [group])
        monkeypatch.setattr(job, 'load_inputs', lambda *_: (_ for _ in ()).throw(ValueError('invented failure')))
        assert job.run(db, MONTH) == 1
        saved = db.get(FundScoreV2, (row.scheme_id, MONTH))
        assert saved is not None and saved.status == 'HELD' and saved.score == 80
    engine.dispose()


def test_dry_run_real_persistence_issues_only_selects(monkeypatch):
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import Session
    from app.models.enums import SchemePlanType
    from app.models.reference import FundScoreV2, NavHistory, Scheme, SchemeTer
    engine = create_engine('sqlite://')
    Scheme.__table__.create(engine)
    FundScoreV2.__table__.create(engine)
    NavHistory.__table__.create(engine)
    SchemeTer.__table__.create(engine)
    ref = SchemeRef(UUID(int=1), '100001', 'DIRECT', 85)
    group = PeerGroup('Equity Scheme - Large Cap Fund', 'DIRECT', [ref], [], 'none', {})
    row = FundResult(ref.scheme_id, 'FULL', {}, {}, D(70), 'Good', 1, 24, [], {}, None)
    with Session(engine) as db:
        db.add(Scheme(id=ref.scheme_id, amfi_code='100001', name='Cedar Growth', amc_name='Cedar',
                      sebi_category=group.category_key, plan_type=SchemePlanType.DIRECT))
        db.commit()
        monkeypatch.setattr(db, 'commit', lambda: (_ for _ in ()).throw(AssertionError('commit')))
        statements = []
        event.listen(engine, 'before_cursor_execute', lambda conn, cursor, statement, *args: statements.append(statement))
        monkeypatch.setattr(job, 'build_universe', lambda *_: [group])
        monkeypatch.setattr(job, 'load_inputs', lambda *_: object())
        monkeypatch.setattr(job, 'score_group', lambda *_: [row])
        assert job.run(db, MONTH, dry_run=True) == 0
        assert all(sql.lstrip().split()[0] in {'SELECT', 'SAVEPOINT', 'RELEASE'} for sql in statements)
        assert db.get(FundScoreV2, (ref.scheme_id, MONTH)) is None
    engine.dispose()


@pytest.mark.parametrize('fresh,dry_run', [(49, False), (50, False), (49, True)])
def test_ter_coverage_hold_boundary_and_dry_run(fresh, dry_run, monkeypatch, caplog, capsys):
    from sqlalchemy import create_engine, event, select
    from sqlalchemy.orm import Session
    from app.models.enums import SchemePlanType
    from app.models.reference import FundScoreV2, NavHistory, Scheme, SchemeTer
    from app.services.analytics.scorer_v2.persist import write_month

    engine = create_engine('sqlite://')
    for model in (Scheme, FundScoreV2, NavHistory, SchemeTer):
        model.__table__.create(engine)
    refs = [SchemeRef(UUID(int=i), str(100000+i), 'DIRECT', 85) for i in range(1, 101)]
    group = PeerGroup('Equity Scheme - Large Cap Fund', 'DIRECT', refs, [], 'none', {})
    rows = [FundResult(r.scheme_id, 'FULL', {}, {}, D(70), 'Good', 100, 24, [], {}, None)
            for r in refs]
    with Session(engine) as db:
        db.add_all([Scheme(id=r.scheme_id, amfi_code=r.amfi_code, name='Cedar Growth',
                           amc_name='Cedar', sebi_category=group.category_key,
                           plan_type=SchemePlanType.DIRECT) for r in refs])
        db.add_all([SchemeTer(scheme_id=r.scheme_id,
                             reference_period=MONTH if i < fresh else date(2026, 10, 1),
                             ter_value=D('0.70')) for i, r in enumerate(refs)])
        db.flush()
        write_month(db, date(2026, 10, 31), rows)
        db.commit()
        monkeypatch.setattr(job, 'build_universe', lambda *_: [group])
        monkeypatch.setattr(job, 'load_inputs', lambda *_: object())
        monkeypatch.setattr(job, 'score_group', lambda *_: rows)
        monkeypatch.setattr(job, 'renamed_short_history', lambda *_: [])
        statements = []
        event.listen(engine, 'before_cursor_execute',
                     lambda conn, cursor, sql, *args: statements.append(sql))
        assert job.run(db, MONTH, dry_run=dry_run) == (1 if fresh == 49 and not dry_run else 0)
        output = capsys.readouterr().out
        if dry_run:
            assert '"ter_share": "0.49"' in output
            assert 'ter_missing' not in caplog.text
        elif fresh == 49:
            assert 'SCORER_V2_ALERT ter_missing share=0.49' in caplog.text
        saved = list(db.scalars(select(FundScoreV2)))
        previous = [r for r in saved if r.as_of == date(2026, 10, 31)]
        assert len(previous) == 100
        assert all(r.status == 'PUBLISHED' and r.score == D(70) for r in previous)
        current = [r for r in saved if r.as_of == MONTH]
        assert len(current) == (100 if fresh == 50 and not dry_run else 0)
        if fresh == 49:
            assert all(sql.lstrip().split()[0] in {'SELECT', 'SAVEPOINT', 'RELEASE'}
                       for sql in statements)
    engine.dispose()
