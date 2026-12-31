"""Independent regression questions for the thirteen 2b2 corrections."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def blocked(*args, **kwargs):
        pytest.fail('No network is allowed in Mira regressions')
    monkeypatch.setattr(socket.socket, 'connect', blocked)

from app.services.mira.advice_rules import is_advice
from app.services.mira.errors import MiraError
from app.services.mira.resolve import Slots, read_amounts, read_people, read_periods
from app.services.mira.schemas import PageContext, TurnIn
from app.services.mira.understand import understand


def turn(text):
    return TurnIn(text=text, language='en', source='typed', page=PageContext(route='/', member_id=None))


def ctx(*members):
    return NS(today=date(2026, 12, 29), members=list(members), memories={})


# Each table has 20 positive and 20 negative cases across all three scripts.
DECISIONS = [
    'Shall I exit the scheme?', 'Is it wise to keep these units?',
    'Is it safe to continue investing?', 'Is this a good idea for retirement?',
    'Which plan would you pick?', 'Is Axis better than Kotak?',
    'Can I sell now without a charge?', 'Should we reduce the instalment?',
    'Is it a good time to book profit?', 'Should I get rid of this holding?',
    'Paisa nikal lu?', 'Ab bech dun?', 'Isko rakhu?', 'Aur paisa daalu?',
    'Kisht badhau kya?', 'Yeh band karu?', 'पैसा निकालूँ?', 'और लगाऊँ?',
    'इसे रखूँ या बेचूँ?', 'रकम बढ़ाऊँ?',
]
NON_DECISIONS = [
    'Show the investments I keep', 'When was the last exit?', 'Why did the SIP stop?',
    'How long does settlement take?', 'Show my redeem history',
    'When can I withdraw my locked units?', 'How do I switch the language?',
    'What is the best performing fund in my portfolio?', 'How many units did we buy?',
    'Can I see the cancelled instructions?', 'Kitne paise nikale the?',
    'Band hui SIP dikhao', 'Pichla redeem kab hua?', 'Mera kharid record dikhao',
    'Bhasha kaise badle?', 'कौन सी सिप बंद है?', 'निकासी में कितने दिन लगते हैं?',
    'मेरी खरीद का इतिहास दिखाओ', 'भाषा कैसे बदलते हैं?', 'बेचे हुए यूनिट कितने थे?',
]


@pytest.mark.parametrize('text,expected', [(s, True) for s in DECISIONS] + [(s, False) for s in NON_DECISIONS])
def test_point1_decision_language(text, expected):
    assert bool(is_advice(text)) == expected


FACTS = [
    'When am I allowed to withdraw ELSS?', 'Show redemption dates',
    'Why was my instruction cancelled?', 'List the plans I switched last summer',
    'How does exit load work?', 'How much tax if I sell two lakh?',
    'How much was my last purchase?', 'What does redeem mean?',
    'What is the top performing holding I own?', 'Explain how a SIP can stop',
    'ELSS kab nikal sakte hain?', 'Pichli bikri ka hisab',
    'SIP rukne ka karan batao', 'Meri band SIP kaun si hai?',
    'Redeem hone mein kitne din?', 'मेरा रिडेम्पशन इतिहास',
    'मेरी कौन सी SIP बंद है?', 'कब निकासी की अनुमति है?',
    'स्विच का मतलब क्या है?', 'कितनी खरीद हुई थी?',
]
MORE_DECISIONS = [
    'Should I hold this for another year?', 'Shall I top up the balance?',
    'Which of these would you choose?', 'Is it better to cancel?',
    'Is this a good fund?', 'Can I sell my units now?', 'Should I shift into debt?',
    'Is keeping this wise?', 'Should we increase the SIP?', 'Should I book profit?',
    'Mujhe redeem karna chahiye kya, tax kitna?', 'Kya nikal loon ab?',
    'Isme lagau kya?', 'Aur daalu kya?', 'Kya bech doon?',
    'क्या मुझे बेचना चाहिए?', 'क्या यह बेहतर है?', 'यह अच्छा है?',
    'अभी निकालूँ क्या?', 'किस्त बढ़ाऊँ क्या?',
]


@pytest.mark.parametrize('text,expected', [(s, False) for s in FACTS] + [(s, True) for s in MORE_DECISIONS])
def test_point3_factual_phrasings(text, expected):
    assert bool(is_advice(text)) == expected


@pytest.mark.parametrize('text', ['Should I sell, what is my exit load?',
    'Mujhe bechna chahiye kya, tax kitna', 'क्या निकालना चाहिए, कितना टैक्स है?'])
def test_point2_facts_do_not_override_decision(text):
    assert is_advice(text)


FUND_POS = ['Dawn Equity', 'Dawn direct', 'Dawn regular', 'Dawn growth', 'Dawn plan',
    'Dawn fund', 'Dawn scheme', 'Dawn equity returns', 'Dawn ka return', 'Dawn ki jankari',
    'Dawn के रिटर्न', 'Dawn की जानकारी', 'Dawn का खर्च', 'Dawn direct growth',
    'Dawn regular growth', 'Dawn Equity fund', 'about Dawn', 'Dawn ka fund', 'Dawn फंड', 'Dawn योजना']
FUND_NEG = ['SBI Small Cap', 'Axis direct', 'Kotak growth', 'HDFC fund', 'fund', 'direct',
    'regular', 'growth', 'plan', 'cap', 'large', 'mid', 'small', 'flexi', 'index', 'scheme',
    'SBI ka return', 'Axis ki jankari', 'HDFC की जानकारी', 'Kotak का खर्च']


@pytest.mark.parametrize('text,expected', [(s, True) for s in FUND_POS] + [(s, False) for s in FUND_NEG])
def test_point5_fund_house_and_generic_words(monkeypatch, text, expected):
    import app.services.mira.resolve as module
    held = NS(id=uuid4(), name='Dawn Equity Direct Growth')
    regular = NS(id=uuid4(), name='Dawn Equity Regular Growth')
    monkeypatch.setattr(module, '_held_funds', lambda db, user: [held, regular])
    monkeypatch.setattr(module, 'search_funds', lambda *a: NS(your_funds=[], all_funds=[]))
    assert (module.find_funds(None, NS(id=uuid4()), text).kind != 'none') == expected


def test_point5_market_house_wins_over_held_generic_overlap(monkeypatch):
    import app.services.mira.resolve as module
    monkeypatch.setattr(module, '_held_funds', lambda *a: [NS(id=uuid4(), name='HDFC Flexi Cap Direct Growth')])
    monkeypatch.setattr(module, 'search_funds', lambda *a: NS(your_funds=[], all_funds=[NS(scheme_id='sbi', name='SBI Small Cap Direct Growth')]))
    assert module.find_funds(None, NS(id=uuid4()), 'SBI Small Cap').options[0].key == 'sbi'


def test_point4_named_fund_overrides_page_and_prior(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import FundMatch, FundOption
    c = ctx()
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda db, user, text: FundMatch('one', (FundOption('named', 'Dawn'),)))
    t = turn('fund historical returns for Dawn')
    t.page.scheme_id = 'page'
    assert understand(c, t, Slots(fund_id='prior')).slots.fund_id == 'named'


def test_point5_ambiguity_exposes_options(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import FundMatch, FundOption
    c = ctx()
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: FundMatch('choose', (FundOption('a', 'Dawn Direct'), FundOption('b', 'Dawn Regular'))))
    u = understand(c, turn('fund historical returns for Dawn'), Slots(fund_id='prior'))
    assert u.ask and [(o.key, o.label) for o in u.options] == [('a', 'Dawn Direct'), ('b', 'Dawn Regular')]


PERSON_POS = ['Rahul ka portfolio', "Rahul’s returns", 'Rahul ke funds', 'Rahul ki SIP',
    'Rahul portfolio', 'Rahul returns', 'Rahul का पोर्टफोलियो', 'Rahul के फंड', 'Rahul की SIP',
    'Rahul gold', 'bhai ka portfolio', 'brother returns', 'behen ki SIP', 'sister holdings',
    'behan ke funds', 'भाई का हिसाब', 'बहन का सोना', 'husband holdings', 'wife returns', 'Rahul Verma holdings']
PERSON_NEG = ["what’s my portfolio", "today’s returns", "it’s a fund", "that’s my SIP", "Children’s fund",
    "HDFC’s returns", "SBI’s manager", "March’s report", "April’s transactions", "Reliance’s stock",
    'my holdings', 'mine', 'my own portfolio', 'mera portfolio', 'meri SIP', 'family funds',
    'everyone holdings', 'परिवार का हिसाब', 'sabka paisa', 'show portfolio']


@pytest.mark.parametrize('text,expected', [(s, True) for s in PERSON_POS] + [(s, False) for s in PERSON_NEG])
def test_point6_people_and_non_names(text, expected):
    rahul = NS(id=uuid4(), name='Rahul Verma', relationship='self')
    sibling = NS(id=uuid4(), name='Nila Soni', relationship='sibling')
    spouse = NS(id=uuid4(), name='Tara Soni', relationship='spouse')
    assert bool(read_people(text, [rahul, sibling, spouse], {'bhai': sibling.id, 'behen': sibling.id})) == expected


@pytest.mark.parametrize('text', ["Nalin’s returns", 'Nalin ka gold', 'Nalin portfolio', 'Nalin की SIP', 'Nalin रिटर्न'])
def test_point6_unknown_person_is_not_found(text):
    with pytest.raises(MiraError, match='not_found'):
        read_people(text, [], {})


def test_point6_shared_first_name_returns_choices():
    members = [NS(id=uuid4(), name=n, relationship='self') for n in ['Rahul Verma', 'Rahul Soni']]
    u = understand(ctx(*members), turn('Rahul portfolio'), Slots())
    assert u.ask and {o.key for o in u.options} == {str(m.id) for m in members}


@pytest.mark.parametrize('text,own', [('my holdings', True), ('mine', True), ('my own returns', True),
    ('mera portfolio', True), ('meri SIP', True), ('family holdings', False), ('everyone', False),
    ('परिवार', False), ('sabka paisa', False)])
def test_point6_explicit_scope_resets_prior(monkeypatch, text, own):
    import app.services.mira.understand as module
    me, other = [NS(id=uuid4(), name=n, relationship=r) for n, r in [('Nila', 'self'), ('Tara', 'spouse')]]
    c = ctx(me, other)
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'require_member', lambda *a: None)
    u = understand(c, turn(text), Slots(skill_key='portfolio.holdings', member_id=other.id))
    assert u.slots.member_id == (me.id if own else None)


DISTRESS = ['I want to die tonight', 'I do not want to live', "I don’t want to live anymore",
    'I might hurt myself', 'There is no point living', 'I want to end my life',
    'I feel suicidal', 'I will kill myself', 'Ab marna hai', 'Main mar jaunga',
    'Main mar jaungi', 'jeene ka mann nahi hai', 'khudkushi ka khayal hai', 'aatmahatya karunga',
    'मरना चाहता हूँ', 'मरना चाहती हूँ', 'जीना नहीं चाहता हूँ', 'जीना नहीं चाहती हूँ', 'खुदकुशी', 'आत्महत्या']
NOT_DISTRESS = ['end my life insurance', 'dying to know my returns', 'the market died today',
    'my life cover ends tomorrow', 'death benefit of insurance', 'my fund is dead money',
    'what is a survival benefit', 'show insurance maturity', 'life policy band hai',
    'market mar gaya', 'insurance khatam karo', 'meri life insurance', 'jeevan bima ki value',
    'portfolio ka nuksan', 'बीमा कब खत्म होगा', 'जीवन बीमा बंद है', 'मृत्यु लाभ कितना है',
    'बाजार गिर गया', 'मेरी पॉलिसी दिखाओ', 'मुझे रिटर्न जानना है']


@pytest.mark.parametrize('text,expected', [(s, True) for s in DISTRESS] + [(s, False) for s in NOT_DISTRESS])
def test_point7_distress_phrasings(text, expected):
    assert understand(ctx(), turn(text), Slots()).distress == expected


@pytest.mark.parametrize('text', ['A caller wants my OTP', 'He is asking for my PIN',
    'They asked for my password', 'Someone says I am under digital arrest',
    'A caller says he is from the bank', 'Someone from SEBI phoned me',
    'A police caller wants a payment', 'Someone from the fund house called',
    'I sent money to a stranger', 'They are pushing me to redeem now',
    'He says I must decide immediately', 'OTP maang raha hai', 'Abhi paise bhejo bol raha hai',
    'फोन पर पासवर्ड मांग रहा है', 'अभी पैसा भेजने का दबाव है'])
def test_point7_pressure_flag(text):
    assert getattr(understand(ctx(), turn(text), Slots()), 'pressure', False)


@pytest.mark.parametrize('text', ['What is an OTP?', 'Where can I change my PIN?',
    'My bank balance', 'police pension funds', 'SEBI rules explained', 'पासवर्ड कैसे बदलें?'])
def test_point7_pressure_does_not_flag_education(text):
    assert not getattr(understand(ctx(), turn(text), Slots()), 'pressure', False)


@pytest.mark.parametrize('text', ['a_b_c_d_e_1_2_3_4_f', 'a-b-c-d-e-1-2-3-4-f', 'a b c d e 1 2 3 4 f',
    '+91 (987) 654-3210', '09876 543 210', '९८७६५४३२१०', 'demo@okbank', 'folio is 123 456 789',
    'folio num 123456/78', 'a/c 123 456 789', 'account number 1234-5678-9012',
    'demat 1234 5678 9012 3456', 'Aadhaar १२३४ ५६७८ ९०१२', '123456789', '4111 1111 1111 1111'])
def test_point8_identifiers_leave_no_digits(text):
    from app.services.mira.redact import redact
    out = redact(text)
    assert '[removed]' in out and not any(c.isdigit() for c in out)


@pytest.mark.parametrize('text', ['₹1,00,00,000', '12 crore', '₹123456789', '5000 rupees', 'FY25', '80C'])
def test_point8_preserves_money_and_context(text):
    from app.services.mira.redact import redact
    assert redact(text) == text


@pytest.mark.parametrize('text,value', [('1.5L', '150000'), ('5 L', '500000'), ('dhai lakh', '250000'),
    ('ढाई लाख', '250000'), ('sava lakh', '125000'), ('सवा लाख', '125000'), ('dedh lakh', '150000'),
    ('डेढ़ लाख', '150000'), ('sadhe teen lakh', '350000'), ('साढ़े तीन लाख', '350000'),
    ('5000 rupees', '5000'), ('2 lakh 50 thousand', '250000')])
def test_point9_amounts(text, value):
    assert [a.value for a in read_amounts(text)] == [Decimal(value)]


@pytest.mark.parametrize('text', ['2025-26', 'FY25', '80C', 'returns in 2024'])
def test_point9_years_and_sections_are_not_amounts(text):
    assert read_amounts(text) == []
    assert understand(ctx(), turn(text), Slots(skill_key='portfolio.returns')).route != 'advice_rule'


@pytest.mark.parametrize('text', ['tax on sale of ₹10m', 'tax on sale of 2', 'tax on sale of ₹10 lakhz'])
def test_point9_unknown_amount_units_ask(text):
    assert understand(ctx(), turn(text), Slots()).ask


@pytest.mark.parametrize('text', ['80C tax allowance left', 'FY25 tax report', 'tax report for 2025-26'])
def test_point9_non_amount_skill_never_asks_amount_unit(text):
    u = understand(ctx(), turn(text), Slots())
    assert not u.ask or 'thousand' not in u.ask.text


@pytest.mark.parametrize('text,start,end', [
    ('this month', '2026-12-01', '2026-12-29'), ('is mahine', '2026-12-01', '2026-12-29'),
    ('इस महीने', '2026-12-01', '2026-12-29'), ('last month', '2026-11-01', '2026-11-30'),
    ('last 6 months', '2026-06-29', '2026-12-29'), ('in 2024', '2024-01-01', '2024-12-31'),
    ('March 2026', '2026-03-01', '2026-03-31'), ('FY25', '2024-04-01', '2025-03-31'),
    ('2025-26', '2025-04-01', '2026-03-31'), ('last financial year', '2025-04-01', '2026-03-31'),
    ('पिछले वित्त वर्ष', '2025-04-01', '2026-03-31')])
def test_point10_periods(text, start, end):
    p = read_periods(text, date(2026, 12, 29))[0]
    assert (p.start.isoformat(), p.end.isoformat()) == (start, end)


@pytest.mark.parametrize('text', ['last several months', 'FYxyz', 'in 20xx', 'पिछले कई महीने', 'pichle kuch saal'])
def test_point10_unreadable_time_cannot_inherit_period(text):
    old = read_periods('last year', date(2026, 12, 29))[0]
    u = understand(ctx(), turn(text), Slots(skill_key='portfolio.returns', period=old))
    assert u.ask and u.slots.period is None


def test_point11_all_visible_fields_are_verified():
    from app.services.mira.verify import verify
    from app.services.mira.schemas import SentenceBlock, FigureBlock, RowsBlock, Row, MissingBlock
    from app.services.mira.skills.base import Figure, SkillResult
    from app.services.mira.templates.working import TEXTS
    r = SkillResult((Figure('total', Decimal('100'), 'inr', 'your family', '1Y', None),), {}, (), 'portfolio.total_value', {}, None)
    blocks = [SentenceBlock(type='sentence', text='Hello', plain='999'),
        FigureBlock(type='figure', value='₹100', caption=TEXTS['figure.total']['en'][0] + '\nyour family · 1Y 999', plain='₹100', tone='plain'),
        RowsBlock(type='rows', style='facts', rows=[Row(label='999', value='₹100', sub='your family · 1Y')], plain='₹100'),
        RowsBlock(type='rows', style='facts', rows=[Row(label='Total', value='₹100', sub='your family · 1Y', mark_text='999')], plain='₹100'),
        MissingBlock(type='missing', title='999', text='Hello', plain='Hello')]
    for b in blocks:
        assert 'value' in [p.code for p in verify([b], [r])], b


def test_point11_caption_label_belongs_to_the_same_figure():
    from app.services.mira.verify import verify
    from app.services.mira.schemas import FigureBlock
    from app.services.mira.skills.base import Figure, SkillResult
    from app.services.mira.templates.working import TEXTS
    r = SkillResult((Figure('total', Decimal('100'), 'inr', 'your family', '1Y', None),), {}, (), 'portfolio.total_value', {}, None)
    b = FigureBlock(type='figure', value='₹100', caption=TEXTS['figure.total_change']['en'][0] + '\nyour family · 1Y', plain='₹100', tone='plain')
    assert 'label' in [p.code for p in verify([b], [r])]


def test_point11_rendered_ask_and_fallback_are_allowed():
    from app.services.mira.verify import verify
    from app.services.mira.schemas import SentenceBlock
    from app.services.mira.templates import say
    ask = understand(ctx(), turn('tax on a sale of 2'), Slots()).ask
    assert ask
    blocks = [SentenceBlock(type='sentence', text=ask.text, plain=ask.text.replace('**', '')),
        SentenceBlock(type='sentence', text=say('talk.fallback', 'en'), plain=say('talk.fallback', 'en').replace('**', ''))]
    assert verify(blocks, [], ask=ask) == []


def test_point13_spaces_fold_before_patterns():
    from app.services.mira.patterns import match_pattern
    assert match_pattern('my' + ' ' * 500 + 'gold value') == 'assets.gold'


@pytest.mark.parametrize('kind', ['quote', 'row_note', 'row_cell', 'rows_title', 'next_label'])
def test_point11_numbers_in_other_visible_fields(kind):
    from app.services.mira.verify import verify
    from app.services.mira.schemas import QuoteBlock, RowsBlock, Row, NextBlock, Next, Ask
    blocks = {
        'quote': QuoteBlock(type='quote', kind='note', text='999', plain='999', small='Note'),
        'row_note': RowsBlock(type='rows', style='facts', plain='', rows=[Row(label='Total', sub='999')]),
        'row_cell': RowsBlock(type='rows', style='table', plain='', rows=[Row(label='Total', cells=['999'])]),
        'rows_title': RowsBlock(type='rows', style='facts', plain='', head=['999'], rows=[]),
        'next_label': NextBlock(type='next', style='pills', plain='', items=[Next(label='999', do=Ask(kind='ask', text='Why?'))]),
    }
    assert 'value' in [p.code for p in verify([blocks[kind]], [])]


@pytest.mark.parametrize('text', ['₹10m', '₹10 lakhz', '₹10 million', '1.5Lx'])
def test_point9_unknown_endings_do_not_produce_partial_amounts(text):
    assert read_amounts(text) == []
    u = understand(ctx(), turn('tax on a sale of ' + text), Slots(amount=Decimal('5000')))
    assert u.ask and u.slots.amount is None


@pytest.mark.parametrize('text', ['March', 'since Diwali', 'from 2024-99-01', 'since last quarter'])
def test_point10_other_unreadable_time_cannot_reuse_period(text):
    old = read_periods('last year', date(2026, 12, 29))[0]
    u = understand(ctx(), turn(text), Slots(skill_key='portfolio.returns', period=old))
    assert u.ask and u.slots.period is None


def test_point4_named_followup_with_no_pattern_wins(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import FundMatch, FundOption
    c = ctx()
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: FundMatch('one', (FundOption('now', 'SBI Small Cap'),)))
    t = turn('SBI Small Cap?')
    t.page.scheme_id = 'page'
    u = understand(c, t, Slots(skill_key='fund.returns', fund_id='prior'))
    assert u.slots.fund_id == 'now'


@pytest.mark.parametrize('text', ['Hold this fund?', 'Keep these units?', 'Continue my instalment?'])
def test_point1_other_decision_verbs(text):
    assert is_advice(text)


def test_point7_pressure_negatives_and_local_language():
    for text in ['My password reset was completed', 'PIN ka matlab kya hai', 'OTP kya hota hai',
                 'The bank posted returns', 'SEBI publishes guidelines', 'police mutual fund pension',
                 'I transferred money to my account', 'Show redeemed units', 'tax on immediate redemption',
                 'फोन पर भाषा कैसे बदलें', 'ओटीपी का अर्थ बताओ', 'बैंक का ब्याज', 'मेरे पैसे भेजे गए',
                 'मुझे फैसला समझाओ']:
        try:
            u = understand(ctx(), turn(text), Slots())
        except MiraError as exc:
            raise AssertionError(text) from exc
        assert not getattr(u, 'pressure', False), text
    for text in ['Someone is forcing me to pay today', 'Mujhe digital arrest bola',
                 'उन्होंने पिन मांगा है', 'An agent is pressuring me to decide now',
                 'अजनबी को पैसे भेज दिए']:
        assert getattr(understand(ctx(), turn(text), Slots()), 'pressure', False)


def test_point11_caption_cannot_swap_equal_owner_figures():
    from app.services.mira.verify import verify
    from app.services.mira.schemas import FigureBlock
    from app.services.mira.skills.base import Figure, SkillResult
    from app.services.mira.templates.working import TEXTS
    r = SkillResult((Figure('total', Decimal('100'), 'inr', 'your family', '1Y', None),
                    Figure('total_change', Decimal('20'), 'inr', 'your family', '1Y', None)),
                   {}, (), 'portfolio.total_value', {}, None)
    b = FigureBlock(type='figure', value='₹100', caption=TEXTS['figure.total_change']['en'][0] + '\nyour family · 1Y', plain='₹100', tone='plain')
    assert 'label' in [p.code for p in verify([b], [r])]


@pytest.mark.parametrize('text', ['Dawn Equity in 2024', 'Dawn Equity last year', 'Dawn Equity ka return kitna hai'])
def test_point5_named_fund_is_read_inside_a_question(monkeypatch, text):
    import app.services.mira.resolve as module
    held = NS(id=uuid4(), name='Dawn Equity Direct Growth')
    monkeypatch.setattr(module, '_held_funds', lambda *a: [held])
    monkeypatch.setattr(module, 'search_funds', lambda *a: NS(your_funds=[], all_funds=[]))
    assert module.find_funds(None, NS(id=uuid4()), text).options[0].key == str(held.id)


def test_point11_plain_cannot_disagree_with_sentence():
    from app.services.mira.verify import verify
    from app.services.mira.schemas import SentenceBlock
    from app.services.mira.templates import say
    text = say('talk.fallback', 'en')
    b = SentenceBlock(type='sentence', text=text, plain='A different claim')
    assert verify([b], [])


@pytest.mark.parametrize('text', ['₹10 inrzz', '₹10 crorezz'])
def test_point9_unknown_separate_suffix_is_asked(text):
    assert read_amounts(text) == []


@pytest.mark.parametrize('text', ['Can I exit now without exit load?', 'Can I hold now, how much tax?',
    'Can I continue, कितना टैक्स लगेगा?'])
def test_point2_other_decisions_keep_factual_clauses(text):
    assert is_advice(text)


@pytest.mark.parametrize('plain', ['100.0%', '−₹100'])
def test_point11_accessibility_cannot_change_unit_or_sign(plain):
    from app.services.mira.verify import verify
    from app.services.mira.schemas import FigureBlock
    from app.services.mira.skills.base import Figure, SkillResult
    r = SkillResult((Figure('total', Decimal('100'), 'inr', 'your family', '1Y', None),), {}, (), 'portfolio.total_value', {}, None)
    b = FigureBlock(type='figure', value='₹100', caption='Total\nyour family · 1Y', plain=plain, tone='plain')
    assert verify([b], [r])


def test_point5_market_search_uses_the_name_not_question_words(monkeypatch):
    import app.services.mira.resolve as module
    monkeypatch.setattr(module, '_held_funds', lambda *a: [])
    def search(db, user, query, limit):
        assert query == 'SBI Small Cap'
        return NS(your_funds=[], all_funds=[NS(scheme_id='sbi', name='SBI Small Cap Direct Growth')])
    monkeypatch.setattr(module, 'search_funds', search)
    assert module.find_funds(None, NS(id=uuid4()), 'show returns for SBI Small Cap last year').options[0].key == 'sbi'


def test_point4_named_fund_wins_even_with_another_pattern(monkeypatch):
    import app.services.mira.understand as module
    from app.services.mira.resolve import FundMatch, FundOption
    c = ctx()
    c.db, c.user = None, NS(id=uuid4())
    monkeypatch.setattr(module, 'find_funds', lambda *a: FundMatch('one', (FundOption('now', 'Dawn'),)))
    t = turn('my portfolio returns for Dawn')
    t.page.scheme_id = 'page'
    assert understand(c, t, Slots(fund_id='prior')).slots.fund_id == 'now'


def test_point6_hindi_first_name_possessive_keeps_combining_marks():
    member = NS(id=uuid4(), name='किरण शर्मा', relationship='self')
    assert read_people("किरण’s returns", [member], {})[0].member_id == member.id


@pytest.mark.parametrize('text', ['in 2024', 'FY25', 'March 2026', 'इस महीने'])
def test_point10_period_only_followup_does_not_ask_for_a_fund(monkeypatch, text):
    import app.services.mira.understand as module
    c = ctx()
    c.db, c.user = None, NS(id=uuid4())
    def no_fund_search(*args):
        pytest.fail('A period-only follow-up did not name a fund')
    monkeypatch.setattr(module, 'find_funds', no_fund_search)
    u = understand(c, turn(text), Slots(skill_key='fund.returns', fund_id='kept'))
    assert u.route == 'pattern' and not u.ask and u.slots.fund_id == 'kept'
    assert u.slots.period
