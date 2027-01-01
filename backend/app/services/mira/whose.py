"""Whose money "my" means while the whole family is on screen: Mira asks, and the answer is for the person picked."""
import re
from dataclasses import dataclass
from uuid import UUID

from app.models.enums import Relationship
from app.models.mira import MiraTurn
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.resolve import name_spans, read_people
from app.services.mira.talk.facts import _build_adult_display_names
from app.services.mira.templates import say

ASK, FAMILY = 'ask.whose', 'family'
_START, _END = r'(?<![\w\u0900-\u097f])', r'(?![\w\u0900-\u097f])'
# Spoken "my" and what stands there once we know whose: English 's, Hindi ka, ke or ki by the word that was said.
_LINKS = {'my': "'s", 'mine': "'s", 'mera': ' ka', 'mere': ' ke', 'meri': ' ki', 'apna': ' ka', 'apne': ' ke', 'apni': ' ki',
          'मेरा': ' का', 'मेरे': ' के', 'मेरी': ' की', 'अपना': ' का', 'अपने': ' के', 'अपनी': ' की'}
_NOT_MONEY = 'attention|mind|question|name|view|opinion|aap|hisab|hisaab|khayal|khyal|naam|sawal|आप|हिसाब|ख़याल|ख्याल|खयाल|विचार|नाम|सवाल'
_MY = re.compile(_START + '(?:' + '|'.join(_LINKS) + ')' + _END + r'(?!\s+(?:' + _NOT_MONEY + ')' + _END + ')', re.I)
_EVERYONE = re.compile(_START + r'(?:family|everyone|everybody|household|all of us|sabka|sabki|sabke|parivar|परिवार|सबका|सबकी|सबके)' + _END, re.I)
_SELF = {'me', 'my', 'mine', 'my own', 'myself', 'self', 'mera', 'meri', 'mere', 'main', 'khud', 'मेरा', 'मेरी', 'मेरे', 'मैं', 'ख़ुद', 'खुद', 'अपना'}
_FILLERS = set('for of the please pls only just my mine ka ki ke ko liye wala wale wali sirf bas का की के को लिए वाला वाले वाली सिर्फ़ सिर्फ बस कृपया प्लीज़ प्लीज'.split())
_FAMILY_WORDS = set('family everyone everybody household all us our whole entire sabka sabki sabke sab parivar poora poore poori pura pure puri '
                    'परिवार सब सबका सबकी सबके पूरा पूरे पूरी'.split())
# What a fund, a word or a search says is the same for everybody.
_SAME_FOR_ALL = ('fund.', 'explore.', 'explain.', 'records.family')


@dataclass(frozen=True)
class Whose:
    member_id: UUID | None      # None: the whole family
    question: str               # what was asked before Mira asked back
    said_as: str                # the same question with the person in it, so that asking it again needs no second pick
    turn: str                   # where the question was asked first


def says_my(text: str) -> bool:
    return bool(_MY.search(text)) and not _EVERYONE.search(text)


def adults(members) -> list:
    """Yourself first. A child's money is never part of an answer, so a child is no choice."""
    grown = [m for m in members if m.relationship != Relationship.CHILD]
    return sorted(grown, key=lambda m: m.relationship != Relationship.SELF)


def options(members, language: str) -> list[dict]:
    names = _build_adult_display_names(adults(members))
    return [*({'key': str(key), 'label': name, 'kind': 'whose'} for key, name in names.items()),
            {'key': FAMILY, 'label': say('month.family', language), 'kind': 'whose'}]


def personal(key: str | None) -> bool:
    return bool(key) and (key == 'explain.why_moved' or not key.startswith(_SAME_FOR_ALL))


def _named(said: str, members, memories) -> UUID | None:
    if said in _SELF:
        found = [m for m in members if m.relationship == Relationship.SELF]
    else:
        found = [m for m in members if name_spans(said, m.name)]
        found = found or [m for m in members if any(name_spans(said, part) for part in m.name.split())]
        found = found or [m for m in members if any(name_spans(said, alias) and mid == m.id for alias, mid in memories.items())]
        if not found and said and ' ' not in said:                  # "wife", "papa"
            ids = {p.member_id for p in read_people(said, members, memories)}
            found = [m for m in members if m.id in ids]
    return found[0].id if len(found) == 1 else None


def _without_fillers(text: str) -> str:
    """"for Bela please" and "Bela ke liye" say no more than the name."""
    said = re.sub(r"['’]s" + _END, '', text.casefold())
    said = re.sub(r'[.,?!।]', ' ', said).strip()
    return said if said in _SELF else ' '.join(w for w in said.split() if w not in _FILLERS)


def picked(ctx, text: str, thread_id: UUID, pending: dict | None) -> Whose | None:
    """The reply to "which family member?", or None when it is no reply to that."""
    if not pending or pending.get('key') != ASK:
        return None
    people = adults(ctx.members)
    said = _without_fillers(text)
    key = next((o['key'] for o in pending['options'] if o['label'].casefold() in (text.strip().casefold(), said)), None)
    if key is None and said and set(said.split()) <= _FAMILY_WORDS:
        key = FAMILY
    member_id = None if key == FAMILY else UUID(key) if key else _named(said, people, ctx.memories)
    if key != FAMILY and member_id not in {m.id for m in people}:
        return None
    return _first_question(ctx, thread_id, pending['turn'], member_id)


def again(ctx, text: str, thread_id: UUID, slots) -> Whose | None:
    """The very same question once more, as after a change of language. The pick stands, whatever the name could also mean."""
    if not slots.asked or (slots.member_id and slots.member_id not in {m.id for m in adults(ctx.members)}):
        return None
    same = _first_question(ctx, thread_id, slots.asked, slots.member_id)
    return same if same and same.said_as == text.strip() else None


def follows(ctx, text: str, member_id: UUID | None) -> UUID | None:
    """Whom "and last year?" is about: still the person picked, unless it names the family or yourself."""
    if _EVERYONE.search(text) or says_my(text):
        return None
    if re.search(_START + r'(?:for|about)\s+(?:me|myself)' + _END, text, re.I):
        return next((m.id for m in ctx.members if m.relationship == Relationship.SELF), member_id)
    return member_id


def _first_question(ctx, thread_id, turn_id, member_id):
    row = ctx.db.get(MiraTurn, UUID(turn_id))
    if row is None or row.thread_id != thread_id or row.user_id != ctx.user.id or not row.question_encrypted:
        return None
    question = decrypt_bytes(row.question_encrypted).decode()
    name = next((m.name for m in adults(ctx.members) if m.id == member_id), None)
    return Whose(member_id, question, _with_name(question, name).strip(), turn_id)


def as_my(text: str, names) -> str:
    """"Show Bela's SIPs" and "the family's SIPs" are the same question as "Show my SIPs", which the patterns know."""
    said = sorted({part for name in names for part in (name, name.split()[0])}, key=len, reverse=True)
    who = '|'.join([*map(re.escape, said), r'(?:(?:my|our|the|whole|mere|मेरे|पूरे|pure)\s+)*(?:family|household|parivar|परिवार)'])
    text = re.sub(_START + '(?:' + who + r")(?:['’]s)" + _END, 'my', text, flags=re.I)
    for ending, mine in (('ka', 'mera'), ('ke', 'mere'), ('ki', 'meri'), ('का', 'मेरा'), ('के', 'मेरे'), ('की', 'मेरी')):
        text = re.sub(_START + '(?:' + who + r')\s+' + ending + _END, mine, text, flags=re.I)
    return re.sub(_START + 'our' + _END, 'my', text, flags=re.I)


def _with_name(question: str, name: str | None) -> str:
    def put(match):
        word = match[0].casefold()
        link = _LINKS[word]
        if name:
            return name + link
        hindi = re.search(r'[\u0900-\u097f]', word)
        return "my family's" if link == "'s" else ('मेरे परिवार' if hindi else 'mere parivar') + link
    return _MY.sub(put, question)
