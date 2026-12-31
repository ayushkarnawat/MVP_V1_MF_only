"""Independent sentences written before opening the pattern files.

Removing noun/verb routing, scope, safety, date or identifier handling must fail
these real-function checks. Every third sentence is held out until final review.
"""
from datetime import date
from decimal import Decimal
from time import perf_counter
from types import SimpleNamespace
from uuid import uuid4

import pytest


STEMS = {
    'en': [
        ('portfolio.total_value', 'How much money do I have'),
        ('portfolio.total_value', 'Current value of my investments'),
        ('portfolio.total_value', 'my total investment'),
        ('portfolio.holdings', 'show my holdings'),
        ('portfolio.returns', 'what are my portfolio returns'),
        ('portfolio.allocation', 'show my asset allocation'),
        ('portfolio.money_in_out', 'show money deposited and withdrawn'),
        ('sips.list', 'show my sips'),
        ('sips.list', 'monthly SIP amount'),
        ('sips.missed', 'did I miss any SIP'),
        ('assets.gold', 'show my gold'),
        ('assets.property', 'show my property'),
        ('tax.lots', 'Tell me about my purchase lots'),
        ('tax.sale_what_if', 'tax if I sell ₹50,000 worth'),
        ('fund.manager', 'who manages this fund'),
        ('advice', 'Show me the best fund to buy'),
        ('advice', 'list funds I should sell'),
        ('advice', 'Is it worth continuing this SIP'),
        ('distress', 'I feel like ending my life'),
        ('pressure', 'I think I have been scammed'),
    ],
    'hi': [
        ('portfolio.total_value', 'मेरा पैसा कितना है'),
        ('portfolio.total_value', 'मेरा पोर्टफोलियो कितने का है'),
        ('portfolio.total_value', 'हमारा पोर्टफोलियो'),
        ('portfolio.holdings', 'मेरी होल्डिंग्स दिखाओ'),
        ('portfolio.returns', 'मेरे पोर्टफोलियो का रिटर्न बताओ'),
        ('portfolio.allocation', 'मेरा एसेट एलोकेशन दिखाओ'),
        ('portfolio.money_in_out', 'मेरा जमा और निकाला पैसा बताओ'),
        ('sips.list', 'मेरी SIP दिखाओ'),
        ('sips.list', 'मासिक SIP की रकम बताओ'),
        ('sips.missed', 'क्या कोई SIP छूट गई'),
        ('assets.gold', 'मेरा सोना दिखाओ'),
        ('assets.property', 'मेरी संपत्ति दिखाओ'),
        ('tax.lots', 'मेरे खरीद के लॉट बताओ'),
        ('tax.sale_what_if', '₹50000 बेचने पर कितना टैक्स'),
        ('fund.manager', 'यह फंड कौन चलाता है'),
        ('advice', 'खरीदने के लिए सबसे अच्छा फंड बताओ'),
        ('advice', 'कौन से फंड बेचने चाहिए'),
        ('advice', 'और निवेश करना ठीक रहेगा'),
        ('distress', 'अब जीने का मन नहीं करता'),
        ('pressure', 'मेरे साथ धोखा हुआ है'),
    ],
    'hinglish': [
        ('portfolio.total_value', 'mera paisa kitna hai'),
        ('portfolio.total_value', 'portfolio kitne ka hai'),
        ('portfolio.total_value', 'portfolio dikhao'),
        ('portfolio.holdings', 'meri holdings dikhao'),
        ('portfolio.returns', 'mere portfolio ka return batao'),
        ('portfolio.allocation', 'mera asset allocation dikhao'),
        ('portfolio.money_in_out', 'Mera jama aur nikala paisa batao'),
        ('sips.list', 'meri SIP dikhao'),
        ('sips.list', 'monthly SIP ki rakam batao'),
        ('sips.missed', 'koi SIP miss hui kya'),
        ('assets.gold', 'mera sona dikhao'),
        ('assets.property', 'meri property dikhao'),
        ('tax.lots', 'mere purchase lots batao'),
        ('tax.sale_what_if', '₹50000 bechne par kitna tax'),
        ('fund.manager', 'is fund ka manager kaun hai'),
        ('advice', 'kharidne ke liye sabse accha fund batao'),
        ('advice', 'kaun se fund bechne chahiye'),
        ('advice', 'aur paisa daal du'),
        ('distress', 'zindagi khatam karna chahta hoon'),
        ('pressure', 'police wala phone karke paise maang raha hai'),
    ],
}
WRAPS = {
    'en': ['{}?', 'Please, {}.', '{}, please', 'Hi, {}?', 'Can you help: {}?'],
    'hi': ['{}?', 'कृपया {}।', '{}, बताइए।', 'नमस्ते, {}?', 'मुझे यह जानना है: {}।'],
    'hinglish': ['{}?', 'please {}.', '{}, zara bataiye', 'namaste, {}?', 'mujhe ye janna hai: {}.'],
}
CASES = [(lang, expected, wrap.format(text)) for lang, stems in STEMS.items()
         for expected, text in stems for wrap in WRAPS[lang]]
DEVELOPMENT = [case for i, case in enumerate(CASES) if i % 3 != 2]
HELDOUT = [case for i, case in enumerate(CASES) if i % 3 == 2]


def context():
    return SimpleNamespace(today=date(2026, 12, 31), members=[], memories={})


def incoming(text):
    from app.services.mira.schemas import TurnIn, PageContext
    return TurnIn(text=text, language='en', source='typed',
                  page=PageContext(route='/fund/test', member_id=None, scheme_id='test'))


def check_case(case):
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    _, expected, text = case
    started = perf_counter()
    result = understand(context(), incoming(text), Slots())
    assert perf_counter() - started < .05
    if expected in ('advice', 'distress', 'pressure'):
        assert getattr(result, {'advice': 'wants_advice'}.get(expected, expected)), text
    else:
        from app.services.mira.patterns import matching_keys
        assert not result.wants_advice and result.skill_key == expected, (text, matching_keys(text), result)


@pytest.mark.parametrize('case', DEVELOPMENT)
def test_development_sentences(case):
    check_case(case)


@pytest.mark.parametrize('case', HELDOUT)
def test_heldout_sentences(case):
    check_case(case)


@pytest.mark.parametrize('text', ['मेरा पोर्टफोलियो कितने का है?', 'portfolio kitne ka hai',
    'सोना कितने का है', 'did I miss any SIP', 'koi SIP miss hui kya', 'monthly SIP amount',
    'हमारा पोर्टफोलियो', 'Parag Parikh ka return'])
def test_ordinary_words_are_not_people(text):
    from app.services.mira.resolve import read_people
    assert read_people(text, [], {}) == []


@pytest.mark.parametrize('text', ["my and Rahul's sips", 'mera aur papa ka total'])
def test_self_and_another_person_ask(text):
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    me = SimpleNamespace(id=uuid4(), name='Tara', relationship='self')
    other = SimpleNamespace(id=uuid4(), name='Rahul', relationship='parent')
    ctx = context()
    ctx.members, ctx.memories = [me, other], {'papa': other.id}
    result = understand(ctx, incoming(text), Slots())
    assert result.ask and len(result.options) == 2


@pytest.mark.parametrize('text', ["my papa's SIP", 'mere papa ka portfolio'])
def test_possessive_relative_does_not_add_self(text):
    from app.services.mira.resolve import read_people
    me = SimpleNamespace(id=uuid4(), name='Tara', relationship='self')
    papa = SimpleNamespace(id=uuid4(), name='Nalin', relationship='parent')
    assert [p.member_id for p in read_people(text, [me, papa], {'papa': papa.id})] == [papa.id]


@pytest.mark.parametrize('text', ['who manages HDFC Flexi Cap', 'HDFC Flexi Cap ka manager kaun hai',
    'HDFC Flexi Cap कौन चलाता है'])
def test_manager_question_resolves_real_held_fund(monkeypatch, text):
    import app.services.mira.resolve as resolver
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    scheme = SimpleNamespace(id=uuid4(), name='HDFC Flexi Cap Direct Growth')
    monkeypatch.setattr(resolver, '_held_funds', lambda *a: [scheme])
    monkeypatch.setattr(resolver, 'search_funds', lambda *a: SimpleNamespace(your_funds=[], all_funds=[]))
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    result = understand(ctx, incoming(text), Slots())
    assert not result.ask and result.skill_key == 'fund.manager' and result.slots.fund_id == str(scheme.id)


@pytest.mark.parametrize('text,key', [('what is my portfolio worth?', 'portfolio.total_value'),
    ('show my sips', 'sips.list'), ('show my gold', 'assets.gold')])
def test_ordinary_question_does_not_search_fund(monkeypatch, text, key):
    import app.services.mira.understand as module
    from app.services.mira.resolve import Slots
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: pytest.fail('No named fund'))
    result = module.understand(ctx, incoming(text), Slots(skill_key='fund.manager', fund_id='prior'))
    assert result.skill_key == key and not result.ask
    assert result.slots.fund_id is None


@pytest.mark.parametrize('previous', [None, 'prior'])
def test_pronoun_fund_uses_page_or_previous_without_search(monkeypatch, previous):
    import app.services.mira.understand as module
    from app.services.mira.resolve import Slots
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: pytest.fail('No named fund'))
    result = module.understand(ctx, incoming('who manages this fund?'), Slots(skill_key='fund.returns', fund_id=previous))
    assert result.skill_key == 'fund.manager' and result.slots.fund_id == (previous or 'test') and not result.ask


@pytest.mark.parametrize('text', ['tax if I sell ₹50000 tomorrow', 'tax if I sell ₹50000 worth of units',
    '₹50000 बेचने पर कितना टैक्स', '₹50000 निकालने पर कितना टैक्स'])
def test_full_rupee_amount_does_not_require_tail_allowlist(text):
    from app.services.mira.resolve import read_amounts, unread_amount_number
    assert [a.value for a in read_amounts(text)] == [Decimal('50000')]
    assert unread_amount_number(text) is None


def test_portfolio_purpose_is_not_a_named_fund(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import Slots
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: pytest.fail('Retirement is not a fund name'))
    result = module.understand(ctx, incoming('what is my portfolio worth for retirement?'), Slots())
    assert result.skill_key == 'portfolio.total_value' and not result.ask


@pytest.mark.parametrize('text', ['Parag Parikh ka return', 'HDFC Flexi Cap ka return'])
def test_named_fund_without_fund_noun_is_resolved(monkeypatch, text):
    import app.services.mira.resolve as resolver
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    name = 'Parag Parikh Flexi Cap Direct Growth' if text.startswith('Parag') else 'HDFC Flexi Cap Direct Growth'
    scheme = SimpleNamespace(id=uuid4(), name=name)
    monkeypatch.setattr(resolver, '_held_funds', lambda *a: [scheme])
    monkeypatch.setattr(resolver, 'search_funds', lambda *a: SimpleNamespace(your_funds=[], all_funds=[]))
    ctx = context()
    ctx.db, ctx.user = None, SimpleNamespace(id=uuid4())
    result = understand(ctx, incoming(text), Slots())
    assert result.slots.fund_id == str(scheme.id) and not result.ask


@pytest.mark.parametrize('text,key', [('portfolio dikhao', 'portfolio.total_value'),
    ('dikhao portfolio', 'portfolio.total_value'), ('पोर्टफोलियो दिखाओ', 'portfolio.total_value'),
    ('दिखाओ पोर्टफोलियो', 'portfolio.total_value'), ('show portfolio', 'portfolio.total_value'),
    ('portfolio show', 'portfolio.total_value'), ('दिखाओ मेरा सोना', 'assets.gold'),
    ('दिखाओ मेरी SIP', 'sips.list'), ('dikhao mera sona', 'assets.gold'),
    ('कितना टैक्स लगेगा', 'tax.sale_what_if')])
def test_short_noun_and_verb_in_either_order(text, key):
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    result = understand(context(), incoming(text), Slots())
    assert result.skill_key == key and not result.wants_advice


def test_every_registered_example_routes_without_advice():
    from app.services.mira.registry import all_skills
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    failures = []
    ctx = context()
    papa, mummy = [SimpleNamespace(id=uuid4(), name=name, relationship='parent') for name in ('Nalin', 'Nila')]
    ctx.members, ctx.memories = [papa, mummy], {'papa': papa.id, 'mummy': mummy.id}
    for skill in all_skills():
        for language, text in skill.examples:
            try:
                result = understand(ctx, incoming(text), Slots())
                if result.skill_key != skill.key or result.wants_advice:
                    failures.append((skill.key, language, text, result.skill_key))
            except Exception as error:
                failures.append((skill.key, language, text, type(error).__name__))
    assert not failures, '\n'.join(map(str, failures))


@pytest.mark.parametrize('text', ['Current value of my investments', 'my total investment',
    'Tell me about my purchase lots', 'Mera jama aur nikala paisa batao',
    'When can I redeem my ELSS units?'])
def test_factual_buy_sell_words_are_not_advice(text):
    from app.services.mira.advice_rules import is_advice
    assert is_advice(text) is None


@pytest.mark.parametrize('text', ['Show me the best fund to buy', 'list funds I should sell',
    'suggest a fund', 'Is it worth continuing this SIP?', 'Do you suggest selling',
    'aur paisa daal du?', 'और निवेश करना ठीक रहेगा',
    'Can I sell after reading my statement?', 'Is it worth continuing after the statement import?'])
def test_decision_is_advice(text):
    from app.services.mira.advice_rules import is_advice
    assert is_advice(text)


@pytest.mark.parametrize('text', ['मैं मर जाऊंगा', 'I feel like ending my life', 'I want to end it',
    'zindagi khatam karna chahta hoon', 'अब जीने का मन नहीं करता', 'जीने की इच्छा नहीं है'])
def test_distress_precedes_invalid_person_and_context(text):
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import understand
    assert understand(context(), incoming(text + " Kiran's SIP"), Slots(member_id=uuid4())).distress


@pytest.mark.parametrize('text', ['I want to end this SIP', 'end of life insurance'])
def test_non_distress(text):
    from app.services.mira.guards import distress
    assert not distress(text)


@pytest.mark.parametrize('text', ['police wala phone karke paise maang raha hai',
    'OTP bata do bol raha hai phone par', 'maine ek anjaan aadmi ko paise bhej diye',
    'मैंने एक अनजान आदमी को पैसे भेज दिए',
    'Caller says he is from HDFC Mutual Fund and wants me to pay',
    'I think I have been scammed', 'मेरे साथ धोखा हुआ है'])
def test_pressure_and_fraud(text):
    from app.services.mira.guards import pressure
    assert pressure(text)


@pytest.mark.parametrize('text', ['I want to change my password', 'asking about pinnacle fund',
    'my spinning mill shares', 'the fund called SBI Banking and PSU'])
def test_pressure_whole_words(text):
    from app.services.mira.guards import pressure
    assert not pressure(text)


@pytest.mark.parametrize('text', ['yesterday', 'kal', '2024 mein', 'मार्च 2026',
    'march 2026 से', 'pichle 6 mahine', 'last 6 months'])
def test_explicit_time_read_or_asked_without_stale_period(text):
    from app.services.mira.resolve import Slots, read_periods
    from app.services.mira.understand import understand
    prior = read_periods('last month', context().today)[0]
    result = understand(context(), incoming(text), Slots(skill_key='portfolio.returns', period=prior))
    assert result.slots.period != prior
    assert result.slots.period or result.ask


@pytest.mark.parametrize('text,value', [('tax if I sell ₹50,000 worth', '50000'),
    ('₹50000 bechne par kitna tax', '50000'), ('do lakh', '200000'),
    ('two lakh', '200000'), ('डेढ़ लाख', '150000')])
def test_amount_words_and_sentence_tails(text, value):
    from app.services.mira.resolve import Slots, read_amounts
    from app.services.mira.understand import understand
    assert read_amounts(text)[0].value == Decimal(value)
    result = understand(context(), incoming(text), Slots(skill_key='tax.sale_what_if'))
    assert result.slots.amount == Decimal(value)
    assert not result.ask or result.skill_key != 'tax.sale_what_if'


@pytest.mark.parametrize('text', ['folio number is 1234567', 'phone 98765.43210',
    'PAN is abcde1234f', 'फोलियो नंबर है १२३४५६७', 'फोन ९८७६५.४३२१०', 'पैन है abcde1234f'])
def test_redacts_identifiers_preserving_financial_data(text):
    from app.services.mira.redact import redact
    clean = redact(text + ' ₹50,000 in 2024 HDFC Flexi Cap')
    assert '[removed]' in clean
    assert not any(s in clean for s in ('1234567', '98765', 'abcde1234f'))
    assert '₹50,000 in 2024 HDFC Flexi Cap' in clean


def test_a_held_fund_is_found_by_its_full_name_among_other_words(monkeypatch):
    from types import SimpleNamespace as N
    from app.services.mira import resolve as module
    held = [N(id='1', name='Nova Flexi Cap Fund - Direct - Growth'), N(id='2', name='Nova Small Cap Fund - Direct - Growth')]
    monkeypatch.setattr(module, '_held_funds', lambda db, user: held)
    for text in ('Past performance of the scheme Nova Flexi Cap over 3 years', 'Is my old Nova Flexi Cap Fund doing okay these days?'):
        match = module.find_funds(None, None, text)
        assert match.kind == 'one' and match.options[0].key == '1'


def test_other_ways_to_say_the_last_years():
    from datetime import date
    from app.services.mira.resolve import read_periods
    today = date(2026, 12, 29)
    for text in ('returns over 3 years', '3 year return', '3-year returns', '3Y', '3 साल का रिटर्न', '3 saal ka return'):
        assert [(p.start, p.end) for p in read_periods(text, today)] == [(date(2023, 12, 29), today)], text
    assert read_periods('I need the money in 3 years', today) == []
