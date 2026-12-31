"""Controlled free conversation: guards, facts, figures first, checked model prose."""
import queue
import re
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from sqlalchemy import select

from app.models.journal import JournalNote, JournalNoteLink
from app.services.admin.degraded import record_degraded
from app.services.mira.compose import compose
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.followups import period_for
from app.services.mira.money_text import MONTHS
from app.services.mira.patterns import matching_keys
from app.services.mira.redact import redact
from app.services.mira.registry import all_skills
from app.services.mira.resolve import Slots, read_amounts
from app.services.mira.run import run_plan
from app.services.mira.schemas import Block, Lang, QuoteBlock, Row, RowsBlock, SentenceBlock, TurnIn
from app.services.mira.skills.base import SkillResult
from app.services.mira.status import load_status
from app.services.mira.talk.check import (
    MAX_WORDS,
    _KIND_PATTERNS,
    _owner_mentions,
    check_reply,
)
from app.services.mira.talk.facts import Fact, FactSheet
from app.services.mira.talk.prompt import build_prompt
from app.services.mira.templates import say
from app.services.mira.understand import Understood, understand

MAX_SECONDS = 20.0
QUICK_SECONDS = 6.0      # the master plan: a longer wait for the model gives the quick answer

_WORRY_RE = re.compile(
    r'\b(?:nervous|worried|scared|afraid|anxious|panic|panicking|fear)\b|'
    r'\b(?:dar\s+lag|ghabrahat|chinta)\b|घबराहट|डर\s+लग|चिंता|परेशान',
    re.I,
)
_FALL_NOTE_RE = re.compile(
    r'\b(?:fall|fell|crash|drop|dropped|down|panic|panicked|decline|dip)\b|'
    r'गिरावट|गिरा|मंदी|घटा',
    re.I,
)
# Lines of the sheet about one fund or one sector, not about a person's whole money.
_ABOUT_ONE_THING = {'portfolio.holdings', 'portfolio.movers', 'overlap.sector', 'sips.list'}
_MINE_RE = re.compile(r'(?<![\w\u0900-\u097f])(?:i|my|mine|mera|mere|meri|mujhe|मेरा|मेरे|मेरी|मुझे)(?![\w\u0900-\u097f])', re.I)
_PCT_RE = re.compile(r'(?<!\w)(\d+(?:\.\d+)?)\s*%')
_CONFIRM_TAG_RE = re.compile(r'(?:right|isn\'?t\s+it|isnt\s+it|correct|true|na)\s*\?$|है\s*न\s*[?？]?$|सही\s*है\s*न\s*[?？]?$', re.I)
_TARGET_OR_INTENT_RE = re.compile(
    r'\b(?:can\s+i|will\s+i|could\s+i|reach|target|goal|aim|save|invest|put\s+in|add|sell|withdraw|if\s+i|want\s+to|plan\s+to)\b|'
    r'लक्ष्य|अगर|चाहिए|लगाना|पहुँच|हो\s+जाएगा|बनाना',
    re.I,
)
_VALUE_CLAIM_RE = re.compile(r'\b(?:i\s+have|we\s+have|total|worth|value|portfolio|mere\s+paas|kul)\b|मेरे\s+पास|कुल', re.I)
_HINGLISH_INPUT_RE = re.compile(
    r'\b(?:mera|mere|meri|kitna|kitni|hai|hain|kya|kaise|kyun|batao|paisa|paise|nikaal|karo|abhi|theek|aur|sab|par|'
    r'aapka|aapke|aapki|parivaar|parivar|rakam|hissa|dikhao|samjhao|kyunki|wajah|shayad|kuch|nahi)\b',
    re.I,
)


class Writer(Protocol):
    def reply(self, messages: list[dict[str, str]], facts: list[str], max_words: int) -> Iterator[str]: ...


@dataclass(frozen=True)
class _JournalQuote:
    text: str
    date_label: str


def _sentence(text: str) -> SentenceBlock:
    return SentenceBlock(type='sentence', text=text, plain=text.replace('**', ''))


def _is_worry(text: str) -> bool:
    return bool(_WORRY_RE.search(text))


def _is_hinglish_input(text: str) -> bool:
    if re.search(r'[\u0900-\u097f]', text):
        return False
    return len(_HINGLISH_INPUT_RE.findall(text)) >= 2


def _load_fall_note(ctx, language: Lang, scope_member_ids: set[str]) -> _JournalQuote | None:
    db = getattr(ctx, 'db', None)
    user = getattr(ctx, 'user', None)
    if db is None or user is None:
        return None
    has_consent = bool(getattr(ctx, 'consent', {}).get('mira_journal'))
    if not has_consent:
        try:
            has_consent = bool(load_status(db, user).consent.get('mira_journal'))
        except Exception:  # noqa: BLE001
            has_consent = False
    if not has_consent:
        return None
    notes = db.scalars(
        select(JournalNote)
        .where(JournalNote.user_id == user.id, JournalNote.deleted_at.is_(None))
        .order_by(JournalNote.note_date.desc(), JournalNote.created_at.desc())
    ).all()
    for note in notes:
        combined = f'{note.title} {note.body_text}'
        if not (_FALL_NOTE_RE.search(combined) and note.body_text.strip()):
            continue
        member_links = db.scalars(
            select(JournalNoteLink.target_id).where(
                JournalNoteLink.note_id == note.id,
                JournalNoteLink.kind == 'member',
            )
        ).all()
        if member_links and not (set(member_links) & scope_member_ids):
            continue
        dt = note.note_date
        date_label = f'{MONTHS[language][dt.month - 1]} {dt.year}'
        return _JournalQuote(text=note.body_text.strip(), date_label=date_label)
    return None


def _parse_money(text: str) -> Decimal | None:
    cleaned = text.replace('₹', '').replace(',', '').replace('−', '-').strip()
    try:
        return Decimal(cleaned)
    except Exception:  # noqa: BLE001
        return None


def _named_in(fact: Fact) -> str:
    """The fund or sector a line of the sheet is about: "Nalin · Nova Flexi Cap (Change): …"."""
    return fact.text.split('·', 1)[-1].split('(', 1)[0].split(':', 1)[0].strip()


def _has_fallen(sheet: FactSheet) -> bool:
    return any(sign == -1 for fact in sheet.facts if fact.key in ('portfolio.movers', 'portfolio.change_explained') for sign in fact.signs)


def _totals(sheet: FactSheet, question: str) -> RowsBlock | None:
    """The total of the person asked about, or everyone's: something to read when the words did not work out."""
    facts = [fact for fact in sheet.facts if fact.key == 'portfolio.total_value' and fact.figures]
    asked = {owner for _, owner in _owner_mentions(question, sheet, {fact.owner for fact in sheet.facts})}
    facts = [fact for fact in facts if fact.owner in asked] or facts
    if not facts:
        return None
    rows = [Row(label=fact.owner, value=fact.figures[0], sub=fact.figures[-1]) for fact in facts]
    return RowsBlock(type='rows', style='facts', rows=rows, plain='; '.join(f'{row.label}: {row.value} ({row.sub})' for row in rows))


def _scale_slots(sheet: FactSheet, question: str) -> dict[str, str] | None:
    if not sheet.events:
        return None
    all_owners = {f.owner for f in sheet.facts} | set(sheet.members)
    mentions = _owner_mentions(question, sheet, all_owners)
    asked_owner = mentions[0][1] if len({o for _, o in mentions}) == 1 else None
    family_owners = {'your family', 'आपका परिवार'}
    allowed_sector_owners = {asked_owner} if asked_owner else family_owners

    events_lower = ' '.join(sheet.events).casefold()
    sector_fact = None
    for fact in sheet.facts:
        if fact.key != 'overlap.sector' or len(fact.figures) < 2:
            continue
        if fact.owner not in allowed_sector_owners and not (fact.owner in family_owners and asked_owner is None):
            continue
        sector_name = _named_in(fact)
        if sector_name and re.search(r'(?<!\w)' + re.escape(sector_name.casefold()) + r'(?!\w)', events_lower):
            sector_fact = fact
            break
    if sector_fact is None:
        return None

    # Find the fund with the biggest fall (never a fund that rose).
    worst_fact = None
    worst_fig = None
    worst_abs = Decimal('-1')
    for fact in sheet.facts:
        if fact.key != 'portfolio.movers' or not fact.figures or (asked_owner and fact.owner != asked_owner):
            continue
        # Only a fund that really holds this sector: otherwise the line would claim a link that is not there.
        if not any(sector == sector_name and fund.startswith(_named_in(fact).rstrip('…')) for fund, sector in sheet.fund_sectors):
            continue
        for idx, fig in enumerate(fact.figures):
            is_neg = (fact.signs[idx] == -1) if idx < len(fact.signs) else fig.startswith(('−', '-'))
            if not is_neg:
                continue
            val = _parse_money(fig.rstrip('%'))
            if val is not None and abs(val) > worst_abs:
                worst_abs = abs(val)
                worst_fact = fact
                worst_fig = fig
    if worst_fact is None or worst_fig is None:
        return None

    sector_share = next((fig for fig in sector_fact.figures if fig.endswith('%')), None)
    if sector_share is None:
        return None
    sector_body, fund_body = _named_in(sector_fact), _named_in(worst_fact)
    if not sector_body or not fund_body:
        return None
    return {
        'sector': sector_body,
        'share': sector_share,
        'who': sector_fact.owner,
        'fund': fund_body,
        'change': worst_fig,
    }


def _check_user_figure(question: str, sheet: FactSheet) -> str | None:
    stripped = question.strip()
    has_confirm = bool(_CONFIRM_TAG_RE.search(stripped))
    is_question = '?' in stripped or '？' in stripped
    if not has_confirm and is_question:
        return None
    if _TARGET_OR_INTENT_RE.search(stripped):
        return None

    amounts = read_amounts(question)
    pct_match = _PCT_RE.search(question)
    if not amounts and not pct_match:
        return None

    all_owners = {f.owner for f in sheet.facts} | set(sheet.members)
    mentions = _owner_mentions(question, sheet, all_owners)
    distinct_owners = {o for _, o in mentions}
    if not distinct_owners and sheet.self_owner and _MINE_RE.search(question):
        target_owner = sheet.self_owner
    elif len(distinct_owners) == 1:
        target_owner = next(iter(distinct_owners))
    elif not distinct_owners and len(all_owners) == 1:
        target_owner = next(iter(all_owners))
    else:
        return None

    kinds_mentioned = {k for k, pat in _KIND_PATTERNS.items() if pat.search(question)}
    if not kinds_mentioned and amounts and _VALUE_CLAIM_RE.search(question):
        kinds_mentioned = {'value'}
    if len(kinds_mentioned) != 1:
        return None
    target_kind = next(iter(kinds_mentioned))

    # A claim about a named fund or sector is held against that one only; any other claim never against one of them.
    names = {_named_in(fact) for fact in sheet.facts if fact.key in _ABOUT_ONE_THING}
    asked_names = {name for name in names if name and name.casefold() in question.casefold()}
    facts = [fact for fact in sheet.facts if fact.owner == target_owner and fact.key != 'goal'
             and (_named_in(fact) in asked_names if asked_names else fact.key not in _ABOUT_ONE_THING)]
    unit = '₹' if amounts else '%'
    claimed = amounts[0].value if amounts else Decimal(pct_match.group(1))
    found = {fig for fact in facts for fig, kind in zip(fact.figures, fact.kinds) if unit in fig and kind == target_kind}
    values = {fig: _parse_money(fig.rstrip('%')) for fig in found}
    if any(value and abs(claimed - value) / abs(value) <= Decimal('0.01') for value in values.values()):
        return None
    # With two possible figures Mira does not know which one is meant, so it does not contradict.
    return next(iter(found)) if len(found) == 1 and next(iter(values.values())) else None


def _skill_params(entry, slots: Slots, sliders: dict[str, str] | None) -> tuple[dict, str | None]:
    values = {
        'member_id': slots.member_id,
        'scheme_id': slots.fund_id,
        'fund_id': slots.fund_id,
        'fund': slots.fund_id,
        'amount': slots.amount,
    }
    if slots.period:
        period = period_for(entry, slots.period, today_ist())
        values.update(period=period, start=slots.period.start, end=slots.period.end)
    selected = {'member_id', 'scheme_id', 'fund_id', 'fund', 'period', 'start', 'end'}
    values.update({key: value for key, value in (sliders or {}).items() if key not in selected})
    params = {k: v for k, v in values.items() if k in entry.inputs.model_fields and v is not None}
    for name, field in entry.inputs.model_fields.items():
        if field.is_required() and name not in params:
            if name in ('fund', 'fund_id', 'scheme_id'):
                return params, 'ask.which_fund'
            if name in ('period', 'start', 'end'):
                return params, 'ask.year'
            return params, 'ask.which'
    return params, None


def _is_ask_back(understood: Understood) -> bool:
    if understood.route != 'asked' or understood.ask is None:
        return False
    if understood.options:
        return True
    if understood.ask.text != say('ask.which', understood.language):
        return True
    return len(matching_keys(understood.question)) > 1


def _stream_with_deadline(
    writer: Writer,
    messages: list[dict[str, str]],
    fact_lines: list[str],
    deadline: float,
) -> tuple[str | None, bool]:
    """Collect streamed chunks in a worker thread until `deadline`. Returns (text, timed_out)."""
    q: queue.Queue[tuple[str, object]] = queue.Queue()
    stop_event = threading.Event()
    it_holder: list[object] = [None]

    def worker() -> None:
        it = None
        try:
            it = writer.reply(messages, fact_lines, MAX_WORDS)
            it_holder[0] = it
            for chunk in it:
                if stop_event.is_set():
                    break
                q.put(('chunk', chunk))
            q.put(('done', None))
        except Exception as exc:  # noqa: BLE001
            q.put(('err', exc))
        finally:
            close = getattr(it, 'close', None)
            if callable(close):
                try:
                    close()
                except Exception:  # noqa: BLE001
                    pass

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    parts: list[str] = []
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            stop_event.set()
            close = getattr(it_holder[0], 'close', None)
            if callable(close):
                try:
                    close()
                except Exception:  # noqa: BLE001
                    pass
            return None, True
        try:
            kind, payload = q.get(timeout=remaining)
        except queue.Empty:
            stop_event.set()
            close = getattr(it_holder[0], 'close', None)
            if callable(close):
                try:
                    close()
                except Exception:  # noqa: BLE001
                    pass
            return None, True
        if kind == 'chunk':
            parts.append(str(payload))
        elif kind == 'done':
            return ''.join(parts).strip(), False
        elif kind == 'err':
            raise payload  # type: ignore[misc]


def converse(
    ctx,
    turn_in: TurnIn,
    sheet: FactSheet,
    on_step: Callable[[str], None] | None = None,
    *,
    writer: Writer | None = None,
) -> list[Block]:
    """Answer `turn_in` safely: guards first, figures first, checked model prose after.

    The model may take 20 seconds. The caller must end its own database transaction first (as `turns.py` does):
    a connection that is already in use when this starts stays in use while the model writes."""
    db = getattr(ctx, 'db', None)
    opened_tx = db is not None and not db.in_transaction()

    question = redact(turn_in.text)
    language: Lang = turn_in.language

    def fallen_back(blocks: list[Block]) -> list[Block]:
        """The approved sentence promises figures, so there must be some."""
        if any(b.type in ('figure', 'rows', 'chart') for b in blocks):
            return [*blocks, _sentence(say('talk.fallback', language)), *closing]
        return without_words(blocks, sheet, question, language)

    understood = understand(ctx, turn_in, Slots(), classifier=None)
    if understood.distress:
        return [_sentence(say('guard.distress', understood.language))]
    if understood.pressure:
        return [_sentence(say('guard.pressure', understood.language))]
    if understood.wants_advice or understood.out_of_domain or _is_ask_back(understood):
        return compose(ctx, understood, [])

    all_skill_blocks: list[Block] = []
    figure_blocks: list[Block] = []
    closing: list[Block] = []

    if understood.route == 'pattern' and understood.skill_key:
        skills = {entry.key: entry for entry in all_skills()}
        entry = skills.get(understood.skill_key)
        if entry is not None:
            params, ask_key = _skill_params(entry, understood.slots, turn_in.sliders)
            if ask_key is not None:
                return [_sentence(say(ask_key, understood.language))]
            try:
                results: list[SkillResult] = run_plan(ctx, [(entry.key, params)])
            except MiraError:
                raise
            except Exception as exc:  # noqa: BLE001
                record_degraded('mira', 'talk_skill_failed', entry.key, type(exc).__name__)
                return fallen_back([])
            all_skill_blocks = compose(ctx, understood, results)
            # The model writes the sentences, the rest of the answer stays as the skill gave it.
            figure_blocks = [b for b in all_skill_blocks if b.type not in ('sentence', 'next')]
            figure_blocks.sort(key=lambda b: b.type == 'missing')       # what is not known comes after what is
            closing = [b for b in all_skill_blocks if b.type == 'next']
            if not any(b.type in ('figure', 'rows', 'chart') for b in figure_blocks):
                # An explanation, or nothing to show: the approved words are the whole answer.
                return all_skill_blocks

    def release() -> None:
        if opened_tx and db is not None and db.in_transaction():
            db.rollback()

    if writer is None:
        release()
        return all_skill_blocks or fallen_back([])
    lead, words = own_words(ctx, turn_in.text, sheet, language, understood.slots.member_id, on_step, writer=writer, release=release)
    blocks = [*figure_blocks, *lead]
    return [*blocks, words, *closing] if words is not None else fallen_back(blocks)


def needs_words(question: str, sheet: FactSheet) -> bool:
    """A worry after a fall, or a wrong figure: Mira has something to say although no lookup was asked for."""
    question = redact(question)
    return (_is_worry(question) and _has_fallen(sheet)) or _check_user_figure(question, sheet) is not None


def without_words(blocks: list[Block], sheet: FactSheet, question: str, language: Lang) -> list[Block]:
    """The approved sentence promises figures, so there must be some."""
    totals = _totals(sheet, redact(question))
    return [*blocks, _sentence(say('talk.fallback', language)), totals] if totals else [*blocks, _sentence(say('error.failed', language))]


def _complete(text: str) -> bool:
    """A stream that broke off or ran into its limit ends in the middle of a sentence."""
    return bool(re.search(r'[.!?।]["”’)*]*\s*$', text))


def own_words(ctx, text: str, sheet: FactSheet, language: Lang, member_id, on_step, *, writer: Writer,
              release: Callable[[], None], must: tuple[str, ...] = (), seconds: float | None = None) -> tuple[list[Block], SentenceBlock | None]:
    """The approved lines that come first, and Mira's own checked sentences, or None when they did not work out.

    `release` gives the database connection back before the model writes. `must`: figures of the answer; words that
    name none of them are about something else."""
    db = getattr(ctx, 'db', None)
    question = redact(text)
    asked_in = 'hi-en' if language == 'en' and _is_hinglish_input(text) else None
    # Read everything from the database before the writer runs.
    worry = _is_worry(question) and _has_fallen(sheet)      # its words speak of "a week like this"
    scope_ids = {str(member_id)} if member_id is not None else {str(mid) for mid in getattr(ctx, 'member_ids', ())}
    fall_note = _load_fall_note(ctx, language, scope_ids) if worry and db is not None else None
    release()

    lead: list[Block] = []
    if worry:
        lead.append(_sentence(say('talk.worry', language)))
        scale = _scale_slots(sheet, question)
        if scale is not None:
            lead.append(_sentence(say('talk.scale', language, **scale)))
        if fall_note is not None:
            lead.append(_sentence(say('talk.own_note', language, date=fall_note.date_label)))
            lead.append(QuoteBlock(type='quote', kind='note', text=fall_note.text, plain=fall_note.text,
                                   small=fall_note.date_label, href='/journal'))
    disagreed_value = _check_user_figure(question, sheet)
    if disagreed_value is not None:
        lead.append(_sentence(say('talk.disagree', language, value=disagreed_value)))

    if on_step is not None:
        on_step(say('step.checking', language))
    deadline = time.monotonic() + (MAX_SECONDS if seconds is None else seconds)
    problem = None
    for _ in range(2):
        messages, fact_lines = build_prompt(question, sheet, language, **({'retry_problem': problem} if problem else {}))
        try:
            reply, timed_out = _stream_with_deadline(writer, messages, fact_lines, deadline)
        except Exception as exc:  # noqa: BLE001
            record_degraded('mira', 'talk_writer_failed', 'converse', type(exc).__name__)
            return lead, None
        if timed_out or reply is None:
            record_degraded('mira', 'talk_timeout', 'converse', 'Model reply timed out')
            return lead, None
        problems = check_reply(reply, sheet, language, disagreed_value=disagreed_value, asked_in=asked_in)
        problem = problems[0].code if problems else 'incomplete' if not _complete(reply) else (
            'other_subject' if must and not any(figure in reply for figure in must) else None)
        if problem is None:
            return lead, _sentence(reply)
        if time.monotonic() > deadline:
            break
    record_degraded('mira', 'talk_check_failed', 'converse', problem or 'timeout')
    return lead, None
