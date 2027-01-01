"""Tests for Mira admin service, settings, limits, and consent publishing."""
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.config import settings
from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import FeatureFlag
from app.models.enums import Relationship
from app.models.mira import (
    MiraFeedback,
    MiraSuggestion,
    MiraThread,
    MiraTurn,
    MiraUsageDaily,
)
from app.models.user import HouseholdMember, User
from app.services.admin import content
from app.services.admin.settings_admin import SettingsError
from app.services.mira import admin
from app.services.mira.dates import today_ist
from app.services.mira.limits import check_length, take_turn
from app.services.mira.registry import all_skills
from app.services.settings import clear_settings_cache, flag_enabled, get_setting


@pytest.fixture
def admin_env(db_session, monkeypatch):
    monkeypatch.setattr(settings, 'environment', 'staging')
    clear_settings_cache()
    owner = AdminUser(name='Owner One', email='owner@example.test', role='owner', status='active')
    ops = AdminUser(name='Ops One', email='ops@example.test', role='ops', status='active')
    user = User(phone_number='+919876543210', created_at=datetime.now(timezone.utc))
    db_session.add_all([owner, ops, user])
    db_session.flush()
    member = HouseholdMember(
        user_id=user.id,
        name='Aarav Sharma',
        relationship=Relationship.SELF,
        created_at=datetime.now(timezone.utc),
    )
    db_session.add(member)
    db_session.commit()
    yield db_session, owner, ops, user
    clear_settings_cache()


def test_no_question_text_or_person_in_any_reply(admin_env):
    db, owner, _, user = admin_env
    thread = MiraThread(user_id=user.id, saved=False)
    db.add(thread)
    db.flush()
    turn = MiraTurn(
        user_id=user.id,
        thread_id=thread.id,
        question_encrypted='SECRET_QUESTION_9876543210',
        language='en',
        route_step='pattern',
        skill_keys=['portfolio.total_value'],
        blocks=[{'type': 'sentence', 'plain': 'SECRET_BLOCK_TEXT', 'text': 'SECRET_BLOCK_TEXT'}],
        outcome='ok',
        duration_ms=120,
    )
    db.add(turn)
    db.commit()

    admin.set_testers(db, owner, [str(user.id)])
    data = admin.overview(db).model_dump_json()
    assert 'SECRET_QUESTION_9876543210' not in data
    assert 'SECRET_BLOCK_TEXT' not in data
    assert '9876543210' not in data
    assert 'Aarav Sharma' not in data
    assert 'Aarav ••10' in data


def test_switch_works_within_a_minute(admin_env):
    db, owner, _, _ = admin_env
    assert flag_enabled(db, 'mira') is False
    assert get_setting(db, 'mira.packs_off', []) == []

    admin.set_switch(db, owner, 'mira', True, 'Enable Mira on staging')
    assert flag_enabled(db, 'mira') is True

    pack = all_skills()[0].pack
    admin.set_switch(db, owner, f'pack:{pack}', False, 'Disable pack')
    assert pack in get_setting(db, 'mira.packs_off', [])


def test_every_change_is_in_the_admin_log(admin_env):
    db, owner, _, user = admin_env
    admin.set_switch(db, owner, 'mira', True, None)
    admin.set_limits(db, owner, 45, 400)
    admin.set_testers(db, owner, [str(user.id)])

    logs = db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id)).all()
    actions = [row.action for row in logs]
    assert 'flags.propose' in actions
    assert 'settings.propose' in actions
    assert any(row.reason == 'Changed on the Mira page' for row in logs)


def test_counts_under_five_show_as_under_5(admin_env):
    db, _, _, user = admin_env
    today = today_ist()
    db.add(MiraUsageDaily(user_id=user.id, day=today, questions=3))
    thread = MiraThread(user_id=user.id, saved=False)
    db.add(thread)
    db.flush()
    for _ in range(3):
        t = MiraTurn(
            user_id=user.id,
            thread_id=thread.id,
            question_encrypted='enc',
            language='en',
            route_step='pattern',
            skill_keys=['portfolio.total_value'],
            blocks=[],
            outcome='ok',
            duration_ms=100,
        )
        db.add(t)
        db.flush()
        db.add(MiraFeedback(turn_id=t.id, helpful=True))
    db.add(
        MiraSuggestion(
            user_id=user.id,
            kind='rebalance',
            rule_version='1',
            reaction='useful',
            later_result_json={'fund_return_pct': '9', 'category_middle_pct': '5'},
        )
    )
    db.commit()

    ov = admin.overview(db)
    tiles = {t.label: t.value for t in ov.tiles}
    assert tiles['Questions today'] == 'under 5'
    assert tiles['Active people today'] == 'under 5'
    assert tiles['Turns (7 days)'] == 'under 5'
    assert tiles['Jobs (7 days)'] == 0
    topic = next(t for t in ov.topics if t.label == 'portfolio.total_value')
    assert topic.count == 'under 5'
    assert topic.helpful is None

    sugg = admin.suggestions_summary(db)
    assert len(sugg) == 1
    assert sugg[0].shown == 'under 5'
    assert sugg[0].makes_sense == 'under 5'
    assert sugg[0].does_not == 0


def test_each_grey_area_has_its_own_switch(admin_env):
    db, owner, _, _ = admin_env
    ov = admin.overview(db)
    switch_keys = {s.key for s in ov.switches}
    packs = {s.pack for s in all_skills()}
    assert packs
    for pack in packs:
        assert f'pack:{pack}' in switch_keys

    first_pack = sorted(packs)[0]
    updated = admin.set_switch(db, owner, f'pack:{first_pack}', False, 'Test pack off')
    sw = next(s for s in updated.switches if s.key == f'pack:{first_pack}')
    assert sw.on is False


def test_only_owner_role_can_name_testers(admin_env):
    db, owner, ops, user = admin_env
    # The role is checked by the route: test_mira_api.py::test_only_owner_role_can_name_testers.
    ov = admin.set_testers(db, owner, [str(user.id)])
    tester = next(t for t in ov.testers if t.id == str(user.id))
    assert tester.on is True


def test_mira_consent_requires_text_hi_to_publish(admin_env):
    db, owner, _, _ = admin_env
    row = ContentVersion(
        kind='consent',
        key='mira',
        version=1,
        body={'text': 'Title\nBody in English'},
        status='approved',
        needs_legal_ok=True,
        effective_from=today_ist(),
        created_by=owner.id,
        approved_by=owner.id,
    )
    db.add(row)
    db.flush()

    with pytest.raises(ValueError, match='text_hi'):
        content.publish(db, owner, row.id, reason='Publish without Hindi')

    row.body = {'text': 'Title\nBody in English', 'text_hi': 'शीर्षक\nहिंदी में'}
    db.flush()
    published = content.publish(db, owner, row.id, reason='Publish with Hindi')
    assert published.status == 'published'


def test_limits_read_from_settings_and_validate_range(admin_env):
    db, owner, _, user = admin_env
    with pytest.raises(SettingsError):
        admin.set_limits(db, owner, 0, 500)
    with pytest.raises(SettingsError):
        admin.set_limits(db, owner, 60, 50)

    admin.set_limits(db, owner, 2, 120)
    check_length('x' * 120, 'en', db=db)
    with pytest.raises(Exception, match='too_long'):
        check_length('x' * 121, 'en', db=db)

    now = datetime.now(timezone.utc)
    take_turn(db, user, now)
    db.commit()
    take_turn(db, user, now.replace(second=now.second) if False else datetime.fromtimestamp(now.timestamp() + 65, tz=timezone.utc))
    db.commit()
    with pytest.raises(Exception, match='limit_reached'):
        take_turn(db, user, datetime.fromtimestamp(now.timestamp() + 130, tz=timezone.utc))


def test_production_switch_needs_second_owner_409(admin_env, monkeypatch):
    db, owner, _, _ = admin_env
    monkeypatch.setattr(settings, 'environment', 'production')
    with pytest.raises(SettingsError) as exc:
        admin.set_switch(db, owner, 'mira', True, 'Prod toggle')
    assert exc.value.status_code == 409
    assert exc.value.detail == 'needs_approval'
    row = db.scalar(select(FeatureFlag).where(FeatureFlag.key == 'mira', FeatureFlag.environment == 'production'))
    assert row is not None and row.approved_by is None
    assert flag_enabled(db, 'mira') is False


def test_pack_switches_do_not_overwrite_each_other_and_limits_validate_both(admin_env):
    from datetime import timedelta
    from app.models.app_settings import AppSetting

    db, owner, _, _ = admin_env
    packs = sorted({s.pack for s in all_skills()})
    assert len(packs) >= 2
    p1, p2 = packs[0], packs[1]

    # Prime the 60s cache with [] before toggling two packs.
    assert get_setting(db, 'mira.packs_off', []) == []
    admin.set_switch(db, owner, f'pack:{p1}', False, 'Turn off first')
    # Simulate another worker with stale [] in cache by inserting/toggling second pack without relying on cache.
    db.add(
        AppSetting(
            key='mira.packs_off',
            value=[p1],
            effective_from=today_ist(),
            set_by=str(owner.id),
            approved_by=str(owner.id),
        )
    )
    db.commit()
    ov = admin.set_switch(db, owner, f'pack:{p2}', False, 'Turn off second')
    off_keys = {s.key for s in ov.switches if not s.on}
    assert f'pack:{p1}' in off_keys
    assert f'pack:{p2}' in off_keys

    # Limits: invalid second value must not persist the first value.
    admin.set_limits(db, owner, 60, 500)
    with pytest.raises(SettingsError):
        admin.set_limits(db, owner, 75, 50)
    ov_after = admin.overview(db)
    assert ov_after.limits.questions_a_day == 60
    assert ov_after.limits.characters == 500

    # Tester search q finds older account outside newest 50, excluding pending_deletion.
    old_user = User(phone_number='+919111227788', created_at=datetime.now(timezone.utc) - timedelta(days=365))
    del_user = User(
        phone_number='+919111227799',
        created_at=datetime.now(timezone.utc),
        pending_deletion=True,
    )
    db.add_all([old_user, del_user])
    db.flush()
    db.add(
        HouseholdMember(
            user_id=old_user.id,
            name='Meera Nair',
            relationship=Relationship.SELF,
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()

    ov_search = admin.overview(db, q='7788')
    tester_ids = {t.id for t in ov_search.testers}
    assert str(old_user.id) in tester_ids
    assert str(del_user.id) not in tester_ids
    meera = next(t for t in ov_search.testers if t.id == str(old_user.id))
    assert meera.label == 'Meera ••88'
