"""Whose money "my" means while the whole family is on screen: Mira asks, and the answer is for the person picked."""
import re
from dataclasses import dataclass
from uuid import UUID

from app.models.enums import Relationship
from app.models.mira import MiraTurn
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.talk.facts import _build_adult_display_names
from app.services.mira.templates import say

ASK, FAMILY = 'ask.whose', 'family'
_START, _END = r'(?<![\w\u0900-\u097f])', r'(?![\w\u0900-\u097f])'
# Spoken "my" and what stands there once we know whose: English 's, Hindi ka, ke or ki by the word that was said.
_LINKS = {'my': "'s", 'mine': "'s", 'mera': ' ka', 'mere': ' ke', 'meri': ' ki', 'apna': ' ka', 'apne': ' ke', 'apni': ' ki',
          'मेरा': ' का', 'मेरे': ' के', 'मेरी': ' की', 'अपना': ' का', 'अपने': ' के', 'अपनी': ' की'}
_MY = re.compile(_START + '(?:' + '|'.join(_LINKS) + ')' + _END + r'(?!\s+(?:attention|mind|question|name)\b)', re.I)
_EVERYONE = re.compile(_START + r'(?:family|everyone|everybody|household|all of us|sabka|sabki|sabke|parivar|परिवार|सबका|सबकी|सबके)' + _END, re.I)
_SELF = {'me', 'my', 'mine', 'my own', 'myself', 'self', 'mera', 'meri', 'mere', 'main', 'khud', 'मेरा', 'मेरी', 'मेरे', 'मैं', 'ख़ुद', 'खुद', 'अपना'}
# What a fund, a word or a search says is the same for everybody.
_SAME_FOR_ALL = ('fund.', 'explore.', 'explain.', 'records.family')


@dataclass(frozen=True)
class Whose:
    member_id: UUID | None      # None: the whole family
    question: str               # what was asked before Mira asked back
    said_as: str                # the same question with the person in it, so that asking it again needs no second pick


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
        found = [m for m in members if said in (m.name.casefold(), *m.name.casefold().split())]
        found = found or [m for m in members if any(said == alias.casefold() and mid == m.id for alias, mid in memories.items())]
    return found[0].id if len(found) == 1 else None


def picked(ctx, text: str, thread_id: UUID, pending: dict | None) -> Whose | None:
    """The reply to "which family member?", or None when it is no reply to that."""
    if not pending or pending.get('key') != ASK:
        return None
    said = re.sub(r"(?:['’]s|\s+(?:ka|ki|ke|का|की|के))$", '', text.strip().rstrip(' .?!।')).casefold()
    people = adults(ctx.members)
    key = next((o['key'] for o in pending['options'] if o['label'].casefold() in (text.strip().casefold(), said)), None)
    if key is None and len(said.split()) <= 3 and _EVERYONE.search(said):
        key = FAMILY
    member_id = None if key == FAMILY else UUID(key) if key else _named(said, people, ctx.memories)
    if key != FAMILY and member_id not in {m.id for m in people}:
        return None
    row = ctx.db.get(MiraTurn, UUID(pending['turn']))
    if row is None or row.thread_id != thread_id or row.user_id != ctx.user.id or not row.question_encrypted:
        return None
    question = decrypt_bytes(row.question_encrypted).decode()
    return Whose(member_id, question, _with_name(question, next((m.name for m in people if m.id == member_id), None)))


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
