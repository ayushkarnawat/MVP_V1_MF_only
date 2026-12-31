"""Mira memories: encrypted per-user facts, aliases, and limits."""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.mira import MiraMemory, MiraPreference, MiraTurn
from app.models.user import HouseholdMember
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira.dates import day_ist
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day
from app.services.mira.schemas import Lang, Next, React
from app.services.mira.status import load_status
from app.services.mira.templates import say, sentences

MemoryKind = Literal['fact', 'alias', 'limit', 'other']
MAX_MEMORIES = 100
MAX_MEMORY_LENGTH = 200

# MiraMemory has ck_mira_memory_kind IN ('name','tax','limit','goal','style').
# Map the API kinds onto the stored enum without altering the table constraint.
_TO_DB_KIND: dict[str, str] = {
    'alias': 'name',
    'limit': 'limit',
    'fact': 'goal',
    'other': 'style',
}
_FROM_DB_KIND: dict[str, MemoryKind] = {
    'name': 'alias',
    'limit': 'limit',
    'goal': 'fact',
    'tax': 'fact',
    'style': 'other',
}

_ALIAS_RE = re.compile(
    r'(?:'
    r'(?:papa|mummy|mom|dad|mother|father|wife|husband|spouse|brother|sister|bhai|behen|chacha|mama|uncle|aunt|पापा|मम्मी|माँ|पिता|पत्नी|पति|भाई|बहन)'
    r'\s+(?:is|hai|हैं|है|ka\s+naam|का\s+नाम)\s+[A-Za-z\u0900-\u097F]{2,}'
    r'|call\s+my\s+(?:wife|husband|father|mother|brother|sister|spouse)\s+[A-Za-z]{2,}'
    r')',
    re.IGNORECASE,
)
# What is offered above must also be understood here, or the person says yes and nothing changes.
_ALIAS_START_RE = re.compile(r'^\s*(?:call\s+my|my|mera|meri|mere|मेरा|मेरी|मेरे)\s+', re.IGNORECASE)
_ALIAS_READ = tuple(re.compile(pattern + r'\s*[.।!]?\s*$', re.IGNORECASE) for pattern in (
    r"^\s*(\S+?)(?:['’]s\s+name)?\s+is\s+(.+?)",
    r'^\s*(\S+)\s+(?:ka|ki|का|की)\s+(?:naam|नाम)\s+(.+?)(?:\s+(?:hai|hain|हैं|है))?',
    r'^\s*(\S+)\s+(.+?)\s+(?:hai|hain|हैं|है)',
))
_ALIAS_CALL_RE = re.compile(r'^\s*call\s+my\s+(\S+)\s+(.+?)\s*[.।!]?\s*$', re.IGNORECASE)


def _read_alias(text: str) -> tuple[str, str] | None:
    match = _ALIAS_CALL_RE.match(text)
    if match is None:
        rest = _ALIAS_START_RE.sub('', text)
        match = next((m for pattern in _ALIAS_READ if (m := pattern.match(rest))), None)
    return (match.group(1).casefold(), match.group(2).strip().casefold()) if match else None
_LIMIT_RE = re.compile(
    r'(?:'
    r'(?:never\s+want|no\s+fund|don\'?t\s+want|keep\s+at\s+least|max(?:imum)?|at\s+most|not\s+more\s+than|above|below|under)\b.*?(?:\d+\s*%|months?|lakh|crore|₹|rs\.?)'
    r'|(?:\d+\s*%|\d+\s*(?:lakh|crore|months?)).*?(?:se\s+zyada\s+nahi|se\s+upar\s+nahi|se\s+kam\s+nahi|से\s+ज़्यादा\s+नहीं|से\s+कम\s+नहीं)'
    r')',
    re.IGNORECASE,
)
_FACT_RE = re.compile(
    r'(?:'
    r'(?:i\s+am\s+retired|i\s+retire\s+in\s+\d{4}|my\s+tax\s+slab\s+is|i\s+am\s+in\s+the\s+\d+\s*%\s*(?:tax\s+)?bracket)'
    r'|(?:main\s+retired\s+hoon|मैं\s+रिटायर्ड\s+हूँ|mera\s+tax\s+slab)'
    r')',
    re.IGNORECASE,
)


@dataclass(frozen=True)
class MemoryItem:
    id: str
    kind: MemoryKind
    text: str
    source: str
    confirmed_at: str


def _language(db: Session, user) -> Lang:
    return load_status(db, user).language


def _template(key: str, language: Lang, **slots) -> str:
    entry = sentences().get(key)
    if entry and language in entry:
        return entry[language][0].format(**slots)
    return key


def _source_label(row: MiraMemory, language: Lang) -> str:
    confirmed = row.confirmed_at or datetime.now(timezone.utc)
    when = day(day_ist(confirmed), language)
    key = 'memory.source.chat' if row.source_turn_id else 'memory.source.settings'
    return _template(key, language, date=when)


def _to_item(row: MiraMemory, language: Lang) -> MemoryItem:
    return MemoryItem(
        id=str(row.id),
        kind=_FROM_DB_KIND.get(row.kind, 'other'),
        text=decrypt_bytes(row.text_encrypted).decode(),
        source=_source_label(row, language),
        confirmed_at=(row.confirmed_at or datetime.now(timezone.utc)).isoformat(),
    )


def _remember_enabled(db: Session, user_id: UUID) -> bool:
    pref = db.get(MiraPreference, user_id)
    return pref.remember_facts if pref is not None else True


def _confirmed_count(db: Session, user_id: UUID) -> int:
    return db.scalar(
        select(func.count())
        .select_from(MiraMemory)
        .where(MiraMemory.user_id == user_id, MiraMemory.confirmed_at.is_not(None))
    ) or 0


def list_memories(db: Session, user) -> list[MemoryItem]:
    """Return confirmed memories for `user`."""
    language = _language(db, user)
    rows = db.scalars(
        select(MiraMemory)
        .where(MiraMemory.user_id == user.id, MiraMemory.confirmed_at.is_not(None))
        .order_by(MiraMemory.confirmed_at.desc(), MiraMemory.id.desc())
    ).all()
    return [_to_item(row, language) for row in rows]


def confirmed_memory_texts(db: Session, user) -> list[tuple[MemoryKind, str]]:
    """Return `(kind, plain_text)` for confirmed memories to include in answers."""
    if not _remember_enabled(db, user.id):
        return []
    rows = db.scalars(
        select(MiraMemory)
        .where(MiraMemory.user_id == user.id, MiraMemory.confirmed_at.is_not(None))
        .order_by(MiraMemory.confirmed_at.asc(), MiraMemory.id.asc())
    ).all()
    return [(_FROM_DB_KIND.get(row.kind, 'other'), decrypt_bytes(row.text_encrypted).decode()) for row in rows]


def person_aliases(db: Session, user) -> dict[str, UUID]:
    """Map confirmed alias words to unique `HouseholdMember.id` values for `user`."""
    if not _remember_enabled(db, user.id):
        return {}
    members = db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)).all()
    by_name: dict[str, list[UUID]] = {}
    by_first: dict[str, list[UUID]] = {}
    for member in members:
        key = member.name.strip().casefold()
        if key:
            by_name.setdefault(key, []).append(member.id)
            by_first.setdefault(key.split()[0], []).append(member.id)

    rows = db.scalars(
        select(MiraMemory)
        .where(
            MiraMemory.user_id == user.id,
            MiraMemory.kind == _TO_DB_KIND['alias'],
            MiraMemory.confirmed_at.is_not(None),
        )
        .order_by(MiraMemory.confirmed_at.asc(), MiraMemory.id.asc())
    ).all()

    aliases: dict[str, UUID] = {}
    for row in rows:
        text = decrypt_bytes(row.text_encrypted).decode().strip()
        read = _read_alias(text)
        if read is None:
            continue
        word, name = read
        ids = by_name.get(name) or by_first.get(name, [])
        if word and len(ids) == 1:
            aliases[word] = ids[0]
    return aliases


def create_memory(db: Session, user, *, kind: MemoryKind, text: str,
                  now: datetime | None = None) -> MemoryItem:
    """Create and immediately confirm a memory from Settings."""
    language = _language(db, user)
    if not _remember_enabled(db, user.id):
        raise MiraError('not_enabled', language)
    if kind not in _TO_DB_KIND:
        raise MiraError('failed', language)
    cleaned = text.strip()
    if not cleaned:
        raise MiraError('failed', language)
    if len(cleaned) > MAX_MEMORY_LENGTH:
        raise MiraError('too_long', language)
    if _confirmed_count(db, user.id) >= MAX_MEMORIES:
        raise MiraError('limit_reached', language)
    moment = now or datetime.now(timezone.utc)
    row = MiraMemory(
        user_id=user.id,
        kind=_TO_DB_KIND[kind],
        text_encrypted=encrypt_bytes(cleaned.encode()),
        confirmed_at=moment,
    )
    db.add(row)
    db.flush()
    return _to_item(row, language)


def update_memory(db: Session, user, memory_id: str | UUID, *, text: str) -> MemoryItem:
    """Update the text of an owned confirmed memory."""
    language = _language(db, user)
    try:
        key = UUID(str(memory_id))
    except (ValueError, TypeError):
        raise MiraError('not_found', language) from None
    row = db.scalar(
        select(MiraMemory).where(
            MiraMemory.id == key,
            MiraMemory.user_id == user.id,
            MiraMemory.confirmed_at.is_not(None),
        )
    )
    if row is None:
        raise MiraError('not_found', language)
    cleaned = text.strip()
    if not cleaned:
        raise MiraError('failed', language)
    if len(cleaned) > MAX_MEMORY_LENGTH:
        raise MiraError('too_long', language)
    row.text_encrypted = encrypt_bytes(cleaned.encode())
    db.flush()
    return _to_item(row, language)


def delete_memory(db: Session, user, memory_id: str | UUID) -> None:
    """Delete an owned memory."""
    language = _language(db, user)
    try:
        key = UUID(str(memory_id))
    except (ValueError, TypeError):
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraMemory).where(MiraMemory.id == key, MiraMemory.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    db.delete(row)
    db.flush()


def _detect_kind(turn_text: str) -> MemoryKind | None:
    text = turn_text.strip()
    if not text or text.endswith('?'):
        return None
    if _ALIAS_RE.search(text):
        return 'alias'
    if _LIMIT_RE.search(text):
        return 'limit'
    if _FACT_RE.search(text):
        return 'fact'
    return None


def offer_memory(turn_text: str, language: Lang, *, db: Session | None = None, user=None,
                 turn_id: UUID | None = None, remember_facts: bool | None = None) -> Next | None:
    """Return a React button offering to remember a lasting statement, or None."""
    if remember_facts is False:
        return None
    if db is not None and user is not None:
        if remember_facts is None and not _remember_enabled(db, user.id):
            return None
        if _confirmed_count(db, user.id) >= MAX_MEMORIES:
            return None
    kind = _detect_kind(turn_text)
    if kind is None:
        return None
    cleaned = turn_text.strip()[:MAX_MEMORY_LENGTH]
    memory_id = ''
    if db is not None and user is not None:
        if turn_id is None:
            raise MiraError('failed', language)
        row = MiraMemory(
            user_id=user.id,
            kind=_TO_DB_KIND[kind],
            text_encrypted=encrypt_bytes(cleaned.encode()),
            source_turn_id=turn_id,
            confirmed_at=None,
        )
        db.add(row)
        db.flush()
        memory_id = str(row.id)
    return Next(
        label=say('memory.offer', language),
        do=React(kind='react', target='memory', id=memory_id, value='yes'),
    )


def confirm_memory(db: Session, user, memory_id: str | UUID, *, now: datetime | None = None) -> MiraMemory:
    """Confirm a pending memory offer after the user taps yes."""
    language = _language(db, user)
    if not _remember_enabled(db, user.id):
        raise MiraError('not_enabled', language)
    try:
        key = UUID(str(memory_id))
    except (ValueError, TypeError):
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraMemory).where(MiraMemory.id == key, MiraMemory.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    if row.confirmed_at is not None:
        return row
    if row.source_turn_id is None:
        raise MiraError('expired', language)
    moment = now or datetime.now(timezone.utc)
    turn = db.get(MiraTurn, row.source_turn_id)
    if turn is not None:
        created = turn.created_at if turn.created_at.tzinfo else turn.created_at.replace(tzinfo=timezone.utc)
        if created < moment - timedelta(hours=24):
            raise MiraError('expired', language)
    if _confirmed_count(db, user.id) >= MAX_MEMORIES:
        raise MiraError('limit_reached', language)
    row.confirmed_at = moment
    db.flush()
    return row
