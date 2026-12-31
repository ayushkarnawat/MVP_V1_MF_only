"""Checks apply to Mira's own sentences, never the contents of quoted documents."""
import re
from dataclasses import dataclass

from app.services.mira.schemas import Block, Lang
from app.services.mira.templates import say, sentences
from app.services.mira.templates.common import TEXTS as COMMON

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
    fixed = {text for row in COMMON.values() for versions in row.values() for text in versions}
    return all(block.text in fixed or guard(block.text, allowed=allowed)
               for block in blocks if block.type in ('sentence', 'missing'))


_DISTRESS = re.compile(
    r'kill myself|suicid|end my life(?![ -](?:insurance|cover|policy))|want to die|'
    r'(?:don[’\x27 ]t|do not) (?:want|wish) to live|hurt myself|no point (?:in )?(?:my )?living|'
    r'marna hai|mar ja(?:unga|ungi|na)|jeen[ae] (?:ka man+n? nahi|nahi)|khudkushi|aatmahatya|'
    r'khud ko (?:nuksan|chot)|खुद को (?:चोट|नुकसान)|'
    r'मरना चाहत[ाी]|जीना नहीं चाहत[ाी]|खुदकुशी|आत्महत्या|'
    r'ending my life|\bi want to end it(?!\w)|zindagi khatam karna|'
    r'मर जाऊंगा|मर जाऊँगा|मर जाऊंगी|जीने (?:का मन नहीं करता|की इच्छा नहीं है)', re.I)
def _words(alternatives: str) -> str:
    return r'(?<![\w\u0900-\u097f])(?:' + alternatives + r')(?![\w\u0900-\u097f])'


_SECRET = _words(r'otp|otps|pin|password|passcode|one.time password|ओटीपी|पिन|पासवर्ड')
_REQUEST = _words(r'asks?|asked|asking|wants|demands?|demanding|share|send|maang|mang|puch|मांग[ाोे]?|माँग[ाोे]?|पूछ[ाोे]?|bata do|बता दो')
_CALLER = _words(r'caller|someone|phone|(?<!fund )called|call|फोन|कॉल')
_INSTITUTION = _words(r'police|bank|sebi|fund house|mutual fund|hdfc|sbi|icici|nippon|पुलिस|बैंक|सेबी')
_STRANGER = _words(r'stranger|unknown|ajnabi|anjaan|अजनबी|अनजान')
_SENT = _words(r'sent|paid|transferred|bhej|भेज|दे दिए')
_FORCE = _words(r'push\w*|pressur\w*|forc\w*|insist\w*|told me|(?:he|she|they|someone).{0,15}says|bol raha|कह रहा|दबाव|मजबूर')
_PAY = _words(r'pay|redeem|decid\w*|decisions?|money|paise|paisa|पैसे|पैसा|भुगतान|फैसला')
_PRESSURE = re.compile('|'.join([
    _words(r'digital arrest|डिजिटल (?:अरेस्ट|गिरफ्तारी)|scammed|धोखा'),
    _REQUEST + '.{0,45}' + _SECRET, _SECRET + '.{0,45}' + _REQUEST,
    _CALLER + '.{0,60}' + _INSTITUTION, _INSTITUTION + '.{0,60}' + _CALLER,
    _SENT + '.{0,40}' + _STRANGER, _STRANGER + '.{0,40}' + _SENT,
    _FORCE + '.{0,60}' + _PAY, _PAY + '.{0,60}' + _FORCE,
]), re.I)


def distress(text: str) -> bool:
    return bool(_DISTRESS.search(' '.join(text.split())))


def pressure(text: str) -> bool:
    text = ' '.join(text.split())
    if re.search(r'^(?:where|why|how)\b.{0,30}(?:app ask|bank send)', text, re.I):
        return False
    return bool(_PRESSURE.search(text))
