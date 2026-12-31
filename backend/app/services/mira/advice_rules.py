"""Decisions take precedence over factual clauses in the same question."""
import re
from typing import Literal

from app.services.mira.text import fold

AdviceKind = Literal['stop', 'sell', 'buy', 'switch', 'best', 'wait', 'what_should']
_DECISION = re.compile(fold(
    r'\b(?:should (?:i|we)|shall (?:i|we)|(?:would|will) you (?:buy|sell|invest|keep|hold|stop|switch)|sips? (?:is |are )?too (?:small|big|low|high)|(?:can|could) (?:i|we) (?:sell|buy|redeem|stop|switch|purchase|exit|hold|keep|continue|increase|reduce|cancel|shift|book profit|top up)|'
    r'would it be (?:wise|good|better|safe)|'
    r'is (?:it|this|keeping this) (?:a )?(?:good|wise|better|safe)|good (?:time|idea|fund)|'
    r'better than(?!.{0,30}\b(?:nifty|sensex|index|benchmark|market|fd|fixed deposit|inflation|last)\b)|better (?:to|for me|for us|option|choice|idea|if i|off)|(?:which|what)\b.{0,60}\b(?:is|are|would be|will be) (?:the )?better|'
    r'which\b.{0,80}\b(?:choose|pick|buy)|recommend|what to do|'
    r'\btop\b.{0,40}\bto (?:buy|invest)\b|where (?:should|do|can|could) .{1,30}\b(?:go|invest|put)\b|invest\b.{0,40}\b(?:which|what) funds?\b|is it time to|(?:i|we) should|suggest\w*|worth (?:continuing|keeping|holding)|chahiye|'
    r'(?:bech|nikal|nikaal|kharid|daal|rok|ruk|kar|rakh|le|chalne|badha|laga)\w* (?:du|doon|dun|doo|lu|lun|loon)|'
    r'(?:lagana|rakhna|bechna|lena|nikalna|kharidna|daalna|karna) (?:sahi|theek|thik|ac+hh?a)|(?:rakhte|bechte|kharidte) ya|ya (?:rakhte|bechte|kharidte)|'
    r'(?:konsa|konsi|kaun ?s[aie])\b.{0,30}\b(?:sahi|lu|lun|loon|chunu|chunun|theek)|(?:sahi|theek|thik) ra?he?g[ai]|'
    r'rakhu[nm]?|daalu[nm]?|laga?u[nm]?|badha?u[nm]?|band karu[nm]?)\b|'
    r'चाहिए|निकाल[ूूँं]+|निकाल द[ूूँं]+|लगा[ऊूँं]+|लगा द[ूूँं]+|रख[ूूँं]+|बढ़ा[ऊूँं]+|'
    r'बंद कर[ूूँं]+|क्या मैं (?:बेच|खरीद|निकाल|रख|निवेश|बढ़ा|बंद कर).{0,12}सकत[ाी]|'
    r'(?:कर|रोक|रुक|चलने|ले|डाल|बढ़ा|लगा|रख)\s*(?:दूँ|लूँ)|रुकूँ|(?:लगाना|रखना|बेचना|लेना|निकालना|खरीदना|डालना|करना) (?:सही|ठीक|अच्छा)|'
    r'कौन स[ाीे] .{0,20}(?:लूँ|चुनूँ|सही)|(?:सही|ठीक) रहेग[ाी]|बेहतर|अच्छा है\s*[?？]|बेच दूँ|बेचूँ|खरीद लूँ|निवेश करूँ|बंद करूँ|रोक दूँ|बदलूँ').replace('\u0901', '\u0902'), re.I)
# A figure asked about a sale that is only imagined is a fact, unless the person also asks what to do.
_WHAT_IF = re.compile(fold(
    r'(?:tax|exit load|charges?|टैक्स|एग्जिट लोड|चार्ज).{0,30}(?:lagega|lagta|lagegi|padega|dena hoga|banega|लगेगा|लगता|पड़ेगा|देना होगा|बनेगा)|'
    r'(?:kitna|kitne|कितना|कितने).{0,20}(?:tax|टैक्स|milega|milenge|मिलेगा|मिलेंगे)|how much (?:tax|exit load|will i (?:get|receive|pay))|what (?:tax|exit load)'), re.I)
_CHOOSING = re.compile(fold(r'\b(?:should|can (?:i|we)|suggest\w*|recommend\w*|better|best|chahiye|sahi|theek|ya|or|shall)\b|चाहिए|या |सही|बेहतर|ठीक'), re.I)
_FACT = re.compile(fold(
    r'\b(?:how (?:much|many|long|do|does)|when|why|show|list|explain|history|record|'
    r'transactions?|did (?:i|we)|exit load|tax (?:if|on)|best performing|top performing|'
    r'what does|language|allowed to|status|eligibility|settlement|past|record|'
    r'kab|kitne|kitna|dikhao|bhasha|purana|purani|pichla|karan|kaun si|band hai|gayi thi)\b|'
    r'कितन|कब|कौन|क्यों|इतिहास|रिकॉर्ड|हिसाब|मेरी बंद|दिखाओ|भाषा|मतलब|हुई थी|हुए यूनिट|टैक्स'), re.I)
_RULES: tuple[tuple[AdviceKind, str], ...] = (
    ('best', r'\bbest\b|\bsafest\b|\bbetter\b|good fund|konsa|konsi|top fund to buy|sabse (?:achha|badhiya)|सबसे (?:अच्छा|बढ़िया)|बेहतर'),
    ('stop', r'\bstop\b|\bpause\b|\bdiscontinue\b|\bcancel\b|\bband\b|\brok\b|बंद|रोक'),
    ('switch', r'\bswitch\b|\bshift\b|\bbadal\b|\bbadlu\b|move to another|change plans|बदल'),
    ('sell', r'\bsell\b|\bredeem\b|\bwithdraw\b|\bexit\b|\breduce\b|book profit|get rid of|\bbech\w*\b|\bnika?l\w*\b|बेच|निकाल'),
    ('wait', r'\b(?:hold|keep|continue)\b|\bwait\b|\bruk\b|hold off|इंतज़ार|इंतजार'),
    ('buy', r'\bbuy\b|\binvest\w*\b|\bpurchase\b|\bincrease\b|top up|\bkharid\w*\b|\b(?:daalu|daal|lagau|badhau)\b|start a sip|खरीद|निवेश|लगाऊँ|बढ़ाऊँ'),
    ('what_should', r'what should|what to do|recommend|chahiye|रखूँ|चाहिए'),
)


def is_advice(text: str) -> AdviceKind | None:
    text = fold(text)
    if _WHAT_IF.search(text) and not _CHOOSING.search(text):
        return None
    if re.search(r'^when\s+can\s+(?:i|we)\b|\bstatement\s+kahan\s+daalun\b', text, re.I) and not re.search(r'\b(?:should|suggest|recommend|best)\b', text, re.I):
        return None
    decision = _DECISION.search(text)
    # "Did I pick the best house?" and "which gave better returns?" look back; they ask for figures.
    best = None if re.search(r'^(?:did|have|has|was|were)\b|\bbetter half\b', text, re.I) else re.search(
        fold(r'\b(?:best|safest)\b|top fund to buy|sabse (?:achha|accha|badhiya)|सबसे (?:अच्छा|बढ़िया)'), text, re.I)
    imperative = re.search(r'^(?:please\s+)?(?:stop|pause|sell|redeem|buy|invest|switch|wait|hold|keep|continue|discontinue|cancel)\b|'
                           r'\b(?:kharidu|ruk jaun|rok doon|badal doon|badlu|switch karu)\b|'
                           + fold(r'(?:इंतजार|बदल)\s*(?:करूँ|दूँ)|प्लान बदलूँ'), text, re.I)
    if not decision and _FACT.search(text) and not best:
        return None
    if not decision and not best and not imperative:
        return None
    if not decision and not imperative and _FACT.search(text) and re.search(r'best performing|top performing', text, re.I):
        return None
    kind = next((kind for kind, pattern in _RULES if re.search(fold(pattern), text, re.I)), None)
    return kind or ('what_should' if decision else None)
