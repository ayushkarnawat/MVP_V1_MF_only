"""Show me where (A11): point the person to the right page and card."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import or_, select

from app.models.mira import MiraThread, MiraTurn
from app.services.mira.schemas import (
    Focus,
    Next,
    NextBlock,
    Open,
    PageContext,
    Row,
    RowsBlock,
    SentenceBlock,
    Turn,
)
from app.services.mira.skills.base import SkillContext
from app.services.mira.skills.shared import line
from app.services.mira.templates import sentences
from app.services.mira.where_map import WHERE, Place

_WB_START = r"(?<![\w\u0900-\u097f])"
_WB_END = r"(?![\w\u0900-\u097f])"

# Only sentences that ask for a place. "Where am I losing money", "maine kaha tha" and "if I open a new FD" are
# ordinary questions, so "open", "add" and "delete" count only as an order: at the start in English, at the end in Hindi.
_VERB = r"(?:open|find|add(?!\s+up)|delete|remove|erase|update|change|edit|(?:view|see|check)(?!\s+(?:how|what|if|why|whether))|get\s+to|go\s+to|download|import|upload|give|sign|withdraw(?=\s+(?:my\s+)?consent))"
_THING = r"(?:\s+[\w&'’-]+){1,6}\s*[?.!]*\s*$"
_INTENT_RE = re.compile(
    _WB_START + r"where\s+(?:is|are|can|to|(?:do|should|would|could|must)\s+(?:i|we)\s+" + _VERB + r")" + _WB_END
    + r"|\bwhere\s*[?.!]*\s*$"
    + r"|\b(?:show|tell)\s+me\s+where\b|\b(?:take|bring)\s+me\s+to\b"
    + r"|^\s*(?:please\s+|can\s+you\s+)?(?:open|go\s+to|navigate\s+to|(?:add|delete|remove|erase|update|change)(?:\s+(?:my|a|an|the))?(?!\s+(?:kar|up)))" + _THING
    + r"|^\s*(?:how\s+(?:do\s+i|to|can\s+i))\s+" + _VERB + _THING
    + r"|" + _WB_START + r"(?:kahan|kahaan|kidhar)(?!\s+(?:tak|ja|gaya|gayi|gaye)" + _WB_END + r")" + _WB_END
    + r"|" + _WB_START + r"kaha\s+(?:hai|hain|milega|milegi|milenge|dikhega|dikhegi|jau|jaun|jaau|jodu|dekhu|kholu|se)" + _WB_END
    + r"|" + _WB_START + r"(?:kholo|khol\s+do|kholna\s+hai|jodo|jodna\s+hai|badalna\s+hai|hatao|hatana\s+hai|mitana\s+hai)\s*[?.!]*\s*$"
    + r"|" + _WB_START + r"kaise\s+(?:khole|kholu|kholun|jodu|jodun|jode|badlu|badlun|badle|hatau|hataun|hataye|mitau|mitaun|mitaye|dekhu|dekhun|(?:delete|add|change|update|remove)\s+kar(?:u|un|e|en)?)" + _WB_END
    + r"|" + _WB_START + r"(?:कहाँ|कहां|किधर)(?!\s+(?:तक|जा|गया|गयी|गई|गए)" + _WB_END + r")" + _WB_END
    + r"|" + _WB_START + r"(?:खोलो|खोलें|खोल\s+दो|खोलना\s+है|जोड़ो|जोड़ें|जोड़ना\s+है|बदलो|बदलना\s+है|हटाओ|हटाना\s+है|मिटाओ|मिटाना\s+है)\s*[?.!।]*\s*$"
    + r"|" + _WB_START + r"कैसे\s+(?:खोलूँ|खोलूं|खोलें|जोड़ूँ|जोड़ूं|जोड़ें|बदलूँ|बदलूं|बदलें|हटाऊँ|हटाऊं|हटाएँ|हटाएं|मिटाऊँ|मिटाऊं|मिटाएँ|मिटाएं|देखूँ|देखूं|(?:डिलीट|ऐड|अपडेट)\s+कर(?:ूँ|ूं|ें))" + _WB_END,
    re.IGNORECASE,
)

# "मेरा खाता कैसे डिलीट करूँ": the two words need not stand side by side.
_ACCOUNT_RE = re.compile(
    _WB_START + r"(?:account|khata|अकाउंट|खाता)" + _WB_END + r"[^.?!।]{0,40}?" + _WB_START + r"(?:delete|close|erase|remove|hata\w*|mita\w*|band|डिलीट|बंद|हटा[\u0900-\u097f]*|मिटा[\u0900-\u097f]*)" + _WB_END,
    re.IGNORECASE,
)

_ADD_RE = re.compile(
    _WB_START + r"(?:add|new|jodo|jodu|jodun|jode|jodna|जोड़ूँ|जोड़ो|जोड़ें|जोड़ना|जोड़)" + _WB_END,
    re.IGNORECASE,
)

_SENSITIVE_RE = re.compile(
    _WB_START
    + r"(?:delete|erase|remove\s+account|sign|consent|withdraw|phone|mobile|email|"
    + r"हटा[\w\u0900-\u097f]*|मिटा[\w\u0900-\u097f]*|साइन|सहमति|अनुमति|फ़ोन|फोन|ईमेल|नंबर)"
    + _WB_END,
    re.IGNORECASE,
)

_KEYWORD_PATTERNS: list[tuple[str, Place, str, re.Pattern[str]]] = [
    (
        place_key,
        place,
        kw,
        re.compile(_WB_START + re.escape(kw) + _WB_END, re.IGNORECASE),
    )
    for place_key, place in WHERE.items()
    for kw in place.keywords
]


def _word(ctx: SkillContext, key: str, **slots) -> str:
    texts = sentences()
    if key in texts and ctx.language in texts[key]:
        return line(ctx, texts, key, **slots)
    return key


def _match_place(text: str) -> tuple[str, Place] | None:
    if _ACCOUNT_RE.search(text):
        return "data_privacy", WHERE["data_privacy"]
    best: tuple[int, str, Place] | None = None
    for place_key, place, kw, pattern in _KEYWORD_PATTERNS:
        if pattern.search(text):
            score = len(kw)
            if best is None or score > best[0]:
                best = (score, place_key, place)
    if best is None:
        return None
    _, place_key, place = best
    if place_key in ("gold", "gold_add"):
        target = "gold_add" if _ADD_RE.search(text) else "gold"
        return target, WHERE[target]
    if place_key in ("real_estate", "real_estate_add"):
        target = "real_estate_add" if _ADD_RE.search(text) else "real_estate"
        return target, WHERE[target]
    return place_key, place


def _build_steps(ctx: SkillContext, place: Place, current_route: str) -> list[Row]:
    steps = place.steps
    current = (current_route or "").rstrip("/") or "/"
    first_unreached = len(steps) - 1
    for idx, (_, route_hint) in enumerate(steps):
        hint = route_hint.rstrip("/") or "/"
        if not (current == hint or current.startswith(hint + "/")):
            first_unreached = idx
            break

    rows: list[Row] = []
    for idx, (step_key, _) in enumerate(steps):
        if idx < first_unreached:
            mark = "ok"
            sub_key = "where.step.here"
        elif idx == first_unreached:
            mark = "ask"
            sub_key = "where.step.press"
        else:
            mark = "skip"
            sub_key = "where.step.next"
        rows.append(
            Row(
                label=_word(ctx, f"where.step.{step_key}"),
                sub=_word(ctx, sub_key),
                mark=mark,
            )
        )
    return rows


def where(
    ctx: SkillContext,
    text: str,
    page: PageContext,
    *,
    thread_id: UUID | str | None = None,
) -> Turn | None:
    if not text or not _INTENT_RE.search(text):
        return None
    matched = _match_place(text)
    if matched is None:
        return None
    place_key, place = matched

    is_sensitive = place.sensitive or bool(_SENSITIVE_RE.search(text))
    highlight = None if is_sensitive else place.card
    open_card = None if is_sensitive else place.card

    place_label = _word(ctx, f"where.place.{place_key}")
    sentence_key = "where.sentence_open" if highlight is None else "where.sentence"
    sentence_text = _word(ctx, sentence_key, place=place_label)

    step_rows = _build_steps(ctx, place, page.route)
    go_label = _word(ctx, "where.go")
    let_me_label = _word(ctx, "where.let_me_press")

    blocks = [
        SentenceBlock(plain=sentence_text, type="sentence", text=sentence_text),
        RowsBlock(
            plain=", ".join(r.label for r in step_rows),
            type="rows",
            style="steps",
            rows=step_rows,
        ),
        NextBlock(
            plain=f"{go_label}. {let_me_label}.",
            type="next",
            style="foot",
            items=[
                Next(label=go_label, primary=True, do=Open(kind="open", href=place.href, card=open_card)),
                Next(label=let_me_label, do=Focus(kind="focus")),
            ],
        ),
    ]

    now_dt = datetime.now(timezone.utc)
    parsed_thread_id = UUID(str(thread_id)) if thread_id is not None else None
    thread = (
        ctx.db.scalar(
            select(MiraThread).where(
                MiraThread.id == parsed_thread_id,
                MiraThread.user_id == ctx.user.id,
                or_(MiraThread.expires_at.is_(None), MiraThread.expires_at > now_dt),
            )
        )
        if parsed_thread_id is not None
        else None
    )
    if thread is None:
        thread = MiraThread(user_id=ctx.user.id, saved=False, expires_at=now_dt + timedelta(hours=24))
        ctx.db.add(thread)
    thread.last_turn_at = now_dt
    ctx.db.flush()

    db_turn = MiraTurn(
        user_id=ctx.user.id,
        thread_id=thread.id,
        question_encrypted="",
        language=ctx.language,
        route_step="pattern",
        skill_keys=["where"],
        blocks=[b.model_dump() for b in blocks],
    )
    ctx.db.add(db_turn)
    ctx.db.flush()

    return Turn(
        id=str(db_turn.id),
        thread_id=str(thread.id),
        language=ctx.language,
        question=text,
        route="pattern",
        chips=[],
        blocks=blocks,
        highlight=highlight,
        test_version=False,
    )
