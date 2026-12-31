"""Controlled free conversation: guards, facts, figures first, checked model prose."""
import re
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from sqlalchemy import select

from app.models.journal import JournalNote
from app.services.admin.degraded import record_degraded
from app.services.mira.compose import compose
from app.services.mira.errors import MiraError
from app.services.mira.guards import distress, pressure
from app.services.mira.money_text import MONTHS
from app.services.mira.redact import redact
from app.services.mira.registry import all_skills
from app.services.mira.resolve import Slots, read_amounts
from app.services.mira.schemas import Block, Lang, QuoteBlock, SentenceBlock, TurnIn
from app.services.mira.skills.base import SkillResult
from app.services.mira.status import load_status
from app.services.mira.talk.check import MAX_WORDS, check_reply
from app.services.mira.talk.facts import FactSheet
from app.services.mira.talk.prompt import build_prompt
from app.services.mira.templates import say
from app.services.mira.understand import understand

MAX_SECONDS = 20.0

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
_PCT_RE = re.compile(r'(?<!\w)(\d+(?:\.\d+)?)\s*%')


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


def _load_fall_note(ctx, language: Lang) -> _JournalQuote | None:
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
        if _FALL_NOTE_RE.search(combined) and note.body_text.strip():
            dt = note.note_date
            date_label = f'{MONTHS[language][dt.month - 1]} {dt.year}'
            return _JournalQuote(text=note.body_text.strip(), date_label=date_label)
    return None


def _scale_slots(sheet: FactSheet) -> dict[str, str] | None:
    sector_fact = next((f for f in sheet.facts if f.key == 'overlap.sector' and len(f.figures) >= 2), None)
    mover_fact = next((f for f in sheet.facts if f.key == 'portfolio.movers' and f.figures), None)
    if sector_fact is None or mover_fact is None:
        return None
    sector_share = next((fig for fig in sector_fact.figures if fig.endswith('%')), None)
    mover_change = next((fig for fig in mover_fact.figures if '₹' in fig or fig.endswith('%')), None)
    if sector_share is None or mover_change is None:
        return None
    # Extract label between "owner · " and ":"
    sector_body = sector_fact.text.split('·', 1)[-1].split(':', 1)[0].strip()
    fund_body = mover_fact.text.split('·', 1)[-1].split(':', 1)[0].strip()
    if not sector_body or not fund_body:
        return None
    return {
        'sector': sector_body,
        'share': sector_share,
        'who': sector_fact.owner,
        'fund': fund_body,
        'change': mover_change,
    }


def _parse_money(text: str) -> Decimal | None:
    cleaned = text.replace('₹', '').replace(',', '').replace('−', '-').strip()
    try:
        return Decimal(cleaned)
    except Exception:  # noqa: BLE001
        return None


def _check_user_figure(question: str, sheet: FactSheet) -> str | None:
    amounts = read_amounts(question)
    if amounts:
        user_val = amounts[0].value
        candidates = [
            (fig, _parse_money(fig))
            for fact in sheet.facts
            if fact.key == 'portfolio.total_value'
            for fig in fact.figures
            if '₹' in fig
        ]
        if not candidates:
            candidates = [
                (fig, _parse_money(fig))
                for fact in sheet.facts
                for fig in fact.figures
                if '₹' in fig
            ]
        for fig_str, sheet_val in candidates:
            if sheet_val is not None and sheet_val != 0:
                if abs(user_val - sheet_val) / abs(sheet_val) > Decimal('0.01'):
                    return fig_str
                return None

    pct_match = _PCT_RE.search(question)
    if pct_match:
        user_pct = Decimal(pct_match.group(1))
        for fact in sheet.facts:
            for fig in fact.figures:
                if fig.endswith('%'):
                    sheet_pct = Decimal(fig.rstrip('%').replace('−', '-'))
                    if sheet_pct != 0 and abs(user_pct - sheet_pct) / abs(sheet_pct) > Decimal('0.01'):
                        return fig
                    return None
    return None


def _run_skill_blocks(ctx, turn_in: TurnIn) -> tuple[list[Block], list[Block]]:
    """Run matching deterministic skill before any model call. Returns (all_blocks, figure_blocks)."""
    try:
        understood = understand(ctx, turn_in, Slots(), classifier=None)
    except MiraError:
        return [], []
    if understood.route != 'pattern' or not understood.skill_key:
        return [], []
    skills = {entry.key: entry for entry in all_skills()}
    entry = skills.get(understood.skill_key)
    if entry is None:
        return [], []
    params: dict = {}
    if 'member_id' in entry.inputs.model_fields and understood.slots.member_id is not None:
        params['member_id'] = understood.slots.member_id
    if 'fund' in entry.inputs.model_fields and understood.slots.fund_id is not None:
        params['fund'] = understood.slots.fund_id
    if 'amount' in entry.inputs.model_fields and understood.slots.amount is not None:
        params['amount'] = understood.slots.amount
    try:
        q = entry.inputs.model_validate(params)
        result: SkillResult = entry.execute(ctx, q)
    except Exception:  # noqa: BLE001
        return [], []
    blocks = compose(ctx, understood, [result])
    figure_blocks = [b for b in blocks if b.type in ('figure', 'rows')]
    return blocks, figure_blocks


def _stream_with_deadline(
    writer: Writer,
    messages: list[dict[str, str]],
    fact_lines: list[str],
    deadline: float,
) -> tuple[str | None, bool]:
    """Collect streamed chunks until `deadline`. Returns (text, timed_out)."""
    parts: list[str] = []
    for chunk in writer.reply(messages, fact_lines, MAX_WORDS):
        if time.monotonic() > deadline:
            return None, True
        parts.append(chunk)
    return ''.join(parts).strip(), False


def converse(
    ctx,
    turn_in: TurnIn,
    sheet: FactSheet,
    on_step: Callable[[str], None] | None = None,
    *,
    writer: Writer | None = None,
) -> list[Block]:
    """Answer `turn_in` safely: guards first, figures first, checked model prose after."""
    question = redact(turn_in.text)
    language: Lang = turn_in.language

    if distress(question):
        return [_sentence(say('guard.distress', language))]
    if pressure(question):
        return [_sentence(say('guard.pressure', language))]

    # Read everything from the database before the writer runs.
    worry = _is_worry(question)
    fall_note = _load_fall_note(ctx, language) if worry else None
    all_skill_blocks, figure_blocks = _run_skill_blocks(ctx, turn_in)

    if writer is None:
        if all_skill_blocks:
            return all_skill_blocks
        return [_sentence(say('talk.fallback', language))]

    blocks: list[Block] = list(figure_blocks)

    if worry:
        blocks.append(_sentence(say('talk.worry', language)))
        scale = _scale_slots(sheet)
        if scale is not None:
            blocks.append(_sentence(say('talk.scale', language, **scale)))
        if fall_note is not None:
            blocks.append(_sentence(say('talk.own_note', language, date=fall_note.date_label)))
            blocks.append(QuoteBlock(
                type='quote',
                kind='note',
                text=fall_note.text,
                plain=fall_note.text,
                small=fall_note.date_label,
                href='/journal',
            ))

    disagreed_value = _check_user_figure(question, sheet)
    if disagreed_value is not None:
        blocks.append(_sentence(say('talk.disagree', language, value=disagreed_value)))

    if on_step is not None:
        on_step(say('step.checking', language))

    deadline = time.monotonic() + MAX_SECONDS
    messages, fact_lines = build_prompt(question, sheet, language)

    try:
        reply_text, timed_out = _stream_with_deadline(writer, messages, fact_lines, deadline)
    except Exception as exc:  # noqa: BLE001
        record_degraded('mira', 'talk_writer_failed', 'converse', type(exc).__name__)
        blocks.append(_sentence(say('talk.fallback', language)))
        return blocks

    if timed_out or reply_text is None:
        record_degraded('mira', 'talk_timeout', 'converse', 'Model reply timed out')
        blocks.append(_sentence(say('talk.fallback', language)))
        return blocks

    problems = check_reply(reply_text, sheet, language, disagreed_value=disagreed_value)
    if not problems:
        blocks.append(_sentence(reply_text))
        return blocks

    # One second try with the problem code only (never the wrong text).
    if time.monotonic() > deadline:
        record_degraded('mira', 'talk_timeout', 'converse', 'Model retry deadline exceeded')
        blocks.append(_sentence(say('talk.fallback', language)))
        return blocks

    retry_messages, retry_facts = build_prompt(question, sheet, language, retry_problem=problems[0].code)
    try:
        retry_text, timed_out = _stream_with_deadline(writer, retry_messages, retry_facts, deadline)
    except Exception as exc:  # noqa: BLE001
        record_degraded('mira', 'talk_writer_failed', 'converse', type(exc).__name__)
        blocks.append(_sentence(say('talk.fallback', language)))
        return blocks

    if timed_out or retry_text is None:
        record_degraded('mira', 'talk_timeout', 'converse', 'Model retry timed out')
        blocks.append(_sentence(say('talk.fallback', language)))
        return blocks

    retry_problems = check_reply(retry_text, sheet, language, disagreed_value=disagreed_value)
    if not retry_problems:
        blocks.append(_sentence(retry_text))
        return blocks

    record_degraded('mira', 'talk_check_failed', 'converse', retry_problems[0].code)
    blocks.append(_sentence(say('talk.fallback', language)))
    return blocks
