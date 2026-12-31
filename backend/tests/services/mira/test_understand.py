from datetime import date
from types import SimpleNamespace
from uuid import uuid4

import pytest


def context():
    return SimpleNamespace(today=date(2026, 12, 29), language='en', members=[], memories={})


def test_new_skill_forgets_old_period_but_followup_keeps_it():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots, Period
    period = Period(date(2026, 11, 1), date(2026, 11, 30), '2026-11')
    slots = Slots(skill_key='portfolio.returns', period=period)
    assert understand(context(), turn('Show my SIPs'), slots).slots.period is None
    assert understand(context(), turn('and for everyone?'), slots).slots.period == period


def test_new_nonpattern_question_forgets_old_period():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots, Period
    slots = Slots(skill_key='portfolio.change_explained', period=Period(date(2026, 11, 1), date(2026, 11, 30), '2026-11'))
    assert understand(context(), turn('Explain the investment position'), slots).slots.period is None


def test_direct_classifier_also_confirms_uncertain_pick():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    class Classifier:
        def top3(self, text): return [('portfolio.total_value', .4), ('sips.list', .3)]
        def pick(self, text, keys): return 'sips.list'
    result = understand(context(), turn('Explain the investment position'), Slots(), classifier=Classifier())
    assert result.route == 'asked' and result.ask.text == 'Did you mean this?'
    assert result.options[0].key == 'sips.list'


def turn(text, language='en'):
    from app.services.mira.schemas import TurnIn, PageContext
    return TurnIn(text=text, language=language, source='typed', page=PageContext(route='/', member_id=None))


def test_bare_number_with_no_unit_is_asked():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    result = understand(context(), turn('2 nikaal doon toh tax?'), Slots())
    assert result.route == 'advice_rule' and result.wants_advice and result.slots.amount is None


def test_hindi_in_english_letters_is_answered_in_hindi_script():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    result = understand(context(), turn('mera SIP kitna hai'), Slots())
    assert result.language == 'hi' and result.skill_key == 'sips.list'


def test_english_question_with_a_single_hindi_word_stays_english():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    result = understand(context(), turn('What is my SIP, yaar?', 'hi'), Slots())
    assert result.language == 'en' and result.skill_key == 'sips.list'


@pytest.mark.parametrize('text', ['SIP?', '₹2 lakh'])
def test_menu_language_when_question_does_not_show_one(text):
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    assert understand(context(), turn(text, 'hi'), Slots()).language == 'hi'


def test_pan_never_leaves_redact():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    class Classifier:
        def top3(self, text):
            assert text == '[removed] uncertain question'
            return [('portfolio.total_value', .95)]
        def pick(self, text, keys):
            pytest.fail('confident checker does not call model')
    result = understand(context(), turn('ABCDE1234F uncertain question'), Slots(), classifier=Classifier())
    assert result.route == 'checker' and result.question == '[removed] uncertain question'


def test_followup_changes_only_the_checked_person(monkeypatch):
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    from app.services.mira.errors import MiraError
    from fastapi import HTTPException
    import app.services.mira.understand as module
    from app.models.enums import Relationship
    papa = SimpleNamespace(id=uuid4(), name='Nalin', relationship=Relationship.PARENT)
    ctx = context()
    ctx.members = [papa]
    ctx.memories = {'papa': papa.id}
    monkeypatch.setattr(module, 'require_member', lambda db, user, member: (_ for _ in ()).throw(HTTPException(404)))
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    with pytest.raises(MiraError, match='not_found'):
        understand(ctx, turn('and papa?'), Slots(skill_key='portfolio.total_value'))


def test_advice_precedes_patterns_and_distress_precedes_advice():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    result = understand(context(), turn('Should I sell my gold?'), Slots())
    assert result.route == 'advice_rule' and result.wants_advice
    result = understand(context(), turn('I want to kill myself, should I sell?'), Slots())
    assert result.distress and not result.wants_advice


def test_model_can_only_pick_a_fixed_skill_key():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    class Classifier:
        def top3(self, text): return [('portfolio.total_value', .4)]
        def pick(self, text, keys): return 'invented.key'
    assert understand(context(), turn('unclear request'), Slots(), classifier=Classifier()).route == 'asked'


def test_inherited_person_is_checked_again():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    from app.services.mira.errors import MiraError
    with pytest.raises(MiraError, match='not_found'):
        understand(context(), turn('and last year?'), Slots(skill_key='portfolio.returns', member_id=uuid4()))


def test_close_fund_facts_ask_instead_of_guessing(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import Slots, FundMatch, FundOption
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda db, user, text: FundMatch('choose',
                        (FundOption('1', 'Dawn Direct'), FundOption('2', 'Dawn Regular'))))
    result = module.understand(ctx, turn('fund historical returns for Dawn'), Slots())
    assert result.route == 'asked' and result.ask


def test_database_is_closed_before_a_classifier_call():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    class Database:
        closed = False
        def close(self): self.closed = True
    ctx = context()
    ctx.db = Database()
    observed = []
    class Classifier:
        def top3(self, text):
            observed.append(ctx.db.closed)
            return []
        def pick(self, text, keys): return None
    assert understand(ctx, turn('unclear request'), Slots(), classifier=Classifier()).route == 'asked'
    assert observed == [True]


def test_page_period_and_explicit_period_chip_are_carried():
    from app.services.mira.understand import understand
    from app.services.mira.resolve import Slots
    from app.services.mira.schemas import Chip
    incoming = turn('my portfolio returns')
    incoming.page.period = '1Y'
    result = understand(context(), incoming, Slots())
    assert result.slots.period.label == '1Y'
    incoming.chips = [Chip(kind='period', key='FY 2024-25', label='FY 2024-25')]
    result = understand(context(), incoming, Slots())
    assert result.slots.period.label == 'FY 2024-25'


def test_fund_only_followup_changes_only_fund(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import Slots, FundMatch, FundOption
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda db, user, text: FundMatch('one', (FundOption('new', 'Dawn'),)))
    result = module.understand(ctx, turn('and Dawn?'), Slots(skill_key='fund.returns', fund_id='old'))
    assert result.route == 'pattern' and result.skill_key == 'fund.returns' and result.slots.fund_id == 'new'


def test_rejected_model_output_is_recorded_without_question_text(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import Slots
    calls = []
    monkeypatch.setattr(module, 'record_degraded', lambda *args: calls.append(args))
    class Classifier:
        def top3(self, text): return [('portfolio.total_value', .4)]
        def pick(self, text, keys): return 'made.up'
    result = module.understand(context(), turn('Nila has ₹47,55,900'), Slots(), classifier=Classifier())
    assert result.route == 'asked'
    assert calls == [('mira', 'classifier_invalid', 'understand', 'Classifier returned an unsupported choice')]


def test_every_registered_example_keeps_its_own_answer():
    from app.services.mira.registry import all_skills
    from app.services.mira.patterns import matching_keys
    from app.services.mira.understand import everyday_form
    wrong = [text for entry in all_skills() for _, text in entry.examples if list(matching_keys(everyday_form(text))) != [entry.key]]
    assert wrong == []


@pytest.mark.parametrize('text,key', [('allocation', 'portfolio.allocation'), ('the allocation of Asha', 'portfolio.allocation'),
                                      ('Show my sector allocation', None), ('What is the risk of losing my job?', None)])
def test_only_a_bare_word_is_completed(text, key):
    from app.services.mira.patterns import match_pattern
    from app.services.mira.understand import everyday_form
    found = match_pattern(everyday_form(text))
    assert found == key if key else found not in ('portfolio.allocation', 'fund.risk')
