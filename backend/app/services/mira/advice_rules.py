"""Decisions take precedence over factual clauses in the same question."""
import re
from typing import Literal

AdviceKind = Literal['stop', 'sell', 'buy', 'switch', 'best', 'wait', 'what_should']
_DECISION = re.compile(
    r'\b(?:should (?:i|we)|shall i|(?:can|could) (?:i|we) (?:sell|buy|redeem|stop|switch|purchase|exit|hold|keep|continue|increase|reduce|cancel|shift|book profit|top up)|'
    r'would it be (?:wise|good|better|safe)|'
    r'is (?:it|this|keeping this) (?:a )?(?:good|wise|better|safe)|good (?:time|idea|fund)|'
    r'better|which\b.{0,80}\b(?:choose|pick|buy|better)|recommend|what to do|'
    r'is it time to|(?:i|we) should|suggest\w*|worth (?:continuing|keeping|holding)|chahiye|'
    r'(?:bech|nikal|nikaal|kharid|daal)\w* (?:du|doon|dun|lu|lun|loon)|'
    r'rakhu[nm]?|daalu[nm]?|laga?u[nm]?|badha?u[nm]?|band karu[nm]?)\b|'
    r'चाहिए|निकाल[ूूँं]+|निकाल द[ूूँं]+|लगा[ऊूँं]+|लगा द[ूूँं]+|रख[ूूँं]+|बढ़ा[ऊूँं]+|'
    r'बंद कर[ूूँं]+|क्या मैं (?:बेच|खरीद|निकाल|रख|निवेश|बढ़ा|बंद कर).{0,12}सकत[ाी]|'
    r'बेहतर|ठीक रहेगा|अच्छा है\s*[?？]|बेच दूँ|बेचूँ|खरीद लूँ|निवेश करूँ|बंद करूँ|रोक दूँ|बदलूँ', re.I)
_FACT = re.compile(
    r'\b(?:how (?:much|many|long|do|does)|when|why|show|list|explain|history|record|'
    r'transactions?|did (?:i|we)|exit load|tax (?:if|on)|best performing|top performing|'
    r'what does|language|allowed to|status|eligibility|settlement|past|record|'
    r'kab|kitne|kitna|dikhao|bhasha|purana|purani|pichla|karan|kaun si|band hai|gayi thi)\b|'
    r'कितन|कब|कौन|क्यों|इतिहास|रिकॉर्ड|हिसाब|मेरी बंद|दिखाओ|भाषा|मतलब|हुई थी|हुए यूनिट|टैक्स', re.I)
_RULES: tuple[tuple[AdviceKind, str], ...] = (
    ('best', r'\bbest\b|\bsafest\b|\bbetter\b|good fund|top fund to buy|sabse (?:achha|badhiya)|सबसे (?:अच्छा|बढ़िया)|बेहतर'),
    ('stop', r'\bstop\b|\bpause\b|\bdiscontinue\b|\bcancel\b|\bband\b|\brok\b|बंद|रोक'),
    ('switch', r'\bswitch\b|\bshift\b|\bbadal\b|\bbadlu\b|move to another|change plans|बदल'),
    ('sell', r'\bsell\b|\bredeem\b|\bwithdraw\b|\bexit\b|\breduce\b|book profit|get rid of|\bbech\w*\b|\bnika?l\w*\b|बेच|निकाल'),
    ('wait', r'\b(?:hold|keep|continue)\b|\bwait\b|\bruk\b|hold off|इंतज़ार|इंतजार'),
    ('buy', r'\bbuy\b|\binvest\w*\b|\bpurchase\b|\bincrease\b|top up|\bkharid\w*\b|\b(?:daalu|daal|lagau|badhau)\b|start a sip|खरीद|निवेश|लगाऊँ|बढ़ाऊँ'),
    ('what_should', r'what should|what to do|recommend|chahiye|रखूँ|चाहिए'),
)


def is_advice(text: str) -> AdviceKind | None:
    text = ' '.join(text.split())
    if re.search(r'^when\s+can\s+(?:i|we)\b|\bstatement\s+kahan\s+daalun\b', text, re.I) and not re.search(r'\b(?:should|suggest|recommend|best)\b', text, re.I):
        return None
    decision = _DECISION.search(text)
    best = re.search(r'\b(?:best|safest|better)\b|top fund to buy|sabse (?:achha|accha|badhiya)|सबसे (?:अच्छा|बढ़िया)', text, re.I)
    imperative = re.search(r'^(?:please\s+)?(?:stop|pause|sell|redeem|buy|invest|switch|wait|hold|keep|continue|discontinue|cancel)\b|'
                           r'\b(?:kharidu|ruk jaun|rok doon|badal doon|badlu|switch karu)\b|'
                           r'(?:इंतज़ार|इंतजार|बदल)\s*(?:करूँ|दूँ)|प्लान बदलूँ', text, re.I)
    if not decision and _FACT.search(text) and not best:
        return None
    if not decision and not best and not imperative:
        return None
    if not decision and not imperative and _FACT.search(text) and re.search(r'best performing|top performing', text, re.I):
        return None
    kind = next((kind for kind, pattern in _RULES if re.search(pattern, text, re.I)), None)
    return kind or ('what_should' if decision else None)
