"""What the security review of the whole build found (2 January 2027)."""
from datetime import date, datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.config import settings
from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import FeatureFlag
from app.models.assets import Asset
from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
from app.models.mira import MiraMemory, MiraPitch, MiraPromise, MiraThread
from app.services.legal.consent import latest_state, record_consent
from app.services.legal.registry import LegalDocument
from app.services.mira import head_change, promises
from app.services.mira.errors import MiraError
from app.services.mira.jobs import asset_guard, engine, recipe
from app.services.mira.jobs.say import read_request
from app.services.mira.status import has_saved_data, load_status, set_consent
from app.services.settings import clear_settings_cache
from test_jobs_say import family  # noqa: F401
from test_records import _give_mira_consents, _pdf_bytes
from test_status import EVIDENCE
from tests.services.auth.test_auth_head_change_undo import _household, _swap, _undo

REAL_REFUSAL = asset_guard.refusal
NOW = datetime(2027, 1, 2, 9, 0, tzinfo=timezone.utc)


def consent(db, user, purpose, action, surface='test'):
    record_consent(db, user_id=user.id, documents=[LegalDocument(ConsentDocumentType(purpose.value), '1', '', (purpose,), '', 'a' * 64)],
                   action=action, surface=surface, evidence=EVIDENCE)
    db.flush()


# 1 and 2: gold and property need their own permission and their own switch

def switch(db, *keys):
    for key in keys:
        db.add(FeatureFlag(key=key, environment=settings.environment, on=True, allow_list=[], approved_by='owner'))
    db.commit()
    clear_settings_cache()


def agree_to_assets(db, user):
    admin = AdminUser(email='admin@example.com', name='Admin', role='owner', status='active')
    db.add(admin)
    db.flush()
    db.add(ContentVersion(kind='consent', key='asset_tracking', version=1, body={'text': 'Asset notice'}, status='published',
                          effective_from=date(2026, 1, 1), created_by=admin.id))
    consent(db, user, ConsentPurpose.ASSET_TRACKING, ConsentAction.GIVEN)
    db.commit()


TEXTS = {'gold': 'add 22k gold coin 10 gram for Arjun 75000 rupees yesterday', 'property': 'add flat 400001 for Arjun on 15/03/2025 ₹30 lakh'}


@pytest.mark.real_asset_flags
@pytest.mark.parametrize('kind, flag, page', [('gold', 'gold', '/portfolio/gold'), ('property', 'real_estate', '/portfolio/real-estate')])
def test_an_asset_is_saved_only_with_its_switch_and_its_permission(family, monkeypatch, kind, flag, page):  # noqa: F811
    monkeypatch.setattr(asset_guard, 'refusal', REAL_REFUSAL)
    db, user, _, _ = family
    ctx = engine.context(db, user)
    assert read_request(TEXTS[kind], ctx) is None                                    # switched off: there is no such page
    with pytest.raises(MiraError) as off:
        engine.start(db, user, recipe.Source(kind, text=TEXTS[kind]))
    assert off.value.code == 'not_found'
    switch(db, flag)
    assert read_request(TEXTS[kind], ctx)['href'] == page                            # the page asks for the permission
    with pytest.raises(MiraError) as no:
        engine.start(db, user, recipe.Source(kind, text=TEXTS[kind]))
    assert no.value.code == 'consent_needed'
    agree_to_assets(db, user)
    assert read_request(TEXTS[kind], ctx)['kind'] == kind
    job = engine.start(db, user, recipe.Source(kind, text=TEXTS[kind]))
    consent(db, user, ConsentPurpose.ASSET_TRACKING, ConsentAction.WITHDRAWN)        # taken back while the task waits
    db.commit()
    with pytest.raises(MiraError):
        engine.confirm(db, user, job.id)
    assert db.scalar(select(Asset.id)) is None


# 3: the Vault on hold after a change of the family's head

def test_the_held_vault_is_closed_for_mira_too(family, monkeypatch, tmp_path):  # noqa: F811
    from app.services.mira.skills.records import TextIn, vault
    from app.services.stored_objects import storage
    from app.services.vault import documents
    monkeypatch.setattr(storage.vault_file_storage, '_base_dir', tmp_path / 'vault')
    db, user, arjun, _ = family
    _give_mira_consents(db, user, 'mira_vault')
    doc = documents.file_document(db, user_id=user.id, data=_pdf_bytes('Guaranteed return 12% clause 42'), name='soa.pdf', mime='application/pdf',
                                  kind='other', source='upload', member_id=arjun.id, title='Private title')
    pitch = MiraPitch(user_id=user.id, source_kind='text', text_encrypted='x')
    db.add(pitch)
    db.flush()
    row = MiraPromise(user_id=user.id, pitch_id=pitch.id, claim_key='guaranteed', promised='12%', status='differs', vault_document_id=doc.id,
                      found={'text': 'Guaranteed return 12% clause 42', 'page': 1})
    db.add(row)
    db.flush()
    ctx = SimpleNamespace(db=db, user=user, member_ids=(arjun.id,), language='en', today=date(2027, 1, 2), asked_in='en')
    assert promises._vault_pages(db, user, doc.id) and promises._to_out(db, row, user).document.name == 'Private title'
    consent(db, user, ConsentPurpose.VAULT_STORING, ConsentAction.WITHDRAWN, surface='head_change')
    with pytest.raises(MiraError) as held:
        vault(ctx, TextIn(text='clause 42'))
    assert held.value.code == 'consent_needed'
    out = promises._to_out(db, row, user)
    assert promises._vault_pages(db, user, doc.id) == [] and out.document is None and out.found is None


# 4: the new head of the family gets neither the chats nor the permissions of the old one

def with_chats(db, user):
    _give_mira_consents(db, user, 'mira_journal')
    db.add(MiraThread(user_id=user.id, saved=True))
    db.add(MiraMemory(user_id=user.id, kind='style', text_encrypted='x', confirmed_at=NOW))
    db.commit()


def chats(db):
    return len(db.scalars(select(MiraThread.id)).all()) + len(db.scalars(select(MiraMemory.id)).all())


def test_the_new_head_agrees_again_and_finds_nothing(db_session, monkeypatch):
    from app.api.mira.status import own_data_user
    household = _household(db_session)
    with_chats(db_session, household.user)
    _swap(db_session, household, monkeypatch)
    db_session.expire_all()
    user = household.user
    given = load_status(db_session, user).consent
    assert given['mira'] is None and given['mira_journal'] is None and not has_saved_data(db_session, user)
    with pytest.raises(MiraError) as held:
        own_data_user(db=db_session, user=user, request=None)
    assert held.value.code == 'consent_needed' and chats(db_session) == 2            # kept, because the change can be undone
    set_consent(db_session, user, 'mira', True, EVIDENCE)
    assert chats(db_session) == 0 and load_status(db_session, user).consent['mira_journal'] is None
    own_data_user(db=db_session, user=user, request=None)


def test_after_an_undo_the_old_head_finds_the_chats_again(db_session, monkeypatch):
    household = _household(db_session)
    with_chats(db_session, household.user)
    _, token, _ = _swap(db_session, household, monkeypatch)
    _undo(db_session, token)
    db_session.expire_all()
    user = household.user
    assert load_status(db_session, user).consent['mira'] is None and not head_change.on_hold(db_session, user.id)
    set_consent(db_session, user, 'mira', True, EVIDENCE)
    assert chats(db_session) == 2


def test_what_the_new_head_began_goes_after_an_undo(db_session, monkeypatch):
    household = _household(db_session)
    with_chats(db_session, household.user)
    _, token, _ = _swap(db_session, household, monkeypatch)
    user = household.user
    set_consent(db_session, user, 'mira', True, EVIDENCE)
    db_session.add(MiraThread(user_id=user.id, saved=True))
    db_session.commit()
    _undo(db_session, token)
    db_session.expire_all()
    assert head_change.on_hold(db_session, user.id)
    set_consent(db_session, user, 'mira', True, EVIDENCE)
    assert chats(db_session) == 0


def test_an_account_without_mira_is_left_alone(db_session, monkeypatch):
    household = _household(db_session)
    _, token, _ = _swap(db_session, household, monkeypatch)
    _undo(db_session, token)
    assert ConsentPurpose.MIRA not in latest_state(db_session, household.user.id)
