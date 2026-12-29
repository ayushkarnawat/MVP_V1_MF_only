from uuid import UUID

import pytest
from sqlalchemy import select

from app.models.enums import ImportStatus
from app.models.imports import Import
from app.services.import_.confirm_people import confirm_people_import
from app.services.import_.deletion import delete_import
from app.services.import_.schemas import PersonConfirmation
from tests.api.import_helpers import family_result
from tests.services.import_.test_confirm_people import _user, _member, _start
from tests.services.import_.test_deletion import _world, FakeStorage


def test_import_without_hook_behaves_as_before(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    monkeypatch.setattr(file_storage.default_file_storage, '_base_dir', tmp_path)
    db = db_session
    user = _user(db)
    member = _member(db, user, 'Invented Owner', pan='ABCDE1234K')
    preview = _start(db, member, family_result([{'name': 'Invented Owner', 'pan': 'ABCDE1234K'}]))
    result = confirm_people_import(db, preview.session_id, user.id,
                                  [PersonConfirmation(person_key=p.person_key) for p in preview.people])
    assert db.get(Import, UUID(result.import_id)).status == ImportStatus.CONFIRMED


def test_import_hook_failure_rolls_back_import(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    monkeypatch.setattr(file_storage.default_file_storage, '_base_dir', tmp_path)
    db = db_session
    user = _user(db)
    member = _member(db, user, 'Invented Owner', pan='ABCDE1234K')
    preview = _start(db, member, family_result([{'name': 'Invented Owner', 'pan': 'ABCDE1234K'}]))
    seen = []

    def refuse(transaction, import_ids):
        seen.extend(import_ids)
        assert all(transaction.get(Import, key).status == ImportStatus.CONFIRMED for key in import_ids)
        raise RuntimeError('invented hook crash')

    with pytest.raises(RuntimeError, match='invented hook crash'):
        confirm_people_import(db, preview.session_id, user.id,
                              [PersonConfirmation(person_key=p.person_key) for p in preview.people], before_commit=refuse)
    assert seen
    assert db.scalar(select(Import).where(Import.status == ImportStatus.CONFIRMED)) is None


def test_delete_without_hook_behaves_as_before(db_session):
    world = _world(db_session)
    key = world['imports']['me'].id
    db_session.commit()
    delete_import(db_session, world['user'].id, key, 'single', storage=FakeStorage())
    assert db_session.get(Import, key) is None


def test_delete_hook_failure_can_roll_back_deletion(db_session):
    world = _world(db_session)
    key = world['imports']['me'].id
    db_session.commit()
    seen = []

    def refuse(transaction, import_ids):
        seen.extend(import_ids)
        assert transaction.get(Import, key) is None
        raise RuntimeError('invented hook crash')

    with pytest.raises(RuntimeError, match='invented hook crash'):
        delete_import(db_session, world['user'].id, key, 'single', storage=FakeStorage(), before_commit=refuse)
    db_session.rollback()
    assert seen == [key]
    assert db_session.get(Import, key) is not None
