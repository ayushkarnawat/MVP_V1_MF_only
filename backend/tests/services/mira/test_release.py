import hashlib

import pytest
from sqlalchemy import select

from app.models.admin import AdminUser
from app.models.mira import MiraModelRelease


@pytest.fixture
def releases(db_session, tmp_path):
    from app.scripts import mira_release
    actor = AdminUser(name='Invented Approver', email='approve@example.test', role='owner', status='active')
    db_session.add(actor)
    db_session.flush()
    artifact = tmp_path / 'model.gguf'
    artifact.write_bytes(b'synthetic model stand-in')
    scores = {'gates': {key: True for key in mira_release.GATES}, 'file_sha256': hashlib.sha256(artifact.read_bytes()).hexdigest()}
    rows = [mira_release.add(db_session, name=name, file=artifact, licence='Synthetic test licence', scores=scores) for name in ('first', 'second', 'third')]
    return db_session, mira_release, actor, rows


def test_activate_refuses_a_failed_gate_or_missing_name(releases):
    db, service, actor, rows = releases
    with pytest.raises(ValueError):
        service.activate(db, rows[0].name, approved_by='')
    with pytest.raises(ValueError):
        service.activate(db, 'missing', approved_by=actor.name)
    rows[1].test_scores = {'gates': {'exam': False}}
    db.flush()
    with pytest.raises(ValueError):
        service.activate(db, rows[1].name, approved_by=actor.name)
    assert not any(r.active for r in rows)


def test_back_restores_the_last_one(releases):
    db, service, actor, rows = releases
    service.activate(db, 'third', approved_by=actor.name)
    service.activate(db, 'first', approved_by=actor.name)
    assert service.back(db).id == rows[2].id  # activation order, not creation order
    assert [r.name for r in db.scalars(select(MiraModelRelease).where(MiraModelRelease.active))] == ['third']


def test_rulebook_export_equals_the_registry(tmp_path):
    from app.scripts.mira_release import rulebook
    from app.services.mira.registry import all_skills
    import json
    out = tmp_path / 'rules.json'
    rulebook(out)
    assert json.loads(out.read_text(encoding='utf-8')) == [
        {'key': s.key, 'covers': s.covers, 'examples': [list(e) for e in s.examples]} for s in all_skills()]


def test_activation_refreshes_a_release_changed_in_another_session(releases):
    from sqlalchemy.orm import Session
    db, service, actor, rows = releases
    db.commit()
    with Session(db.get_bind(), expire_on_commit=False) as other:
        stale = list(other.scalars(select(MiraModelRelease)))
        service.activate(db, 'third', approved_by=actor.name)
        db.commit()
        service.activate(other, 'first', approved_by=actor.name)
        other.commit()
        assert sum(r.active for r in other.scalars(select(MiraModelRelease).execution_options(populate_existing=True))) == 1


def test_registration_refuses_scores_for_another_artifact(releases, tmp_path):
    db, service, _, _ = releases
    model = tmp_path / 'different.onnx'
    model.write_bytes(b'different fake model')
    with pytest.raises(ValueError):
        service.add(db, name='wrong-file', file=model, licence='Synthetic',
                    scores={'file_sha256': '0' * 64, 'gates': {key: True for key in service.GATES}})
