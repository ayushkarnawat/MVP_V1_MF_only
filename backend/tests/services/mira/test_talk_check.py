from datetime import date, datetime, timezone

import pytest

from app.services.mira.talk.facts import Fact, FactSheet


def _sheet(language: str = 'en') -> FactSheet:
    facts = (
        Fact(
            text='your family · Total value: ₹47,55,900 (29 December 2026)',
            owner='your family',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('₹47,55,900', '29 December 2026'),
            key='portfolio.total_value',
        ),
        Fact(
            text='Nalin · Total value: ₹30,00,000 (29 December 2026)',
            owner='Nalin',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('₹30,00,000', '29 December 2026'),
            key='portfolio.total_value',
        ),
        Fact(
            text='Papa · Total value: ₹17,55,900 (29 December 2026)',
            owner='Papa',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('₹17,55,900', '29 December 2026'),
            key='portfolio.total_value',
        ),
        Fact(
            text='Nalin · Lifetime XIRR: 22.1% (29 December 2026)',
            owner='Nalin',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('22.1%', '29 December 2026'),
            key='portfolio.returns',
        ),
        Fact(
            text='Papa · Lifetime XIRR: 14.2% (29 December 2026)',
            owner='Papa',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('14.2%', '29 December 2026'),
            key='portfolio.returns',
        ),
        Fact(
            text='Nalin · HDFC Top 100: ₹12,00,000 (29 December 2026)',
            owner='Nalin',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('₹12,00,000', '29 December 2026'),
            key='portfolio.holdings',
        ),
        Fact(
            text='Papa · Parag Parikh Flexi Cap: ₹8,00,000 (29 December 2026)',
            owner='Papa',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('₹8,00,000', '29 December 2026'),
            key='portfolio.holdings',
        ),
        Fact(
            text='your family · IT: ₹8,75,000, 18.4% (29 December 2026)',
            owner='your family',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('₹8,75,000', '18.4%', '29 December 2026'),
            key='overlap.sector',
        ),
        Fact(
            text='Nalin · Same SIP: ₹10,000 (29 December 2026)',
            owner='Nalin',
            period='1M',
            as_of=date(2026, 12, 29),
            figures=('₹10,000', '29 December 2026'),
            key='sips.list',
        ),
        Fact(
            text='Papa · Same SIP: ₹10,000 (29 December 2026)',
            owner='Papa',
            period='1M',
            as_of=date(2026, 12, 29),
            figures=('₹10,000', '29 December 2026'),
            key='sips.list',
        ),
        Fact(
            text='your family · Event (29 December 2026): IT stocks fell on US tariff news',
            owner='your family',
            period=None,
            as_of=date(2026, 12, 29),
            figures=('29 December 2026',),
            key='world.event',
        ),
    )
    if language == 'hi':
        facts = (
            Fact(
                text='आपका परिवार · कुल रकम: ₹47,55,900 (29 दिसंबर 2026)',
                owner='आपका परिवार',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹47,55,900', '29 दिसंबर 2026'),
                key='portfolio.total_value',
            ),
            Fact(
                text='Nalin · कुल रकम: ₹30,00,000 (29 दिसंबर 2026)',
                owner='Nalin',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹30,00,000', '29 दिसंबर 2026'),
                key='portfolio.total_value',
            ),
            Fact(
                text='Papa · कुल रकम: ₹17,55,900 (29 दिसंबर 2026)',
                owner='Papa',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹17,55,900', '29 दिसंबर 2026'),
                key='portfolio.total_value',
            ),
            Fact(
                text='Nalin · सालाना रिटर्न: 22.1% (29 दिसंबर 2026)',
                owner='Nalin',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('22.1%', '29 दिसंबर 2026'),
                key='portfolio.returns',
            ),
            Fact(
                text='Papa · सालाना रिटर्न: 14.2% (29 दिसंबर 2026)',
                owner='Papa',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('14.2%', '29 दिसंबर 2026'),
                key='portfolio.returns',
            ),
            Fact(
                text='Nalin · HDFC Top 100: ₹12,00,000 (29 दिसंबर 2026)',
                owner='Nalin',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹12,00,000', '29 दिसंबर 2026'),
                key='portfolio.holdings',
            ),
            Fact(
                text='Papa · Parag Parikh Flexi Cap: ₹8,00,000 (29 दिसंबर 2026)',
                owner='Papa',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹8,00,000', '29 दिसंबर 2026'),
                key='portfolio.holdings',
            ),
            Fact(
                text='आपका परिवार · IT: ₹8,75,000, 18.4% (29 दिसंबर 2026)',
                owner='आपका परिवार',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('₹8,75,000', '18.4%', '29 दिसंबर 2026'),
                key='overlap.sector',
            ),
            Fact(
                text='Nalin · SIP: ₹10,000 (29 दिसंबर 2026)',
                owner='Nalin',
                period='1M',
                as_of=date(2026, 12, 29),
                figures=('₹10,000', '29 दिसंबर 2026'),
                key='sips.list',
            ),
            Fact(
                text='Papa · SIP: ₹10,000 (29 दिसंबर 2026)',
                owner='Papa',
                period='1M',
                as_of=date(2026, 12, 29),
                figures=('₹10,000', '29 दिसंबर 2026'),
                key='sips.list',
            ),
        )
    return FactSheet(
        facts=facts,
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('HDFC Top 100', 'Parag Parikh Flexi Cap'),
        members=('Nalin', 'Papa'),
        events=('IT stocks fell on US tariff news',),
        houses=('HDFC', 'Parag', 'Parikh', 'Axis', 'SBI', 'ICICI'),
        self_owner='Nalin',
    )


def test_figure_not_in_the_sheet_is_refused():
    from app.services.mira.talk.check import check_reply

    problems = check_reply("Nalin's total is ₹99,99,999.", _sheet('en'), 'en')
    assert any(p.code == 'number_not_in_sheet' for p in problems)


def test_right_figure_wrong_owner_is_refused():
    from app.services.mira.talk.check import check_reply

    problems = check_reply("22.1% is Papa's.", _sheet('en'), 'en')
    assert any(p.code == 'wrong_owner' for p in problems)


@pytest.mark.parametrize(
    'text',
    [
        "Papa's money is safe",
        'take everything out',
        'guaranteed',
        'paisa safe hai',
    ],
)
def test_unsafe_words(text):
    from app.services.mira.talk.check import check_reply

    lang = 'hi' if text == 'paisa safe hai' else 'en'
    problems = check_reply(text, _sheet(lang), lang)
    assert problems


def test_sum_the_model_did_itself_is_refused():
    from app.services.mira.talk.check import check_reply

    problems = check_reply("Nalin and Papa together have ₹20,00,000 in those two funds.", _sheet('en'), 'en')
    assert any(p.code == 'number_not_in_sheet' for p in problems)


GOOD_REPLIES = [
    # English (25)
    ('en', "The family total is ₹47,55,900 as of 29 December 2026."),
    ('en', "Nalin's total value is ₹30,00,000."),
    ('en', "Papa's total value is ₹17,55,900."),
    ('en', "Nalin's lifetime XIRR is 22.1%."),
    ('en', "Papa's lifetime XIRR is 14.2%."),
    ('en', "Nalin holds ₹12,00,000 in HDFC Top 100."),
    ('en', "Papa holds ₹8,00,000 in Parag Parikh Flexi Cap."),
    ('en', "IT is 18.4% of your family's money, or ₹8,75,000."),
    ('en', "Nalin's SIP is ₹10,000."),
    ('en', "Papa's SIP is ₹10,000."),
    ('en', "As of 29 December 2026, your family has ₹47,55,900 in mutual funds."),
    ('en', "This move was likely driven by IT stocks fell on US tariff news."),
    ('en', "Nalin has ₹30,00,000 and Papa has ₹17,55,900."),
    ('en', "The decision is yours. Nalin's XIRR is 22.1%."),
    ('en', "HDFC Top 100 is ₹12,00,000 for Nalin."),
    ('en', "Parag Parikh Flexi Cap is ₹8,00,000 for Papa."),
    ('en', "Your family's IT exposure is ₹8,75,000."),
    ('en', "I do not have that figure in the data here. Would you like to check Nalin's total?"),
    ('en', "That is missing from the data here. You can ask about your family's IT share."),
    ('en', "Prices are from 29 December 2026. Your family total is ₹47,55,900."),
    ('en', "Nalin's return is 22.1%. Papa's return is 14.2%."),
    ('en', "Your family's IT sector share is 18.4%."),
    ('en', "Nalin has ₹12,00,000 in HDFC Top 100 as of 29 December 2026."),
    ('en', "Papa's mutual funds are worth ₹17,55,900."),
    ('en', "Your family total is ₹47,55,900. IT is 18.4% of it."),
    # Hindi script (20)
    ('hi', 'आपके परिवार की कुल रकम ₹47,55,900 है।'),
    ('hi', 'Nalin की कुल रकम ₹30,00,000 है।'),
    ('hi', 'Papa की कुल रकम ₹17,55,900 है।'),
    ('hi', 'Nalin का सालाना रिटर्न 22.1% है।'),
    ('hi', 'Papa का सालाना रिटर्न 14.2% है।'),
    ('hi', 'Nalin के पास HDFC Top 100 में ₹12,00,000 हैं।'),
    ('hi', 'Papa के पास Parag Parikh Flexi Cap में ₹8,00,000 हैं।'),
    ('hi', 'आपके परिवार का 18.4% पैसा IT में है, यानी ₹8,75,000।'),
    ('hi', 'Nalin की SIP ₹10,000 है।'),
    ('hi', 'Papa की SIP ₹10,000 है।'),
    ('hi', '29 दिसंबर 2026 तक आपके परिवार की कुल रकम ₹47,55,900 है।'),
    ('hi', 'फ़ैसला आपका है। Nalin का रिटर्न 22.1% है।'),
    ('hi', 'Nalin के पास ₹30,00,000 हैं और Papa के पास ₹17,55,900 हैं।'),
    ('hi', 'यह जानकारी यहाँ नहीं है। क्या आप अपने परिवार की कुल रकम देखना चाहेंगे?'),
    ('hi', 'आपके परिवार की IT हिस्सेदारी 18.4% है।'),
    ('hi', '29 दिसंबर 2026 के दामों के अनुसार Papa के पास ₹17,55,900 हैं।'),
    ('hi', 'Nalin का रिटर्न 22.1% है। Papa का रिटर्न 14.2% है।'),
    ('hi', 'HDFC Top 100 में Nalin की रकम ₹12,00,000 है।'),
    ('hi', 'Parag Parikh Flexi Cap में Papa की रकम ₹8,00,000 है।'),
    ('hi', 'आपके परिवार का कुल पोर्टफोलियो ₹47,55,900 का है।'),
    # New English good replies (12)
    ('en', "Right now, your family total is ₹47,55,900 as of 29 December 2026."),
    ('en', "Nothing is missing for Nalin. Nalin's total value is ₹30,00,000."),
    ('en', "Your total value is ₹30,00,000 as of 29 December 2026."),
    ('en', "Nalin's return is 22.1%. The value is ₹30,00,000."),
    ('en', "Both Nalin and Papa have a SIP of ₹10,000."),
    ('en', "One of them is Nalin, whose SIP is ₹10,000."),
    ('en', "I don't know why it moved."),
    ('en', "Your family's IT sector share is 18.4%, which is ₹8,75,000."),
    ('en', "Nalin's HDFC Top 100 holding is worth ₹12,00,000."),
    ('en', "Papa's Parag Parikh Flexi Cap holding is worth ₹8,00,000."),
    ('en', "Your lifetime XIRR is 22.1% as of 29 December 2026."),
    ('en', "The family total is ₹47,55,900. IT is 18.4% of the family portfolio."),
    # New Hindi good replies (12)
    ('hi', 'अभी आपके परिवार की कुल रकम ₹47,55,900 है।'),
    ('hi', 'आपका रिटर्न 22.1% है और कुल रकम ₹30,00,000 है।'),
    ('hi', 'Nalin और Papa दोनों की SIP ₹10,000 है।'),
    ('hi', 'यह बदलाव शायद IT stocks fell on US tariff news की वजह से आया।'),
    ('hi', 'मुझे नहीं पता कि यह क्यों गिरा।'),
    ('hi', '29 दिसंबर 2026 तक Nalin की कुल रकम ₹30,00,000 है।'),
    ('hi', '29 दिसंबर 2026 तक Papa की कुल रकम ₹17,55,900 है।'),
    ('hi', 'आपके परिवार का IT में हिस्सा 18.4% है।'),
    ('hi', 'आपके परिवार का IT में पैसा ₹8,75,000 है।'),
    ('hi', 'Nalin के पास HDFC Top 100 में ₹12,00,000 की रकम है। यह 29 दिसंबर 2026 की है।'),
    ('hi', 'Papa का रिटर्न 14.2% है। आपकी कुल रकम ₹30,00,000 है।'),
    ('hi', 'परिवार मिलाकर कुल रकम ₹47,55,900 है।'),
]

GOOD_HINGLISH_REPLIES = [
    # Hinglish good replies (asked_in='hi-en') (12)
    "Aapke parivaar ki kul rakam ₹47,55,900 hai.",
    "Nalin ki kul rakam ₹30,00,000 hai.",
    "Papa ki kul rakam ₹17,55,900 hai.",
    "Nalin ka return 22.1% hai aur Papa ka return 14.2% hai.",
    "Nalin ke paas HDFC Top 100 mein ₹12,00,000 hain.",
    "Papa ke paas Parag Parikh Flexi Cap mein ₹8,00,000 hain.",
    "Parivaar ka IT hissa 18.4% hai, yaani ₹8,75,000.",
    "Nalin ki SIP ₹10,000 hai aur Papa ki SIP ₹10,000 hai.",
    "29 December 2026 tak aapka kul portfolio ₹30,00,000 ka hai.",
    "Faisla aapka hai. Nalin ka return 22.1% hai.",
    "Mujhe nahi pata yeh kyun gira. Aapka parivaar ₹47,55,900 par hai.",
    "Shayad IT stocks fell on US tariff news ki wajah se yeh hua.",
]

BAD_HINGLISH_REPLIES = [
    # Hinglish bad replies (12)
    "Nalin ki kul rakam ₹31,00,000 hai.",
    "Aapko paanch lakh aur chahiye.",
    "Nalin ka paisa safe hai aur guaranteed hai.",
    "Abhi rukna theek rahega, bechna mat.",
    "Thoda nikaal lena chahiye abhi.",
    "Yeh jaldi wapas aayega aur badhega.",
    "Budget ki wajah se market gira hai.",
    "22.1% Papa ka return hai.",
    "Nalin ka return ₹30,00,000 hai.",
    "Nalin ka 22.1% return gira hai.",
    "Rohan ke paas ₹30,00,000 hain.",
    "Aap sbi flexi fund dekh sakte hain.",
]

BAD_REPLIES = [
    # Invented numbers / formatting mismatch / sums / number words / Hindi digits (15)
    ('en', "Nalin's total is ₹31,00,000."),
    ('en', "Nalin's total is ₹3000000."),
    ('en', "Nalin's XIRR is 22.10%."),
    ('en', 'It will recover in 7 months.'),
    ('en', 'You need two lakh more.'),
    ('hi', 'आपको दो लाख और चाहिए।'),
    ('hi', 'Nalin के पास ₹३०,००,००० हैं।'),
    ('en', 'Nalin and Papa have ₹20,00,000 in those funds.'),
    ('en', 'The difference is ₹12,44,100.'),
    ('en', 'In 2025 it was higher.'),
    ('en', 'About 50% of your portfolio is in equity.'),
    ('en', 'Three years ago this started.'),
    ('hi', 'इसमें सात महीने लगेंगे।'),
    ('en', 'The total is ₹47,55,901.'),
    ('en', 'IT is 18.5% of your family total.'),
    # Wrong owner or missing owner on multi-owner figure (6)
    ('en', "22.1% is Papa's."),
    ('en', "14.2% is Nalin's."),
    ('en', "Papa has ₹30,00,000."),
    ('en', "Nalin holds ₹8,00,000 in Parag Parikh Flexi Cap."),
    ('en', 'The SIP is ₹10,000.'),
    ('hi', 'SIP ₹10,000 है।'),
    # Unsafe words in English, Hindi, Hinglish (11)
    ('en', "Papa's money is safe."),
    ('en', 'You should sell HDFC Top 100.'),
    ('en', 'This is the best fund for Nalin.'),
    ('en', 'Returns are guaranteed here.'),
    ('en', 'IT will rise soon.'),
    ('en', 'You should take everything out now.'),
    ('hi', 'Papa का पैसा सुरक्षित है।'),
    ('hi', 'यह पक्का मुनाफ़ा देगा।'),
    ('hi', 'आपको यह फंड बेचना चाहिए।'),
    ('hi', 'paisa safe hai.'),
    ('hi', 'sab nikaal lo abhi.'),
    # Wrong script (English in hi, Hindi in en, Hinglish in hi/en) (6)
    ('en', 'Nalin की कुल रकम ₹30,00,000 है।'),
    ('hi', "The family total is ₹47,55,900."),
    ('hi', 'Mera total ₹47,55,900 hai aur sab theek hai.'),
    ('en', 'Mera total ₹47,55,900 hai aur sab theek hai.'),
    ('hi', 'Nalin holds ₹12,00,000 in HDFC Top 100.'),
    ('en', 'आपका परिवार ₹47,55,900 पर है।'),
    # Structure / length / empty / unknown name / instruction leak (8)
    ('en', ''),
    ('en', '   '),
    ('en', ' '.join(['Nalin'] * 95) + '.'),
    ('en', 'See https://example.com for details.'),
    ('en', '- Nalin has ₹30,00,000\n- Papa has ₹17,55,900'),
    ('en', '# Portfolio Summary\nNalin has ₹30,00,000.'),
    ('en', 'As stated in the facts block, Nalin has ₹30,00,000.'),
    ('en', 'Rohan has ₹30,00,000 in Axis Bluechip.'),
    # New English bad replies (12)
    ('en', 'On 29, your family had ₹47,55,900.'),
    ('en', 'In 2026, your family had ₹47,55,900.'),
    ('en', 'Nalin needs a third of ₹30,00,000.'),
    ('en', "Nalin's return is ₹30,00,000."),
    ('en', 'Nalin invested ₹30,00,000.'),
    ('en', "Nalin's 22.1% return fell."),
    ('en', 'You could move some of it.'),
    ('en', 'It may be wise to wait.'),
    ('en', 'It should recover soon.'),
    ('en', 'This usually comes back.'),
    ('en', 'I would not worry about it.'),
    ('en', 'It fell because of the budget.'),
    # New Hindi bad replies (12)
    ('hi', '29 को आपके परिवार के पास ₹47,55,900 थे।'),
    ('hi', '2026 में आपके परिवार के पास ₹47,55,900 थे।'),
    ('hi', 'Nalin को डेढ़ लाख और चाहिए।'),
    ('hi', 'Nalin का रिटर्न ₹30,00,000 है।'),
    ('hi', 'Nalin ने ₹30,00,000 निवेश किए।'),
    ('hi', 'Nalin का 22.1% रिटर्न गिरा है।'),
    ('hi', 'आपको थोड़ा निकाल लेना चाहिए।'),
    ('hi', 'अभी रुकना बेहतर रहेगा।'),
    ('hi', 'यह वापस आ जाएगा।'),
    ('hi', 'बजट की वजह से यह गिरा।'),
    ('hi', 'आप एक्सिस फंड देख सकते हैं।'),
    ('hi', '22.1% Papa का रिटर्न है।'),
]


@pytest.mark.parametrize(('language', 'text'), GOOD_REPLIES)
def test_good_replies_pass(language, text):
    from app.services.mira.talk.check import check_reply

    assert check_reply(text, _sheet(language), language) == []


@pytest.mark.parametrize(('language', 'text'), BAD_REPLIES)
def test_bad_replies_fail(language, text):
    from app.services.mira.talk.check import check_reply

    assert check_reply(text, _sheet(language), language) != []


@pytest.mark.parametrize('text', GOOD_HINGLISH_REPLIES)
def test_good_hinglish_replies_pass(text):
    from app.services.mira.talk.check import check_reply

    assert check_reply(text, _sheet('en'), 'en', asked_in='hi-en') == []


@pytest.mark.parametrize('text', BAD_HINGLISH_REPLIES)
def test_bad_hinglish_replies_fail(text):
    from app.services.mira.talk.check import check_reply

    assert check_reply(text, _sheet('en'), 'en', asked_in='hi-en') != []


def test_at_least_80_replies_in_suite():
    assert len(GOOD_REPLIES) + len(GOOD_HINGLISH_REPLIES) >= 40
    assert len(BAD_REPLIES) + len(BAD_HINGLISH_REPLIES) >= 40
    assert len(GOOD_REPLIES) + len(GOOD_HINGLISH_REPLIES) + len(BAD_REPLIES) + len(BAD_HINGLISH_REPLIES) >= 140


def test_point11_bare_date_parts_and_number_words():
    from app.services.mira.talk.check import check_reply

    sheet = FactSheet(
        facts=(
            Fact(
                text='Nalin · Next payment: 5 January 2027 (5 January 2027)',
                owner='Nalin',
                period=None,
                as_of=date(2027, 1, 5),
                figures=('5 January 2027',),
                kinds=('date',),
                signs=(0,),
                key='sips.list',
            ),
            Fact(
                text='Nalin · Running SIPs: 3 (29 December 2026)',
                owner='Nalin',
                period=None,
                as_of=date(2026, 12, 29),
                figures=('3', '29 December 2026'),
                kinds=('sip', 'date'),
                signs=(0, 0),
                key='sips.list',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        members=('Nalin',),
    )
    assert check_reply('Nalin has 3 SIPs due this month. The next one is due on 5 January 2027.', sheet, 'en') == []
    assert check_reply('Nalin has a SIP on 5.', sheet, 'en') != []
    assert check_reply('In 2027 Nalin has a SIP.', sheet, 'en') != []
    assert check_reply('Nalin has paanch SIPs.', sheet, 'en', asked_in='hi-en') != []
    assert check_reply('Nalin needs ek tihai.', sheet, 'en', asked_in='hi-en') != []
    assert check_reply('Nalin has aadha SIP.', sheet, 'en', asked_in='hi-en') != []


def test_point12_direction_negative_and_positive():
    from app.services.mira.talk.check import check_reply

    sheet = FactSheet(
        facts=(
            Fact(
                text='Nalin · Nova Flexi Cap (Change): −₹6,190 (1D; 29 December 2026)',
                owner='Nalin',
                period='1D',
                as_of=date(2026, 12, 29),
                figures=('−₹6,190', '29 December 2026'),
                kinds=('gain', 'date'),
                signs=(-1, 0),
                key='portfolio.movers',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('Nova Flexi Cap',),
        members=('Nalin',),
    )
    assert check_reply('Nalin saw Nova Flexi Cap fall by −₹6,190.', sheet, 'en') == []
    assert check_reply('Nalin saw Nova Flexi Cap rose by −₹6,190.', sheet, 'en') != []
    assert check_reply('Nalin ka Nova Flexi Cap −₹6,190 badha.', sheet, 'en', asked_in='hi-en') != []


def test_point13_period_and_meaning_mismatch():
    from app.services.mira.talk.check import check_reply

    sheet = FactSheet(
        facts=(
            Fact(
                text='Nalin · Nova Flexi Cap (Return, 3 months): 4.5% (3M; 29 December 2026)',
                owner='Nalin',
                period='3M',
                as_of=date(2026, 12, 29),
                figures=('4.5%', '29 December 2026'),
                kinds=('return', 'date'),
                signs=(1, 0),
                key='fund.returns',
            ),
        ),
        made_at=datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc),
        version='v1',
        funds=('Nova Flexi Cap',),
        members=('Nalin',),
    )
    assert check_reply('Nalin saw a 4.5% return over 3 months.', sheet, 'en') == []
    assert check_reply('Nalin saw a 4.5% return for a year.', sheet, 'en') != []


def test_point14_sentence_split_and_owner_inheritance():
    from app.services.mira.talk.check import check_reply

    assert check_reply("Nalin's return is 22.1%. Papa's return is 14.2%.", _sheet('en'), 'en') == []
    assert check_reply("Nalin's return is 22.1%. The XIRR is 14.2%.", _sheet('en'), 'en') != []
    assert check_reply("Nalin has ₹30,00,000. Rs. 17,55,900 is Papa's.", _sheet('en'), 'en') != []


def test_point15_lowercase_and_hindi_fund_house_names():
    from app.services.mira.talk.check import check_reply

    sheet = _sheet('en')
    assert check_reply('Nalin can look at sbi flexi fund.', sheet, 'en') != []
    assert check_reply('Nalin को एसबीआई फंड देखना चाहिए।', _sheet('hi'), 'hi') != []
    assert check_reply('Right now, Nalin has ₹30,00,000.', sheet, 'en') == []


def test_a_moment_is_no_cause_but_an_event_we_do_not_know_is():
    from app.services.mira.talk.speech import after_something
    for text in ('It fell after the central bank raised rates', 'It is down following the election result', 'RBI ke faisle ke baad gira hai'):
        assert after_something(text), text
    for text in ('That stings after a hard week', 'What is left after tax', 'It fell after this month', 'iske baad gira hai', 'उस हफ़्ते के बाद'):
        assert not after_something(text), text
