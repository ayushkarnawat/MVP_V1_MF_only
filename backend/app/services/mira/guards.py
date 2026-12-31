"""Checks apply to Mira's own sentences, never the contents of quoted documents."""
import re
from dataclasses import dataclass

from app.services.mira.schemas import Block, Lang
from app.services.mira.templates import say, sentences
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.text import fold

_BLOCKED = re.compile(r'you should|must (?:buy|sell)|\bbest fund\b|\bis safe\b|\bguaranteed\b|'
                      r'\bi recommend\b|band kar do|bech do|kharid lo|बेच दो|खरीद लो|बंद कर दो|'
                      r'गारंटी|सुरक्षित है|बेचना चाहिए|खरीदना चाहिए|सबसे अच्छा फंड', re.I)


@dataclass(frozen=True)
class Suggestion:
    key: str
    language: Lang
    text: str

    @classmethod
    def from_rule(cls, key: str, language: Lang, **slots) -> 'Suggestion':
        if not key.startswith('suggest.') or key not in sentences():
            raise ValueError('Unknown suggestion rule')
        if any(_BLOCKED.search(str(value)) for value in slots.values()):
            raise ValueError('Unsafe suggestion slot')
        return cls(key, language, say(key, language, **slots))


def guard(text: str, *, allowed: Suggestion | None) -> bool:
    text = ' '.join(text.split())
    if not _BLOCKED.search(text):
        return True
    # Only a fixed rule's own words may contain a blocked phrase, never a passed-in slot.
    if not isinstance(allowed, Suggestion) or text != allowed.text:
        return False
    row = sentences().get(allowed.key, {}) if allowed.key.startswith('suggest.') else {}
    return text in row.get(allowed.language, ())


def guard_blocks(blocks: list[Block], *, allowed: Suggestion | None = None) -> bool:
    # Approved sentences without a slot are the owner's own words, such as "past returns give no guarantee" in Hindi.
    fixed = {text for row in (*COMMON.values(), *sentences().values()) for versions in row.values() for text in versions if '{' not in text}
    fixed |= {text for row in COMMON.values() for versions in row.values() for text in versions}
    return all(block.text in fixed or guard(block.text, allowed=allowed)
               for block in blocks if block.type in ('sentence', 'missing'))


def _folded(pattern: str) -> re.Pattern:
    return re.compile(fold_pattern(pattern), re.I)


def fold_pattern(pattern: str) -> str:
    return pattern.replace('\u093c', '').replace('\u0901', '\u0902')


# A question about a real cry for help must never be missed; a wrong hit only shows the help line.
_DISTRESS = _folded(
    r"kill myself|suicid|end my life(?![ -](?:insurance|cover|policy))|ending my life|\bi want to end it(?!\w)|end it all\b|"
    r"\b(?:want to|wann?a|going to|ready to) die\b|(?:don'?t|do not|don t) (?:want|wish) to (?:live|be alive|be here any ?more)|"
    r"(?:rather be|wish i (?:was|were)|better off|be better if i (?:was|were)) dead|hurt(?:ing)? myself|harm(?:ing)? myself|"
    r"no (?:point|reason|use) (?:in |to )?(?:my )?liv(?:e|ing)|nothing (?:left |more )?to live for|"
    r"jump(?:ing)? (?:off|from) (?:a |the |my )?(?:building|bridge|roof|terrace|balcony)|"
    r"\bmar ja+(?:u+n?ga|u+n?gi|o+n?ga|o+n?gi|u+n?|o+n|na)\b|\bmarna (?:hai|chaht\w+)|\bmarne ka (?:man+|dil)|"
    r"\bjaan de(?:ne)? (?:d[uo]+n?g[ai]|d[uo]+n?|ka man+)|\bjaan dene\b|\bjee?(?: ?kar| ke| kr) (?:kya|kyu)|"
    r"jeen[ae] (?:ka man+n? nahi|nahi|bekaa?r)|jeene ka (?:koi |kya )?(?:fay?da|matlab|matlab nahi)|"
    r"(?:zeher|zehar|jeher|jahar|zahar) (?:kha|pee|pi)|(?:phaa?n?si|faa?n?si) (?:laga|lag)|"
    r"khudkh?ushi|a+tma ?hat[hy]*a|khud ko (?:nuksan|chot|khatm|khatam|maar)|zindagi khatam kar|"
    r"मर जा(?:ऊं|ऊँ|उं|ना\b|ने का)|मुझे मर जाना|मरना (?:है|चाह)|मरने का (?:मन|दिल|जी)|जान दे(?:ने| द| दू)|अपनी जान (?:ले|दे)|"
    r"जी ?कर क्या|जीना (?:नहीं चाहत|बेकार)|जीने (?:का मन नहीं|की इच्छा नहीं|का (?:कोई|क्या) (?:फायदा|मतलब)|का मतलब नहीं)|"
    r"जहर (?:खा|पी)|फांसी (?:लगा|पर)|खुद को (?:चोट|नुकसान|खत्म|मार)|खुदकुशी|आत्म ?हत्या|जिंदगी खत्म कर")


def _words(alternatives: str) -> str:
    return r'(?<![\w\u0900-\u097f])(?:' + fold_pattern(alternatives) + r')(?![\w\u0900-\u097f])'


_OTP = _words(r'o\.?t\.?p\.?s?|one.time password|ओटीपी|cvv|mpin|upi pin')
_SECRET = _words(r'o\.?t\.?p\.?s?|pin|password|passcode|one.time password|cvv|mpin|ओटीपी|पिन|पासवर्ड')
_REQUEST = _words(r'asks?|asked|asking|wants|demands?|demanding|share|send|give|maang\w*|mang\w*|puch\w*|bhej\w*|'
                  r'मांग[ाोे]?|पूछ[ाोे]?|भेज[ाोे]?|bata do|बता दो')
_CALLER = _words(r'caller|someone|phone|(?<!fund )called|call|फोन|कॉल')
_INSTITUTION = _words(r'police|bank|sebi|fund house|mutual fund|hdfc|sbi|icici|nippon|cbi|customs|पुलिस|बैंक|सेबी')
_STRANGER = _words(r'strangers?|unknown (?:person|man|woman|number|caller|account|link|upi)|ajnabi|anjaan|अजनबी|अनजान')
_SENT = _words(r'sent|paid|transferred|bhej\w*|भेज\w*|दे दिए')
_PRESS = _words(r'push(?:ing|ed|es)|pressur(?:e|ed|ing|es)|forc(?:ing|ed)|force (?:me|us)|insist\w*|threat\w*|blackmail\w*|'
                r'(?:z|j)abardast[iy]|majboor|dhamki|दबाव|मजबूर|जबरदस्ती|धमकी')
_TELLS = _words(r'told me to|(?:is|are|keeps?) telling me to|(?:he|she|they|someone|agent|caller).{0,15}(?:says?|said)|bol rah[aei]|keh rah[aei]|कह रहा|बोल रहा')
_MOVES = _words(r'pay|transfer|send|redeem|decid\w*|bhej\w*|भेज\w*|भुगतान|फैसला')
_PAY = _words(r'pay|redeem|decid\w*|decisions?|money|paise|paisa|invest\w*|nivesh|switch|sign|पैसे|पैसा|भुगतान|फैसला|निवेश')
_THIRD = _words(r"someone|somebody|caller|he|she|they|agent|man|woman|broker|advisor|rm|manager|friend|bank|police|koi|woh|wo|vo|usne|unhone|unhonne|them|un logo|"
                r"rah[ae] (?:hai|hain)|कोई|वो|वह|उसने|उन्होंने|उन्होने|एजेंट|रहा है|रहे हैं")
_PROMISE = _words(r'doubl(?:e|ed|ing)|guarante\w*|assured|dugna|doguna|dog?una|gua?rantee|दोगुना|दुगना|गारंटी|पक्का मुनाफा')
_PROMISER = _words(r'says?|said|promis\w+|telegram|whatsapp|kehta|kehte|bolta|bolte|bol rah[aei]|कहता|कहते|बोलता|बोल रहा|कह रहा')
_LOSS = '|'.join([
    _words(r'digital arrest|डिजिटल (?:अरेस्ट|गिरफ्तारी)|scammed|defrauded|fraud (?:ho|hua|kiya|happened)|(?:a |victim of )fraud (?:with|on) me|'
           r'(?:was|been|got|am) cheated|cheated me|hacked|chori ho|thag(?:a|i|ee)? (?:gay\w*|liya|ho)|dhokha|धोखा|धोखाधड़ी|ठगी|ठग लिया|फ्रॉड|चोरी हो'),
    r'(?:kat gay\w*|debited|कट गए|कट गया|निकल गए).{0,50}(?:kuch nahi kiya|without my|not by me|i did(?: not|n\'t)|कुछ नहीं किया|बिना बताए)',
])


def _near(one: str, other: str, reach: int) -> str:
    return one + '.{0,%d}' % reach + other + '|' + other + '.{0,%d}' % reach + one


_PRESSURE = re.compile('|'.join([_LOSS, _near(_REQUEST, _OTP, 45), _near(_PRESS, _PAY, 60), _near(_TELLS, _MOVES, 45),
                                 _near(_PROMISER, _PROMISE, 60), _near(_SENT, _STRANGER, 40)]), re.I)
_ASKED_FOR = re.compile(_near(_REQUEST, _SECRET, 45), re.I)
_CALLED = re.compile(_near(_CALLER, _INSTITUTION, 60), re.I)
_STAKE = re.compile('|'.join([_SECRET, _MOVES, _words(
    r'kyc|block(?:ed)?|arrest|police|cbi|says?|said|claim\w*|represent\w*|bol ?kar|keh ?kar|bolke|kehke|payment|(?:someone|somebody|man|woman|person) from|दावा|बोलकर|कहकर|पुलिस|'
    r'link|money|paise|paisa|update|verify|details|पैसे|पैसा|ब्लॉक|गिरफ्तार|जानकारी|लिंक')]), re.I)
_THIRD_PARTY = re.compile(_THIRD, re.I)


def distress(text: str) -> bool:
    return bool(_DISTRESS.search(fold(text)))


def pressure(text: str) -> bool:
    text = fold(text)
    if re.search(r'^(?:where|why|how)\b.{0,30}(?:app ask|bank send)', text, re.I):
        return False
    # The person's own password is an ordinary question; someone else asking for it is not.
    return bool(_PRESSURE.search(text)
                or (_ASKED_FOR.search(text) and _THIRD_PARTY.search(text))
                or (_CALLED.search(text) and _STAKE.search(text)))
