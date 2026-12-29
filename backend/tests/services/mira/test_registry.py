from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.services.mira.errors import MiraError
from app.services.mira.registry import all_skills, skill
from app.services.mira.run import run_plan
from app.services.mira.skills.base import SkillContext
from app.services.mira.skills.portfolio import ReturnsIn


def test_no_input_model_can_carry_a_user():
    assert all_skills()
    assert not [s.key for s in all_skills() if {'user_id', 'account_id'} & set(s.inputs.model_fields)]
    with pytest.raises(ValidationError):
        ReturnsIn(user_id=str(uuid4()))


def test_every_skill_has_15_examples_with_hinglish():
    for entry in all_skills():
        assert len(entry.examples) >= 15
        assert len(set(entry.examples)) == len(entry.examples)
        assert sum(language == 'hi-en' for language, _text in entry.examples) >= 5
        assert entry.covers and entry.covers in str(entry.model_description())


def test_covers_is_required_and_duplicate_keys_refused():
    with pytest.raises(TypeError):
        skill(key='missing', pack='portfolio', version=1, inputs=ReturnsIn, consent='mira', card=None, examples=())
    existing = all_skills()[0]
    with pytest.raises(ValueError, match='Duplicate'):
        skill(key=existing.key, pack=existing.pack, version=1, inputs=existing.inputs,
              consent='mira', card=None, examples=existing.examples, covers=existing.covers)(lambda ctx, q: None)


def test_four_steps_refused():
    with pytest.raises(MiraError, match='too_long'):
        run_plan(None, [('portfolio.returns', {})] * 4)


def test_member_not_visible_is_not_found(db_session, monkeypatch):
    import app.services.mira.run as runner
    from test_status import make_user
    user = make_user(db_session)
    ctx = SkillContext(db_session, user, [uuid4()], 'Family', date(2026, 12, 29), 'en')
    monkeypatch.setattr(runner, 'load_status', lambda *args: SimpleNamespace(enabled=True, consent={'mira': 'accepted'}))
    with pytest.raises(MiraError, match='not_found'):
        run_plan(ctx, [('portfolio.returns', {})])


def test_plan_checks_enablement_consent_and_unknown_skill(db_session, monkeypatch):
    import app.services.mira.run as runner
    from test_status import make_user
    ctx = SkillContext(db_session, make_user(db_session), [], 'Family', date(2026, 12, 29), 'en')
    for enabled, consent, code in ((False, None, 'not_enabled'), (True, None, 'consent_needed'), (True, 'accepted', 'not_found')):
        monkeypatch.setattr(runner, 'load_status', lambda *args: SimpleNamespace(enabled=enabled, consent={'mira': consent}))
        with pytest.raises(MiraError, match=code):
            run_plan(ctx, [('unknown.skill', {})])


def test_explicit_member_not_in_context_is_not_found(db_session):
    from datetime import datetime, timezone
    from app.models.user import HouseholdMember
    from app.services.mira.skills.base import scope_for
    from test_status import make_user
    user = make_user(db_session)
    member = HouseholdMember(user_id=user.id, name='Invented Person', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    ctx = SkillContext(db_session, user, [], 'Family', date(2026, 12, 29), 'en')
    with pytest.raises(MiraError, match='not_found'):
        scope_for(ctx, ReturnsIn(member_id=member.id))


def test_too_many_steps_and_a_switched_off_pack_say_so(db_session, monkeypatch):
    import app.services.mira.run as runner
    from test_status import make_user
    ctx = SkillContext(db_session, make_user(db_session), [], 'Family', date(2026, 12, 29), 'en')
    with pytest.raises(MiraError) as error:
        run_plan(ctx, [('portfolio.returns', {})] * 4)
    assert 'in parts' in error.value.message
    monkeypatch.setattr(runner, 'load_status', lambda *args: SimpleNamespace(enabled=True, consent={'mira': 'accepted'}))
    monkeypatch.setattr(runner, 'get_setting', lambda db, key, default: ['portfolio'])
    with pytest.raises(MiraError) as error:
        run_plan(ctx, [('portfolio.returns', {})])
    assert 'switched off' in error.value.message
