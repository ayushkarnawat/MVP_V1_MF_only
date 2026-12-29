"""Advice intent precedes factual routing, without blocking descriptions of past trades."""
import re
from typing import Literal

AdviceKind = Literal['stop', 'sell', 'buy', 'switch', 'best', 'wait', 'what_should']
_FACTS = re.compile(r'how much|how many|did i|transactions?|exit load|tax (?:if|on)|कितना टैक्स', re.I)
_RULES: tuple[tuple[AdviceKind, str], ...] = (
    ('best', r'\bbest\b|\bsafest\b|top fund to buy|sabse (?:achha|badhiya)|सबसे (?:अच्छा|बढ़िया)'),
    ('stop', r'\bstop\b|\bpause\b|\bdiscontinue\b|\bband\b|\brok\b|बंद|रोक'),
    ('switch', r'\bswitch\b|\bbadal\b|\bbadlu\b|move to another|change plans|बदल'),
    ('sell', r'\bsell\b|\bredeem\b|\bwithdraw\b|\bbech\b|बेच|निकाल दूँ'),
    ('buy', r'\bbuy\b|\binvest\b|\bpurchase\b|\bkharid\w*\b|start a sip|खरीद|निवेश करूँ'),
    ('wait', r'\bwait\b|\bruk\b|hold off|इंतज़ार|इंतजार'),
    ('what_should', r'what should|what to do|recommend|kya karna chahiye|क्या करना चाहिए'),
)


def is_advice(text: str) -> AdviceKind | None:
    if _FACTS.search(text) and not re.search(r'should i|should we|करना चाहिए', text, re.I):
        return None
    return next((kind for kind, pattern in _RULES if re.search(pattern, text, re.I)), None)
