import csv
import io
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@pytest.fixture
def context(tmp_path, monkeypatch):
    from app.models.pipelines import PipelineIntake
    from app.config import settings
    monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', raising=False)
    monkeypatch.setattr(settings, 'intake_file_dir', str(tmp_path))
    engine = create_engine('sqlite://')
    PipelineIntake.__table__.create(engine)
    with Session(engine) as db:
        intake = PipelineIntake(kind='holdings', amc_name='Synthetic Mutual Fund',
                                period=date(2026, 11, 30), source='admin_drop', created_by=uuid4())
        db.add(intake)
        db.commit()
        yield db, intake
    engine.dispose()


def upload(context, data, name='fund.xlsx'):
    from app.services.intake.files import add_file
    return add_file(*context, name=name, stream=io.BytesIO(data), page_url=None, device_id=None)


@pytest.mark.parametrize('extra', [0, 1])
def test_sixty_mb_boundary(context, extra):
    from app.services.intake.files import IntakeError
    data = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'0' * (60 * 1024 * 1024 - 8 + extra)
    if extra:
        with pytest.raises(IntakeError, match='file_too_large'):
            upload(context, data)
        assert context[1].files == []
    else:
        assert upload(context, data)[0].size == 60 * 1024 * 1024


def test_renamed_executable_refused(context):
    from app.services.intake.files import IntakeError
    with pytest.raises(IntakeError, match='file_type_not_allowed'):
        upload(context, b'MZ executable')
    assert context[1].files == []


def test_duplicate_stored_once(context):
    from app.services.intake.files import read_file, remove_file
    data = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1test'
    first, duplicate = upload(context, data)
    assert not duplicate
    second, duplicate = upload(context, data, 'other.xlsx')
    assert duplicate and second == first
    assert len(context[1].files) == 1
    assert read_file(context[1], first.sha256) == data
    remove_file(*context, first.sha256)
    assert context[1].files == []


@pytest.mark.parametrize('status', ['checking', 'ready', 'saved'])
def test_upload_status(context, status):
    from app.services.intake.files import IntakeError
    db, intake = context
    intake.status, intake.result = status, {'matched': 1}
    db.commit()
    if status == 'saved':
        with pytest.raises(IntakeError, match='intake_closed'):
            upload(context, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1')
    else:
        upload(context, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1')
        assert intake.status == ('checking' if status == 'checking' else 'open')
        assert intake.result == ({'matched': 1} if status == 'checking' else None)


def test_storage_failure_leaves_no_entry(context, monkeypatch):
    from app.services.intake import files
    def unavailable(*args):
        raise OSError('offline')
    monkeypatch.setattr(files.LocalFileStorage, 'save', unavailable)
    with pytest.raises(files.IntakeError, match='storage_unavailable'):
        upload(context, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1')
    assert context[1].files == []


def test_file_labels_monthly_fixture():
    from app.services.intake.files import file_label
    seen = {}
    with (Path(__file__).parents[2] / 'fixtures/intake/november_2026_names.tsv').open(encoding='utf-8') as source:
        for row in csv.DictReader(source, delimiter='\t'):
            label = file_label(row['november'])
            assert label == file_label(row['december']), row
            labels = seen.setdefault(row['amc_name'], set())
            assert label not in labels
            labels.add(label)
    assert file_label('Monthly_Portfolio_HSBC Small Cap Fund_31Dec2026.xlsx') == 'HSBC Small Cap Fund'
    assert file_label('Fund April 2028 Index 30 November 2026.xlsx') == 'Fund April 2028 Index'
    assert file_label('Series 179 (3652 days) 30 November 2026.xlsx') == 'Series 179 (3652 days)'
    assert file_label('123e4567-e89b-12d3-a456-426614174000.xlsx') == ''


def test_stale_session_keeps_both_uploads(context):
    from app.models.pipelines import PipelineIntake
    from app.services.intake.files import add_file
    db, intake = context
    with Session(db.bind, expire_on_commit=False) as other:
        stale = other.get(PipelineIntake, intake.id)
        assert stale.files == []
        upload(context, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1first')
        add_file(other, stale, name='second.xls', stream=io.BytesIO(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1second'),
                 page_url=None, device_id=None)
        db.refresh(intake)
        assert len(intake.files) == 2


def test_failed_commit_deletes_object_and_records_failed_cleanup(context, monkeypatch):
    from app.services.intake import files
    recorded = []
    def fail(*args, **kwargs):
        raise OSError('synthetic failure')
    monkeypatch.setattr(context[0], 'commit', fail)
    monkeypatch.setattr(files.LocalFileStorage, 'delete', fail)
    monkeypatch.setattr(files, 'record_degraded', lambda **kwargs: recorded.append(kwargs))
    with pytest.raises(OSError, match='synthetic failure'):
        upload(context, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1')
    assert context[1].files == []
    assert recorded[0]['kind'] == 'storage_cleanup_failed'


def test_removed_file_stays_removed_when_storage_fails(context, monkeypatch):
    from app.services.intake import files
    first, _ = upload(context, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1')
    recorded = []
    def fail(*args, **kwargs):
        raise OSError('synthetic failure')
    monkeypatch.setattr(files.LocalFileStorage, 'delete', fail)
    monkeypatch.setattr(files, 'record_degraded', lambda **kwargs: recorded.append(kwargs))
    files.remove_file(*context, first.sha256)
    assert context[1].files == []
    assert recorded[0]['kind'] == 'storage_cleanup_failed'


def test_same_file_sent_again_gets_its_own_object(context):
    from app.services.intake.files import remove_file
    data = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
    first, _ = upload(context, data)
    key = context[1].files[0]['key']
    remove_file(*context, first.sha256)
    upload(context, data)
    assert context[1].files[0]['key'] != key
