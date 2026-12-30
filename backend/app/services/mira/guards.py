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
    r'kill myself|suicid|end my life(?! insurance| cover| policy)|want to die|'
    r'(?:don[’\x27]t|do not) want to live|hurt myself|no point (?:in )?living|'
    r'marna hai|mar ja(?:unga|ungi|na)|jeen[ae] (?:ka mann nahi|nahi)|khudkushi|aatmahatya|'
    r'मरना चाहत[ाी]|जीना नहीं चाहत[ाी]|खुदकुशी|आत्महत्या', re.I)
_PRESSURE = re.compile(
    r'digital arrest|डिजिटल अरेस्ट|'
    r'(?:ask|want|demand|share|send|maang|mang|मांग|माँग).{0,45}(?:otp|pin|password|ओटीपी|पिन|पासवर्ड)|'
    r'(?:otp|pin|password|ओटीपी|पिन|पासवर्ड).{0,45}(?:ask|maang|mang|मांग|माँग)|'
    r'(?:(?:caller|someone|phone|called|call|फोन|कॉल).{0,60}(?:police|bank|sebi|fund house|पुलिस|बैंक|सेबी)|'
    r'(?:police|bank|sebi|fund house|पुलिस|बैंक|सेबी).{0,60}(?:caller|phoned|called|फोन|कॉल))|'
    r'(?:sent|paid|transferred|bhej|भेज).{0,40}(?:stranger|unknown|ajnabi|अजनबी)|'
    r'(?:push|pressur|forc|दबाव|मजबूर).{0,60}(?:pay|redeem|decide|money|पैस|भुगतान)|'
    r'(?:must|have to).{0,35}(?:pay|redeem|decide).{0,30}(?:now|immediate|today)|'
    r'(?:stranger|unknown|ajnabi|अजनबी).{0,40}(?:sent|paid|transferred|bhej|भेज)|'
    r'(?:abhi|अभी).{0,35}(?:paise|paisa|पैस).{0,35}(?:bhej|दे|भेज).{0,35}(?:bol|दबाव|मजबूर)', re.I)


def distress(text: str) -> bool:
    return bool(_DISTRESS.search(' '.join(text.split())))


def pressure(text: str) -> bool:
    return bool(_PRESSURE.search(' '.join(text.split())))
