from copy import deepcopy
from datetime import date, datetime, timezone
from decimal import Decimal as D
from uuid import UUID

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.models.reference import FundScoreV2, Scheme
from app.models.enums import SchemePlanType
from app.services.analytics.scorer_v2 import persist
from app.services.analytics.scorer_v2.pipeline import FundResult
from app.services.explore.score_config import METHODOLOGY_VERSION

MONTH = date(2026, 11, 30)
BEFORE = date(2026, 10, 31)
CLOCK = datetime(2026, 12, 9, tzinfo=timezone.utc)


@pytest.fixture
def db(monkeypatch):
    engine = create_engine('sqlite:///:memory:')
    Scheme.__table__.create(engine)
    FundScoreV2.__table__.create(engine)
    with Session(engine) as session:
        session.add(Scheme(id=UUID(int=1), amfi_code='100001', name='Cedar Growth', amc_name='Cedar',
                           sebi_category='Equity Scheme - Large Cap Fund', plan_type=SchemePlanType.DIRECT))
        session.commit()
        monkeypatch.setattr(persist, '_now', lambda: CLOCK)
        yield session
    engine.dispose()


def result(score='70', **changes):
    values = dict(scheme_id=UUID(int=1), tier='FULL', raw={'median': D('.12'), 'ter': D('1.2')},
                  comps={'p_median': D(80)}, score=D(score) if score is not None else None,
                  band='Good' if score is not None else None, rank=1, peer_count=10,
                  flags=[], display_only={'max_drawdown': '-10.0'}, not_scored_reason=None)
    values.update(changes)
    return FundResult(**values)


def previous(db, score='60'):
    persist.write_month(db, BEFORE, [result(score)])
    db.commit()


def stored(db):
    db.expire_all()
    return db.get(FundScoreV2, (UUID(int=1), MONTH))


def test_first_month_publishes_everything(db):
    summary = persist.write_month(db, MONTH, [result()])
    row = stored(db)
    assert (summary.rows, summary.published, summary.held) == (1, 1, 0)
    assert row.status == 'PUBLISHED' and row.published_at.replace(tzinfo=timezone.utc) == CLOCK
    assert row.amfi_code == '100001' and row.plan_type == 'DIRECT'
    assert row.methodology_version == METHODOLOGY_VERSION
    assert row.p_median == 80 and row.median == D('.12')


@pytest.mark.parametrize('score,status', [('75', 'PUBLISHED'), ('75.1', 'HELD')])
def test_move_boundary(db, score, status):
    previous(db)
    summary = persist.write_month(db, MONTH, [result(score)])
    row = stored(db)
    assert row.status == status
    if status == 'HELD':
        assert row.held_reason == 'moved +15.1 points' and row.published_at is None
        assert summary.held_funds == [(UUID(int=1), D(60), D(score))]


def test_rerun_is_idempotent_row_for_row(db):
    persist.write_month(db, MONTH, [result()])
    row = stored(db)
    first = {c.name: deepcopy(getattr(row, c.name)) for c in FundScoreV2.__table__.columns}
    persist.write_month(db, MONTH, [result()])
    assert {c.name: getattr(stored(db), c.name) for c in FundScoreV2.__table__.columns} == first
    assert len(db.scalars(select(FundScoreV2)).all()) == 1


@pytest.mark.parametrize('status,reason', [('PUBLISHED', None), ('HELD', 'owner_kept')])
def test_rerun_never_flips_published_or_kept_row(db, status, reason):
    persist.write_month(db, MONTH, [result()])
    row = stored(db)
    row.status, row.held_reason = status, reason
    db.flush()
    persist.write_month(db, MONTH, [result('20')])
    assert stored(db).score == 70 and stored(db).status == status


def test_rerun_rewrites_held_row_when_score_changes(db):
    previous(db)
    persist.write_month(db, MONTH, [result('80')])
    persist.write_month(db, MONTH, [result('81')])
    assert stored(db).status == 'HELD' and stored(db).score == 81
    assert stored(db).held_reason == 'moved +21.0 points'


def test_identical_held_rerun_preserves_computed_at(db, monkeypatch):
    previous(db)
    persist.write_month(db, MONTH, [result('80')])
    first = stored(db).computed_at
    monkeypatch.setattr(persist, '_now', lambda: datetime(2026, 12, 10, tzinfo=timezone.utc))
    persist.write_month(db, MONTH, [result('80')])
    assert stored(db).computed_at == first


@pytest.mark.parametrize('rows', [[], [result(None, not_scored_reason='not_scored.history_under_3_years')]])
def test_data_gap_creates_held_row_with_null_score(db, rows):
    previous(db)
    summary = persist.write_month(db, MONTH, rows)
    assert stored(db).status == 'HELD' and stored(db).score is None
    assert stored(db).held_reason == 'data_gap'
    assert summary.gaps == [UUID(int=1)] and summary.held == 1


def test_dry_run_writes_nothing_but_returns_summary(db):
    summary = persist.write_month(db, MONTH, [result()], dry_run=True)
    assert summary.rows == summary.published == 1
    assert db.scalars(select(FundScoreV2)).all() == []


def test_not_scored_funds_are_counted_by_reason_not_stored(db):
    summary = persist.write_month(db, MONTH, [result(None, not_scored_reason='too_much_data_missing')])
    assert summary.not_scored == {'too_much_data_missing': 1} and summary.rows == 0
    assert stored(db) is None


def test_provisional_rows_stored_with_tier_provisional_and_null_rank(db):
    persist.write_month(db, MONTH, [result(tier='PROVISIONAL', rank=None, flags=['PROVISIONAL'])])
    assert stored(db).tier == 'PROVISIONAL' and stored(db).rank is None


def test_latest_published_is_baseline_not_latest_held(db):
    previous(db)
    persist.write_month(db, MONTH, [result('80')])
    summary = persist.write_month(db, date(2026, 12, 31), [result('70')])
    assert summary.published == 1


def test_write_does_not_commit_callers_transaction(db):
    persist.write_month(db, MONTH, [result()])
    db.rollback()
    assert stored(db) is None


def test_owner_action_between_read_and_upsert_is_preserved(db):
    previous(db)
    persist.write_month(db, MONTH, [result('80')])
    table = FundScoreV2.__table__
    connection = db.connection()
    def keep(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('INSERT INTO fund_score_v2'):
            conn.execute(table.update().where(table.c.as_of == MONTH).values(held_reason='owner_kept'))
    event.listen(connection, 'before_cursor_execute', keep)
    try:
        persist.write_month(db, MONTH, [result('81')])
    finally:
        event.remove(connection, 'before_cursor_execute', keep)
    assert stored(db).score == 80 and stored(db).held_reason == 'owner_kept'
