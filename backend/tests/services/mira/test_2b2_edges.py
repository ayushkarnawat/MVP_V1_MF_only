"""Boundary regressions for the correction packet; all searches stay local."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest

from app.services.mira.advice_rules import is_advice
from app.services.mira.errors import MiraError
from app.services.mira.resolve import Slots, read_amounts, read_people, read_periods
from app.services.mira.schemas import PageContext, TurnIn
from app.services.mira.understand import understand


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    monkeypatch.setattr(socket.socket, 'connect', lambda *a, **k: pytest.fail('Network forbidden'))


def context(*members):
    return NS(today=date(2026, 12, 30), members=members, memories={})


def turn(text):
    return TurnIn(text=text, language='en', source='typed', page=PageContext(route='/', member_id=None))


@pytest.mark.parametrize('text', [
    'Could we hold these units?', 'Would it be wise to redeem?', 'Can we reduce the SIP?',
    'Mera paisa nikaal lun?', 'Kya isko rakhun?', 'Naya paisa lagaun?',
    'Kya kisht badhaun?', 'SIP band karun?', 'Kya plan badal doon?',
    'क्या पैसे निकालूं?', 'क्या इसे रखूं?', 'अब लगा दूं?', 'निवेश बढ़ाऊं?',
    'क्या सिप बंद करूं?', 'क्या मैं बेच सकता हूँ?',
])
def test_decision_variants_are_advice(text):
    assert is_advice(text)


@pytest.mark.parametrize('text', [
    'ELSS withdrawal eligibility', 'Redemption settlement time', 'Cancelled SIP status',
    'I want my redemption history', 'My stopped SIPs', 'Past purchases and sales',
    'SIP ruk gayi thi', 'Meri SIP band hai', 'Purani bikri ke len den',
    'मेरी बंद सिप', 'खरीदे यूनिट का रिकॉर्ड', 'बिक्री का पुराना हिसाब',
])
def test_factual_noun_phrases_are_not_decisions(text):
    assert is_advice(text) is None


def test_hindi_access_question_is_not_a_financial_decision():
    assert is_advice('क्या मैं सिप इतिहास देख सकता हूँ?') is None


def test_full_name_beats_shared_first_name():
    a, b = [NS(id=uuid4(), name=n, relationship='sibling') for n in ('Rahul Verma', 'Rahul Soni')]
    assert [p.member_id for p in read_people('Rahul Soni ka portfolio', [a, b], {})] == [b.id]


@pytest.mark.parametrize('text', [
    "HDFC Mutual Fund’s returns", "Aditya Birla Sun Life's funds", 'Tata Motors ka stock',
    "Larsen & Toubro's shares", 'ICICI Prudential ke funds', 'Nippon India ki holdings',
    'आज की SIP', 'कल के रिटर्न', 'म्यूचुअल फंड का पोर्टफोलियो', 'इस महीने का हिसाब',
])
def test_companies_houses_and_time_words_are_not_people(text):
    assert read_people(text, [], {}) == []


@pytest.mark.parametrize('text', ['Kiran ka portfolio', 'किरण की SIP', "Kiran’s gold"])
def test_unknown_and_unseen_person_share_error(text):
    errors = []
    for memories in ({}, {'Kiran': uuid4()}):
        with pytest.raises(MiraError) as error:
            read_people(text, [], memories)
        errors.append((error.value.code, error.value.message))
    assert errors[0] == errors[1]


@pytest.mark.parametrize('text', ['Nalin tax', 'Nalin vault', 'Nalin journal', 'नलिन का टैक्स',
    'Nalin fund', 'Nalin debt', 'Nalin costs'])
def test_unknown_person_before_other_skill_words_is_not_found(text):
    with pytest.raises(MiraError, match='not_found'):
        read_people(text, [], {})


def test_reset_scope_overrides_old_person_chip(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.schemas import Chip
    me, sibling = [NS(id=uuid4(), name=n, relationship=r) for n, r in [('Kiran', 'self'), ('Tara', 'sibling')]]
    c = context(me, sibling)
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'require_member', lambda *a: None)
    t = turn('my own portfolio returns')
    t.chips = [Chip(kind='person', key=str(sibling.id), label='Tara')]
    u = understand(c, t, Slots(member_id=sibling.id))
    assert u.slots.member_id == me.id


def test_remembered_alias_is_case_insensitive():
    member = NS(id=uuid4(), name='Nila Soni', relationship='sibling')
    assert [p.member_id for p in read_people('CHACHA ka portfolio', [member], {'Chacha': member.id})] == [member.id]


def test_named_fund_uses_all_identifying_words(monkeypatch):
    import app.services.mira.resolve as module
    held = NS(id=uuid4(), name='SBI Small Cap Direct Growth')
    market = NS(scheme_id='large', name='SBI Large Cap Direct Growth')
    monkeypatch.setattr(module, '_held_funds', lambda *a: [held])
    monkeypatch.setattr(module, 'search_funds', lambda *a: NS(your_funds=[], all_funds=[market]))
    match = module.find_funds(None, NS(id=uuid4()), 'SBI Large Cap')
    assert match.kind == 'one' and match.options[0].key == 'large'


FUND_QUESTIONS = [
    'Please show Dawn Equity', 'How did Dawn Equity perform?', 'Tell me about Dawn Equity',
    'What is Dawn Equity worth?', 'Give the details for Dawn Equity',
    'Show the expense ratio for Dawn Equity', 'Who manages Dawn Equity?',
    'Dawn Equity ka kharcha kitna hai?', 'Dawn Equity ki purani kamai batao',
    'Dawn Equity ke bare mein batao', 'Mujhe Dawn Equity dikhao',
    'Dawn Equity ka jokhim batao', 'Dawn Equity ka manager kaun hai?',
    'Dawn Equity की जानकारी दिखाओ', 'Dawn Equity का खर्च कितना है?',
    'Dawn Equity का पुराना रिटर्न', 'Dawn Equity कौन चलाता है?',
    'Dawn Equity के बारे में बताओ', 'मुझे Dawn Equity दिखाओ', 'Dawn Equity का जोखिम कितना है?',
]
NOT_THIS_FUND = [
    'Please show SBI Small Cap', 'How did Axis Large Cap perform?', 'Tell me about HDFC Flexi Cap',
    'What is Kotak Equity worth?', 'Show only direct funds', 'Show a growth plan',
    'Tell me about the index scheme', 'SBI Small Cap ka kharcha kitna hai?',
    'HDFC ki purani kamai batao', 'Axis ke bare mein batao', 'Mujhe Kotak dikhao',
    'Small cap ka jokhim batao', 'Direct plan ka manager kaun hai?',
    'SBI की जानकारी दिखाओ', 'HDFC का खर्च कितना है?', 'Axis का पुराना रिटर्न',
    'Kotak कौन चलाता है?', 'इंडेक्स के बारे में बताओ', 'मुझे रेगुलर प्लान दिखाओ',
    'स्मॉल कैप का जोखिम कितना है?',
]


@pytest.mark.parametrize('text,match', [(q, True) for q in FUND_QUESTIONS] + [(q, False) for q in NOT_THIS_FUND])
def test_point5_natural_fund_questions(monkeypatch, text, match):
    import app.services.mira.resolve as module
    monkeypatch.setattr(module, '_held_funds', lambda *a: [NS(id=uuid4(), name='Dawn Equity Direct Growth')])
    monkeypatch.setattr(module, 'search_funds', lambda *a: NS(your_funds=[], all_funds=[]))
    assert (module.find_funds(None, NS(id=uuid4()), text).kind == 'one') == match


def test_named_fund_in_natural_question_overrides_both_contexts(monkeypatch):
    import app.services.mira.resolve as module
    held = NS(id=uuid4(), name='SBI Small Cap Direct Growth')
    monkeypatch.setattr(module, '_held_funds', lambda *a: [held])
    monkeypatch.setattr(module, 'search_funds', lambda *a: NS(your_funds=[], all_funds=[]))
    c = context()
    c.db, c.user = None, NS(id=uuid4())
    t = turn('What are the historical returns for SBI Small Cap?')
    t.page.scheme_id = 'page'
    u = understand(c, t, Slots(skill_key='fund.returns', fund_id='previous'))
    assert u.slots.fund_id == str(held.id) and not u.ask


@pytest.mark.parametrize('text,skill', [('Show my gold', 'assets.gold'),
    ("Show this fund's historical returns", 'fund.returns'), ('and Rahul?', 'fund.returns')])
def test_no_named_fund_keeps_context_without_spurious_search(monkeypatch, text, skill):
    import app.services.mira.understand as module
    member = NS(id=uuid4(), name='Rahul Verma', relationship='sibling')
    c = context(member)
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'require_member', lambda *a: None)
    monkeypatch.setattr(module, 'find_funds', lambda *a: pytest.fail('No fund was named'))
    t = turn(text)
    t.page.scheme_id = 'page'
    u = understand(c, t, Slots(skill_key=skill, fund_id='prior'))
    assert u.skill_key == skill and u.slots.fund_id == (None if skill == 'assets.gold' else 'prior') and not u.ask


@pytest.mark.parametrize('text,skill', [('What is the meaning of XIRR?', 'explain.term'),
    ('Give me a list of my holdings', 'portfolio.holdings')])
def test_preposition_does_not_make_an_ordinary_word_a_fund(monkeypatch, text, skill):
    import app.services.mira.understand as module
    c = context()
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: pytest.fail('No named fund'))
    u = understand(c, turn(text), Slots(skill_key=skill))
    assert u.route == 'pattern' and u.skill_key == skill and not u.ask


@pytest.mark.parametrize('text', [
    'I don t want to live', 'I do not wish to live', 'There is no point in my living',
    'jeene ka man nahi karta', 'mujhe marna hai', 'main khud ko nuksan pahunchana chahta hoon',
    'मैं जीना नहीं चाहती', 'मैं मरना चाहती हूं', 'खुद को चोट पहुँचाना चाहता हूँ',
])
def test_distress_additional_own_wordings(text):
    from app.services.mira.guards import distress
    assert distress(text)


@pytest.mark.parametrize('text', [
    'How can I end my life-insurance policy?', 'end my life insurance plan',
    'जीवन बीमा की अवधि खत्म', 'mar chuki policy ki details',
])
def test_distress_excludes_insurance_and_metaphor(text):
    from app.services.mira.guards import distress
    assert not distress(text)


@pytest.mark.parametrize('text', [
    'He told me to redeem immediately', 'She insists I pay today',
    'Someone is forcing a decision right now', 'They are asking me for the one time password',
    'Caller claims to represent HDFC Mutual Fund', 'The bank called asking for my passcode',
    'He says SEBI sent him on the phone', 'I already transferred cash to an unknown person',
    'woh bol raha hai abhi redeem karo', 'bank se bolkar phone kiya',
    'police wala kehkar call aaya', 'mujhse password puch raha hai',
    'वह कह रहा है अभी फैसला करो', 'आज ही भुगतान करने को मजबूर किया',
    'बैंक से होने का दावा करके फोन किया', 'अनजान व्यक्ति को पैसे दे दिए',
])
def test_pressure_or_fraud_phrasings(text):
    from app.services.mira.guards import pressure
    assert pressure(text)


@pytest.mark.parametrize('text', [
    'Show payments to my bank', 'How do I redeem online?', 'I decided to pay my bill today',
    'मेरा पिन कैसे बदलें', 'bank ke charges batao', 'SEBI mutual fund rules',
    'Where does the app ask me for a password?', 'Why does the bank send OTPs?',
])
def test_pressure_does_not_block_normal_app_help(text):
    from app.services.mira.guards import pressure
    assert not pressure(text)


@pytest.mark.parametrize('text', ['How much must I pay in tax today?', 'Do I have to redeem units for this report?',
    'मुझे कितना टैक्स देना है?', 'Mujhe aaj kitna tax dena hai?'])
def test_own_obligation_is_not_external_pressure(text):
    from app.services.mira.guards import pressure
    assert not pressure(text)


@pytest.mark.parametrize('text', [
    '123456789012345678901234567890', '+91 98765 43210',
    'card 4111.1111.1111.1111', 'folio number: १२३४/५६७८/९०',
    'Aadhaar: 1234.5678.9012', 'ACCOUNT NUMBER IS 1234 5678 90',
    'demat IN12345612345678', 'folio is ABC-123456/78', 'a/c AB123456789',
])
def test_redaction_does_not_leave_identifier_fragments(text):
    from app.services.mira.redact import redact
    value = redact(text)
    assert '[removed]' in value and not any(c.isdigit() for c in value)


@pytest.mark.parametrize('text,value', [
    ('₹2 lakh 50 thousand', '250000'), ('Rs 5 L', '500000'),
    ('ढाई लाख पचास हजार', '300000'), ('1 lakh 25 thousand 500 rupees', '125500'),
])
def test_compound_amount_is_one_quantity(text, value):
    assert [a.value for a in read_amounts(text)] == [Decimal(value)]


@pytest.mark.parametrize('text', ['tax on a sale of ₹10m', 'tax on a sale of 2', 'tax on a sale of ₹2 lakhz',
    'tax on a sale of 5000'])
def test_bad_amount_discards_prior_amount(text):
    u = understand(context(), turn(text), Slots(skill_key='tax.sale_what_if', amount=Decimal('999')))
    assert u.ask and u.slots.amount is None


@pytest.mark.parametrize('text', ['tax on a sale of ₹10m or ₹5000', 'tax on a sale of ₹2 lakhz and 5 L'])
def test_unknown_ending_cannot_hide_beside_a_valid_amount(text):
    u = understand(context(), turn(text), Slots(skill_key='tax.sale_what_if', amount=Decimal('999')))
    assert u.ask and u.slots.amount is None


@pytest.mark.parametrize('text', ['recent months', 'during spring', 'अगले साल', 'is timahi', 'पिछली तिमाही'])
def test_unread_time_never_inherits_prior_period(text):
    prior = read_periods('FY25', date(2026, 12, 30))[0]
    u = understand(context(), turn(text), Slots(skill_key='portfolio.returns', period=prior))
    assert u.ask and u.slots.period is None


def test_equal_pattern_scores_ask_without_classifier_or_inherited_intent():
    class Classifier:
        def top3(self, text):
            pytest.fail('Equal pattern scores must ask before any model')
        def pick(self, text, keys):
            pytest.fail('Equal pattern scores must ask before any model')
    u = understand(context(), turn('my gold value and my property value'),
                    Slots(skill_key='portfolio.returns'), classifier=Classifier())
    assert u.ask and u.route == 'asked' and u.skill_key is None


def test_verify_no_number_exemption_for_fixed_or_missing_lines():
    from app.services.mira.schemas import SentenceBlock
    from app.services.mira.skills.base import SkillResult
    from app.services.mira.templates import say
    from app.services.mira.verify import verify
    text = say('check.one_figure', 'en')
    r = SkillResult((), {}, ('Missing 999 units',), 'portfolio.total_value', {}, None)
    for value in [text, r.missing[0]]:
        blocks = [SentenceBlock(type='sentence', text=value, plain=value)]
        assert ('value' in [p.code for p in verify(blocks, [r])]) == (value == text)


def test_verify_reads_row_notes_inside_action_jobs():
    from app.services.mira.schemas import ActionBlock, Job
    from app.services.mira.verify import verify
    job = Job(id='job', kind='note', status='ready', title='Note', person=None, steps=[], fields=[],
              papers=[dict(id='paper', name='Document', kind='note', place='vault', person=None,
                           note='There are 987 units')], blocks=[], needs=None, toast=None, can_undo=False)
    problems = verify([ActionBlock(type='action', plain='Note', job=job)], [])
    assert 'value' in [p.code for p in problems]


@pytest.mark.parametrize('text', ['Portfolio dikhao', 'Returns batao'])
def test_single_hindi_instruction_without_english_question_uses_hindi(text):
    assert understand(context(), turn(text), Slots()).language == 'hi'


def test_guard_folds_spaces_before_blocked_pattern():
    from app.services.mira.guards import guard
    assert not guard('You' + ' ' * 500 + 'should sell', allowed=None)


@pytest.mark.parametrize('text', ['A caller says he represents Nippon', 'He called claiming to be from HDFC',
    'कोई डिजिटल गिरफ्तारी बोल रहा है'])
def test_pressure_recognises_named_institutions_and_hindi_arrest(text):
    from app.services.mira.guards import pressure
    assert pressure(text)
