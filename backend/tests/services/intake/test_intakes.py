import io
from importlib.util import find_spec
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser
from app.models.pipelines import PipelineIntake
from app.services.intake.files import IntakeError, add_file


@pytest.fixture
def context(tmp_path, monkeypatch):
    monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', raising=False)
    monkeypatch.setattr(settings, 'intake_file_dir', str(tmp_path / 'files'))
    engine = create_engine(f'sqlite:///{tmp_path / "intakes.db"}')
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminAuditLog.__table__, PipelineIntake.__table__])
    with Session(engine) as db:
        admin = AdminUser(email='invented@example.test', name='Invented Admin', role='owner', status='active')
        db.add(admin)
        db.commit()
        yield db, admin
    engine.dispose()


def start(context, **overrides):
    from app.services.intake import intakes
    values = dict(kind='holdings', amc_name='HDFC Mutual Fund', period=date(2026, 11, 30), source='admin_drop')
    values.update(overrides)
    return intakes.start(*context, **values)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    if find_spec('app.services.intake.intakes') is None:
        return
    from app.services.intake import intakes
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 22, 12, tzinfo=timezone.utc).astimezone(tz)
    monkeypatch.setattr(intakes, 'datetime', Clock)


@pytest.mark.parametrize('kind', ['holdings', 'factsheet'])
def test_starting_twice_returns_the_same_active_intake(context, kind):
    from app.services.intake import intakes
    first, created = start(context, kind=kind)
    assert created and first.status == 'open' and first.created_by == context[1].id
    second, created = start(context, kind=kind, source='admin_collect')
    assert not created and second.id == first.id and second.source == 'admin_drop'
    assert intakes.get(context[0], first.id).id == first.id


@pytest.mark.parametrize('overrides', [
    {'kind': 'unknown'}, {'amc_name': 'Invented Unregistered Fund'},
    {'period': date(2026, 11, 29)}, {'period': date(2026, 12, 31)},
    {'period': date(2025, 10, 31)}, {'source': 'unknown'},
])
def test_invalid_intake_is_refused_without_writes(context, overrides):
    with pytest.raises(IntakeError, match='^invalid_intake$'):
        start(context, **overrides)
    assert context[0].scalars(select(PipelineIntake)).all() == []


@pytest.mark.parametrize('kind', ['holdings', 'factsheet'])
def test_house_without_reader_is_refused(context, monkeypatch, kind):
    from dataclasses import replace
    from app.services.analytics import fund_manager_resolvers as fr, portfolio_disclosure_resolvers as hr
    registry = hr.AMC_DISCLOSURE_RESOLVERS if kind == 'holdings' else fr.AMC_RESOLVERS
    field = 'file_shape' if kind == 'holdings' else 'layout'
    monkeypatch.setitem(registry, 'HDFC Mutual Fund', replace(registry['HDFC Mutual Fund'], **{field: None}))
    with pytest.raises(IntakeError, match='^invalid_intake$'):
        start(context, kind=kind)


def test_thirteen_month_boundary_and_new_intake_after_cancel(context):
    from app.services.intake import intakes
    first, _ = start(context, period=date(2025, 11, 30))
    intakes.cancel(*context, first)
    second, created = start(context, period=date(2025, 11, 30))
    assert created and second.id != first.id


def test_unique_index_race_returns_the_winning_intake(context, monkeypatch):
    db, admin = context
    real_flush = db.flush
    winner = []
    def race(*args, **kwargs):
        if not winner and any(isinstance(row, PipelineIntake) for row in db.new):
            with Session(db.bind) as other:
                row = PipelineIntake(kind='holdings', amc_name='HDFC Mutual Fund',
                    period=date(2026, 11, 30), source='extension', created_by=admin.id)
                other.add(row)
                other.commit()
                winner.append(row.id)
        return real_flush(*args, **kwargs)
    monkeypatch.setattr(db, 'flush', race)
    row, created = start(context)
    assert not created and row.id == winner[0] and row.source == 'extension'
    assert len(db.scalars(select(PipelineIntake)).all()) == 1


def test_missing_intake_has_the_not_found_code(context):
    from app.services.intake import intakes
    with pytest.raises(IntakeError, match='^intake_not_found$'):
        intakes.get(context[0], 999)


@pytest.mark.parametrize('status', ['open', 'ready', 'needs_look'])
def test_cancel_removes_stored_files_and_audits_once(context, status):
    from app.services.intake import intakes
    from app.services.intake.files import _storage
    db, admin = context
    intake, _ = start(context)
    add_file(db, intake, name='invented.xls', stream=io.BytesIO(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'),
             page_url=None, device_id=None)
    key = intake.files[0]['key']
    intake.status = status
    db.commit()
    intakes.cancel(db, admin, intake)
    intakes.cancel(db, admin, intake)
    assert intake.status == 'cancelled' and intake.files == []
    with pytest.raises(FileNotFoundError):
        _storage().read(key)
    audits = db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == 'pipelines.intake_cancelled')).all()
    assert len(audits) == 1 and audits[0].target == str(intake.id) and audits[0].actor_id == admin.id


@pytest.mark.parametrize('status', ['checking', 'saved', 'removed'])
def test_cancel_refuses_busy_or_closed_intake(context, status):
    from app.services.intake import intakes
    row, _ = start(context)
    row.status = status
    context[0].commit()
    with pytest.raises(IntakeError, match='^intake_closed$'):
        intakes.cancel(*context, row)
    assert row.status == status


def test_cancel_commit_failure_preserves_files(context, monkeypatch):
    from app.services.intake import intakes
    from app.services.intake.files import _storage
    db, admin = context
    row, _ = start(context)
    data = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
    add_file(db, row, name='invented.xls', stream=io.BytesIO(data), page_url=None, device_id=None)
    key = row.files[0]['key']
    def fail():
        raise RuntimeError('invented commit failure')
    monkeypatch.setattr(db, 'commit', fail)
    with pytest.raises(RuntimeError, match='invented commit failure'):
        intakes.cancel(db, admin, row)
    assert row.status == 'open' and len(row.files) == 1 and _storage().read(key) == data
