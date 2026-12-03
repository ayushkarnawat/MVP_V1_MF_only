import hashlib
import importlib.util
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select

from app.models.admin_modules import ContentVersion
from app.services.admin import content
from tests.services.admin.test_email_content import owner  # noqa: F401

APPROVED = {
    'vault_storing': """**Keep documents in your Vault**

- Unifolio stores the mutual fund documents you upload or have sent to your Vault, so you can view and download them.
- These documents can contain personal details, including PAN, as printed on them.
- Files are stored encrypted. Unifolio support staff cannot open them.
- CAS files are not kept in the Vault.
- A file password is remembered only if you tick that option; it is stored encrypted.
- You can delete any document at any time. Deleting your account removes your documents and saved passwords.
- Removing a family member removes their documents. Copies in system backups expire with the backups.""",
    'vault_forwarding': """**Receive documents by email**

- Unifolio gives you a private forwarding address. Documents attached to emails sent there from recognised senders are filed in your Vault. If we cannot tell whose a document is, we hold it for up to 24 hours for you to choose, then remove it.
- Unifolio reads only what is sent to that address; it does not connect to your mailbox.
- Activity shows what arrived and what happened to it.
- A forwarded CAS is held for up to 24 hours so you can import it, then removed. The clean-up can take about an hour longer.
- You can turn forwarding off at any time.""",
}
LEGACY = {
    'vault_storing': APPROVED['vault_storing'].rsplit('\n', 1)[0],
    'vault_forwarding': APPROVED['vault_forwarding'].replace(
        ' If we cannot tell whose a document is, we hold it for up to 24 hours for you to choose, then remove it.', ''
    ).replace(' The clean-up can take about an hour longer.', ''),
}


def migration(db):
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/p2_b2_vault_consent_wording.py'
    spec = importlib.util.spec_from_file_location('vault_consent_wording_migration', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.op = Operations(MigrationContext.configure(db.connection()))
    return module


def legacy_seed(db, owner, status='draft'):
    rows = []
    for key, text in LEGACY.items():
        row = content.draft(db, owner, kind='consent', key=key, body={'text': text},
            effective_from=date(2026, 12, 2), reason='Original seed')
        if status != 'draft':
            content.approve(db, owner, row.id, reason='Original approval')
        if status == 'published':
            content.publish(db, owner, row.id, reason='Original publication')
        rows.append(row)
    return rows


def test_fresh_vault_seed_matches_approved_wording(db_session, owner):
    content.seed_consents(db_session, owner)
    content.seed_consents(db_session, owner)
    for key, text in APPROVED.items():
        rows = db_session.scalars(select(ContentVersion).where(ContentVersion.key == key)).all()
        assert len(rows) == 1 and rows[0].version == 1
        assert rows[0].body == {'text': text}
        assert rows[0].status == 'draft' and rows[0].needs_legal_ok and rows[0].approved_by is None


def test_reseeding_upgrades_legacy_wording_without_rewriting_history(db_session, owner):
    originals = legacy_seed(db_session, owner, 'published')
    content.seed_consents(db_session, owner)
    content.seed_consents(db_session, owner)
    for old in originals:
        rows = db_session.scalars(select(ContentVersion).where(ContentVersion.key == old.key)
            .order_by(ContentVersion.version)).all()
        assert len(rows) == 2 and rows[1].version == 2
        assert old.body == {'text': LEGACY[old.key]} and old.status == 'published'
        assert rows[1].body == {'text': APPROVED[old.key]}
        assert rows[1].status == 'draft' and rows[1].approved_by is None
        assert content.current(db_session, 'consent', old.key, on=date(2026, 12, 3)).id == old.id


@pytest.mark.parametrize('status', ['draft', 'approved', 'published'])
def test_migration_adds_approved_wording_as_draft_preserving_versions(db_session, owner, status):
    originals = legacy_seed(db_session, owner, status)
    other = content.draft(db_session, owner, kind='consent', key='mfcentral_fetch', body={'text': 'Other consent'},
        effective_from=date(2026, 12, 2), reason='Other seed')
    change = migration(db_session)
    change.upgrade()
    change.upgrade()
    db_session.expire_all()
    for old in originals:
        rows = db_session.scalars(select(ContentVersion).where(ContentVersion.key == old.key)
            .order_by(ContentVersion.version)).all()
        assert len(rows) == 2 and rows[1].version == 2
        assert old.body == {'text': LEGACY[old.key]} and old.status == status
        assert rows[1].body == {'text': APPROVED[old.key]}
        assert rows[1].effective_from == date(2026, 12, 3)
        assert rows[1].status == 'draft' and rows[1].needs_legal_ok
        assert rows[1].approved_by is None and rows[1].published_at is None
    assert other.body == {'text': 'Other consent'} and other.version == 1


def test_migration_and_seed_preserve_custom_newer_content(db_session, owner):
    legacy_seed(db_session, owner)
    custom = content.draft(db_session, owner, kind='consent', key='vault_storing', body={'text': 'Custom owner draft'},
        effective_from=date(2026, 12, 3), reason='Custom draft')
    migration(db_session).upgrade()
    content.seed_consents(db_session, owner)
    rows = db_session.scalars(select(ContentVersion).where(ContentVersion.key == 'vault_storing')).all()
    assert len(rows) == 2 and custom.body == {'text': 'Custom owner draft'}


def test_migration_does_not_need_an_admin_on_fresh_install(db_session):
    change = migration(db_session)
    change.upgrade()
    assert db_session.query(ContentVersion).count() == 0


def test_publication_requires_new_acceptance_and_retains_old_evidence(db_session, owner):
    from fastapi import HTTPException
    from app.api.vault import _consent_document, _require_consent
    from app.models.consent import ConsentRecord
    from app.models.enums import ConsentAction
    from app.models.user import User
    from app.services.legal.consent import ConsentEvidence, record_consent

    legacy_seed(db_session, owner, 'published')
    user = User(phone_number='+919000000931', created_at=datetime(2026, 12, 3, tzinfo=timezone.utc))
    db_session.add(user)
    db_session.flush()
    old = _consent_document(db_session, 'vault_storing')
    record_consent(db_session, user_id=user.id, documents=[old], action=ConsentAction.GIVEN,
        surface='vault', evidence=ConsentEvidence(None, None, None, None))
    db_session.flush()
    change = migration(db_session)
    change.upgrade()
    row = db_session.scalar(select(ContentVersion).where(ContentVersion.key == 'vault_storing', ContentVersion.version == 2))
    content.approve(db_session, owner, row.id, reason='Approved wording')
    content.publish(db_session, owner, row.id, reason='Release')
    with pytest.raises(HTTPException) as error:
        _require_consent(db_session, user.id)
    assert error.value.status_code == 403
    new = _consent_document(db_session, 'vault_storing')
    assert new.version == '2' and new.content == APPROVED['vault_storing']
    evidence = db_session.scalar(select(ConsentRecord).where(ConsentRecord.user_id == user.id))
    assert evidence.document_version == '1'
    assert evidence.document_sha256 == hashlib.sha256(LEGACY['vault_storing'].encode()).hexdigest()
