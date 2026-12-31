from datetime import date, datetime, timezone

import pytest
from sqlalchemy import select

from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.mira import MiraBriefing, MiraFeedback, MiraInvestigation, MiraJob, MiraMemory, MiraPreference, MiraReceipt, MiraThread, MiraTurn, MiraUsageDaily
from app.models.user import User
from app.services.legal.consent import ConsentEvidence
from app.services.mira.errors import MiraError
from app.services.mira.status import CONSENT_KEYS, load_status, set_consent, set_preferences

EVIDENCE = ConsentEvidence(None, None, None, None)


def make_user(db):
    user = User(phone_number="+919000000011", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    return user


def publish(db, keys=CONSENT_KEYS, version=1):
    admin = db.scalar(select(AdminUser))
    if admin is None:
        admin = AdminUser(name="Invented Publisher", email="publisher@example.test", role="owner", status="active")
        db.add(admin)
        db.flush()
    for key in keys:
        db.add(ContentVersion(kind="consent", key=key, version=version, body={"text": "Synthetic published notice"}, status="published", effective_from=date(2020, 1, 1), created_by=admin.id, approved_by=admin.id))
    db.flush()


def test_status_off_when_flag_off(db_session):
    assert load_status(db_session, make_user(db_session)).enabled is False


def test_unpublished_consent_cannot_be_given_but_can_be_withdrawn(db_session):
    user = make_user(db_session)
    with pytest.raises(MiraError, match="consent_needed"):
        set_consent(db_session, user, "mira", True, EVIDENCE)
    assert set_consent(db_session, user, "mira", False, EVIDENCE).consent == dict.fromkeys(CONSENT_KEYS)


def test_withdrawing_mira_withdraws_the_rest(db_session):
    from test_tables import seed_owned
    user = make_user(db_session)
    publish(db_session)
    for key in CONSENT_KEYS:
        assert set_consent(db_session, user, key, True, EVIDENCE).consent[key] is not None
    seed_owned(db_session, user)
    done = MiraJob(user_id=user.id, kind="note", status="done")
    db_session.add(done)
    db_session.flush()
    done_id = done.id
    result = set_consent(db_session, user, "mira", False, EVIDENCE)
    assert result.consent == dict.fromkeys(CONSENT_KEYS)
    for cls in (MiraThread, MiraTurn, MiraMemory, MiraReceipt, MiraBriefing, MiraFeedback, MiraInvestigation):
        assert db_session.scalar(select(cls)) is None
    assert [j.id for j in db_session.scalars(select(MiraJob))] == [done_id]


def test_current_published_version_is_required(db_session):
    user = make_user(db_session)
    publish(db_session, ("mira",))
    assert set_consent(db_session, user, "mira", True, EVIDENCE).consent["mira"]
    publish(db_session, ("mira",), version=2)
    assert load_status(db_session, user).consent["mira"] is None


def test_preferences_and_daily_usage(db_session):
    from app.services.mira.dates import today_ist
    user = make_user(db_session)
    db_session.add(MiraUsageDaily(user_id=user.id, day=today_ist(), questions=59))
    db_session.flush()
    status = set_preferences(db_session, user, language="hi", popup=False)
    assert (status.language, status.popup, status.questions_left) == ("hi", False, 1)
    assert db_session.get(MiraPreference, user.id).language == "hi"


def test_questions_left_stops_at_zero_and_uses_indian_day(db_session, monkeypatch):
    from datetime import timedelta
    import app.services.mira.status as status_module
    day = date(2026, 12, 29)
    monkeypatch.setattr(status_module, 'today_ist', lambda: day)
    user = make_user(db_session)
    db_session.add_all([MiraUsageDaily(user_id=user.id, day=day, questions=65),
                       MiraUsageDaily(user_id=user.id, day=day - timedelta(days=1), questions=1)])
    db_session.flush()
    assert load_status(db_session, user).questions_left == 0


def test_mira_error_uses_approved_language():
    from app.services.mira.templates.common import TEXTS
    error = MiraError('consent_needed', 'hi')
    assert error.status_code == 403
    assert error.message == TEXTS['error.consent_needed']['hi'][0]


def test_sheet_registry_and_member_access(db_session, monkeypatch):
    from uuid import uuid4
    import app.services.mira as mira
    from app.services.mira import load_sheet, sheet
    from app.services.mira.schemas import WideSheet
    monkeypatch.setattr(mira, '_sheets', {})
    user = make_user(db_session)

    @sheet('drawer')
    def drawer(db, owner, **params):
        assert owner.id == user.id
        return WideSheet(sheet='drawer', id='synthetic', title='', subtitle='', left=[], right=[])

    assert load_sheet(db_session, user, 'drawer').id == 'synthetic'
    with pytest.raises(MiraError, match='not_found'):
        load_sheet(db_session, user, 'drawer', member_id=str(uuid4()))
    with pytest.raises(MiraError, match='not_found'):
        load_sheet(db_session, user, 'order')


def test_consent_text_is_the_published_one_in_the_language_asked(db_session):
    from app.services.mira.status import consent_texts
    publish(db_session, keys=('mira',))
    row = db_session.scalar(select(ContentVersion).where(ContentVersion.key == 'mira'))
    row.body = {'text': 'Title\nFirst line\nSecond line', 'text_hi': 'शीर्षक\nपहली लाइन'}
    db_session.flush()
    en, = consent_texts(db_session, 'en')
    assert (en.key, en.version, en.title, en.body) == ('mira', '1', 'Title', 'First line\nSecond line')
    assert consent_texts(db_session, 'hi')[0].title == 'शीर्षक'


def test_yes_to_an_old_version_of_the_text_is_refused(db_session):
    user = make_user(db_session)
    publish(db_session, keys=('mira',))
    publish(db_session, keys=('mira',), version=2)
    with pytest.raises(MiraError, match='changed'):
        set_consent(db_session, user, 'mira', True, EVIDENCE, '1')
    assert set_consent(db_session, user, 'mira', True, EVIDENCE, '2').consent['mira']


def test_voice_is_offered_until_the_person_says_yes(db_session, monkeypatch):
    from app.services.mira import status
    monkeypatch.setattr(status, 'flag_enabled', lambda *a, **k: True)
    user = make_user(db_session)
    publish(db_session)
    assert load_status(db_session, user).offer == []           # first the main permission
    assert set_consent(db_session, user, 'mira', True, EVIDENCE).offer == ['mira_voice', 'mira_pictures']
    after = set_consent(db_session, user, 'mira_voice', True, EVIDENCE)
    assert after.voice and after.offer == ['mira_pictures']


def test_turning_saved_chats_off_deletes_them_and_nothing_else(db_session):
    user = make_user(db_session)
    assert load_status(db_session, user).saved_chats_days is None
    assert set_preferences(db_session, user, saved_chats_days=90).saved_chats_days == 90
    db_session.add_all([MiraThread(user_id=user.id), MiraMemory(user_id=user.id, kind='name', text_encrypted='x')])
    db_session.flush()
    assert set_preferences(db_session, user, language='hi').saved_chats_days == 90
    assert db_session.scalar(select(MiraThread)) is not None
    assert set_preferences(db_session, user, saved_chats_days=0).saved_chats_days is None
    assert db_session.scalar(select(MiraThread)) is None
    assert db_session.scalar(select(MiraMemory)) is not None


def test_remember_facts_can_be_turned_off(db_session):
    user = make_user(db_session)
    assert load_status(db_session, user).remember_facts is True
    assert set_preferences(db_session, user, remember_facts=False).remember_facts is False


def test_questions_left_uses_daily_limit_setting_and_schemas_allow_admin_max(db_session):
    from app.models.app_settings import AppSetting
    from app.services.mira.dates import today_ist
    from app.services.mira.schemas import PageContext, TurnIn
    from app.services.settings import clear_settings_cache

    clear_settings_cache()
    admin = AdminUser(name="Limit Owner", email="limit@example.test", role="owner", status="active")
    db_session.add(admin)
    db_session.flush()
    db_session.add(
        AppSetting(
            key="mira.questions_a_day",
            value=500,
            effective_from=today_ist(),
            set_by=str(admin.id),
            approved_by=str(admin.id),
        )
    )
    user = make_user(db_session)
    db_session.add(MiraUsageDaily(user_id=user.id, day=today_ist(), questions=10))
    db_session.flush()

    status = load_status(db_session, user)
    assert status.questions_left == 490
    turn_in = TurnIn(
        text="x" * 1000,
        page=PageContext(route="/home", member_id=None),
        language="en",
        source="typed",
    )
    assert len(turn_in.text) == 1000
    clear_settings_cache()
