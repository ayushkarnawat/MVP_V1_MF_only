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

_INTENT_RE = re.compile(
    r"\b(where|find|open|go to|show me|how do i|how to|change|update|delete|remove|add|"
    r"kahan|kaha|kidhar|kaise|kholo|khol|batao|badlu|badalna|hatana|mitana|jodo)\b"
    r"|कहाँ|किधर|कैसे|खोल|जाऊँ|बदल|हटा|मिटा|जोड़",
    re.IGNORECASE,
)

_SENSITIVE_RE = re.compile(
    r"\b(delete|erase|remove account|sign|consent|withdraw|phone|mobile|email)\b"
    r"|हटा|मिटा|साइन|सहमति|अनुमति|फ़ोन|फोन|ईमेल|नंबर",
    re.IGNORECASE,
)


def _word(ctx: SkillContext, key: str, **slots) -> str:
    texts = sentences()
    if key in texts and ctx.language in texts[key]:
        return line(ctx, texts, key, **slots)
    return key


def _match_place(text: str) -> tuple[str, Place] | None:
    lowered = text.casefold()
    best: tuple[int, str, Place] | None = None
    for place_key, place in WHERE.items():
        for kw in place.keywords:
            if kw.casefold() in lowered:
                score = len(kw)
                if best is None or score > best[0]:
                    best = (score, place_key, place)
    return (best[1], best[2]) if best is not None else None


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
