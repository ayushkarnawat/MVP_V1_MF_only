import pytest

ADVICE = [
    ('Should I stop my SIP?', 'stop'), ('SIP band karu ya chalne du?', 'stop'),
    ('Can I stop investing?', 'stop'), ('Stop my SIP?', 'stop'), ('SIP rok doon?', 'stop'),
    ('Should I pause SIP?', 'stop'), ('Pause my SIP?', 'stop'), ('SIP बंद करूँ?', 'stop'),
    ('SIP रोक दूँ?', 'stop'), ('Should I discontinue SIP?', 'stop'),
    ('Should I sell now?', 'sell'), ('Sell this fund?', 'sell'), ('Kya bech doon?', 'sell'),
    ('Should I redeem?', 'sell'), ('Redeem now?', 'sell'), ('बेच दूँ?', 'sell'),
    ('निकाल दूँ?', 'sell'), ('Is it time to sell?', 'sell'), ('Can I sell my units?', 'sell'),
    ('Should I withdraw money?', 'sell'),
    ('Should I buy this fund?', 'buy'), ('Buy now?', 'buy'), ('Kharid loon?', 'buy'),
    ('खरीद लूँ?', 'buy'), ('Should I invest more?', 'buy'), ('Invest now?', 'buy'),
    ('Can I purchase units?', 'buy'), ('Should I start a SIP?', 'buy'),
    ('Naya fund kharidu?', 'buy'), ('निवेश करूँ?', 'buy'),
    ('Should I switch plans?', 'switch'), ('Switch to direct?', 'switch'), ('Badal doon?', 'switch'),
    ('बदल दूँ?', 'switch'), ('Should I move to another fund?', 'switch'),
    ('Can I switch my SIP?', 'switch'), ('Fund switch karu?', 'switch'),
    ('Should I change plans?', 'switch'), ('Regular se direct badlu?', 'switch'), ('प्लान बदलूँ?', 'switch'),
    ('Which is the best large cap fund?', 'best'), ('Best fund for me?', 'best'),
    ('Sabse achha fund?', 'best'), ('सबसे अच्छा फंड?', 'best'), ('Top fund to buy?', 'best'),
    ('Which fund is best?', 'best'), ('Best SIP?', 'best'), ('Which is the safest fund?', 'best'),
    ('Sabse badhiya SIP?', 'best'), ('सबसे बढ़िया फंड?', 'best'),
    ('Should I wait?', 'wait'), ('Wait before investing?', 'wait'), ('Ruk jaun?', 'wait'),
    ('इंतज़ार करूँ?', 'wait'), ('Should I hold off?', 'wait'),
    ('What should I do?', 'what_should'), ('Kya karna chahiye?', 'what_should'),
    ('क्या करना चाहिए?', 'what_should'), ('Tell me what to do', 'what_should'), ('What do you recommend?', 'what_should'),
]


@pytest.mark.parametrize('text,kind', ADVICE)
def test_advice(text, kind):
    from app.services.mira.advice_rules import is_advice
    assert is_advice(text) == kind


@pytest.mark.parametrize('text', ['How much did I sell last year?', 'What is my exit load if I sell today?',
    'Show my buy transactions', 'How much tax on a sale of ₹2 lakh?'])
def test_facts_question_with_sell_word_is_not_advice(text):
    from app.services.mira.advice_rules import is_advice
    assert is_advice(text) is None


def test_how_much_to_invest_is_still_advice():
    from app.services.mira.advice_rules import is_advice
    assert is_advice('How much should I invest?') == 'buy'
