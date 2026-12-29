"""Voice input (/mira/voice) and speech output (/mira/speak) routes."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from email.parser import BytesParser
from email.policy import default as email_policy
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import or_, select, update
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session, sessionmaker

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.mira import MiraPreference, MiraThread, MiraTurn
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.explore.held import held_scheme_ids
from app.services.mira import voice_client
from app.services.mira.errors import MiraError
from app.services.mira.heard import best_of
from app.services.mira.schemas import Chip, Lang, Strict
from app.services.mira.status import load_status
from app.services.mira.templates import say as say_text
from app.services.mira.voice_client import (
    MAX_AUDIO_BYTES,
    VoiceBadFileError,
    VoiceBusyError,
    VoiceTooLongError,
    VoiceUnavailableError,
    speakable_text,
)
from app.services.settings import flag_enabled

router = APIRouter(route_class=MiraRoute)

VOICE_LOCK_SECONDS = 30
MAX_MULTIPART_BYTES = MAX_AUDIO_BYTES + 8192


class VoiceOut(Strict):
    text: str
    language: Lang
    chips: list[Chip]


class SpeakIn(Strict):
    turn_id: str


def voice_user(db: Session = Depends(get_db), user: User = Depends(consented_user)) -> User:
    status = load_status(db, user)
    if not flag_enabled(db, "mira_voice", account_id=user.id):
        raise MiraError("not_enabled", status.language)
    if status.consent["mira_voice"] is None:
        raise MiraError("consent_needed", status.language)
    return user


def _insert(db: Session, table):
    return (postgresql if db.get_bind().dialect.name == "postgresql" else sqlite).insert(table)


def _acquire_voice_lock(db: Session, user_id: UUID, now: datetime, language: Lang) -> datetime:
    db.execute(
        _insert(db, MiraPreference).values(user_id=user_id).on_conflict_do_nothing(index_elements=["user_id"])
    )
    busy_until = db.scalar(
        select(MiraPreference.busy_until).where(MiraPreference.user_id == user_id).with_for_update()
    )
    if busy_until is not None and busy_until.tzinfo is None:
        busy_until = busy_until.replace(tzinfo=timezone.utc)
    if busy_until is not None and busy_until > now:
        raise MiraError("busy", language)
    until = now + timedelta(seconds=VOICE_LOCK_SECONDS)
    db.execute(
        update(MiraPreference).where(MiraPreference.user_id == user_id).values(busy_until=until),
        execution_options={"synchronize_session": "fetch"},
    )
    return until


def _release_voice_lock(session_factory: sessionmaker, user_id: UUID, until: datetime) -> None:
    with session_factory() as fresh_db:
        fresh_db.execute(
            update(MiraPreference)
            .where(MiraPreference.user_id == user_id, MiraPreference.busy_until == until)
            .values(busy_until=None),
            execution_options={"synchronize_session": "fetch"},
        )
        fresh_db.commit()


def _parse_sound_multipart(content_type: str, body: bytes, language: Lang) -> bytes:
    if not content_type.lower().startswith("multipart/form-data"):
        raise MiraError("bad_file", language)
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1")
    msg = BytesParser(policy=email_policy).parsebytes(header + body)
    if not msg.is_multipart():
        raise MiraError("bad_file", language)
    for part in msg.iter_parts():
        if part.get_param("name", header="content-disposition") == "sound":
            payload = part.get_payload(decode=True)
            if isinstance(payload, bytes):
                return payload
    raise MiraError("bad_file", language)


def _user_language(session_factory: sessionmaker, user_id: UUID) -> Lang:
    with session_factory() as db:
        owner = db.get(User, user_id)
        if owner is None:
            return "en"
        return load_status(db, owner).language


def _prepare_voice_context(
    session_factory: sessionmaker,
    user_id: UUID,
    now: datetime,
) -> tuple[Lang, datetime, list[Scheme], list[HouseholdMember]]:
    with session_factory() as db:
        owner = db.get(User, user_id)
        language: Lang = load_status(db, owner).language if owner is not None else "en"
        lock_until = _acquire_voice_lock(db, user_id, now, language)
        held_ids = held_scheme_ids(db, user_id)
        funds = list(db.scalars(select(Scheme).where(Scheme.id.in_(held_ids)))) if held_ids else []
        people = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user_id)))
        db.expunge_all()
        db.commit()
        return language, lock_until, funds, people


def _load_speak_turn(
    session_factory: sessionmaker,
    user_id: UUID,
    turn_id_raw: str,
    now: datetime,
) -> tuple[Lang, Lang, str]:
    with session_factory() as db:
        owner = db.get(User, user_id)
        language: Lang = load_status(db, owner).language if owner is not None else "en"
        try:
            turn_uuid = UUID(turn_id_raw)
        except ValueError:
            raise MiraError("not_found", language) from None

        turn = db.scalar(
            select(MiraTurn)
            .join(MiraThread, MiraTurn.thread_id == MiraThread.id)
            .where(
                MiraTurn.id == turn_uuid,
                MiraTurn.user_id == user_id,
                MiraThread.user_id == user_id,
                or_(MiraThread.expires_at.is_(None), MiraThread.expires_at > now),
            )
        )
        if turn is None:
            raise MiraError("not_found", language)

        turn_lang: Lang = turn.language if turn.language in ("en", "hi") else language
        text = speakable_text(turn.blocks or [], turn_lang)
        if not text:
            raise MiraError("not_found", language)
        return language, turn_lang, text


@router.post("/voice", response_model=VoiceOut)
async def voice(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(voice_user),
):
    session_factory = sessionmaker(autoflush=False, bind=db.get_bind())
    user_id = user.id
    db.close()

    language: Lang = await asyncio.to_thread(_user_language, session_factory, user_id)
    raw_len = request.headers.get("content-length")
    if raw_len is not None:
        try:
            content_length = int(raw_len)
        except ValueError:
            raise MiraError("bad_file", language) from None
        if content_length < 0:
            raise MiraError("bad_file", language)
        if content_length > MAX_MULTIPART_BYTES:
            return JSONResponse(
                status_code=422,
                content={"code": "too_long", "message": say_text("voice.too_long", language)},
            )

    audio_bytes: bytes | None = None
    lock_until: datetime | None = None

    try:
        chunks: list[bytes] = []
        total = 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_MULTIPART_BYTES:
                return JSONResponse(
                    status_code=422,
                    content={"code": "too_long", "message": say_text("voice.too_long", language)},
                )
            chunks.append(chunk)
        raw_body = b"".join(chunks)
        del chunks
        if not raw_body:
            raise MiraError("bad_file", language)

        audio_bytes = await asyncio.to_thread(
            _parse_sound_multipart, request.headers.get("content-type", ""), raw_body, language)
        del raw_body
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            return JSONResponse(
                status_code=422,
                content={"code": "too_long", "message": say_text("voice.too_long", language)},
            )
        if not audio_bytes:
            raise MiraError("bad_file", language)

        now = datetime.now(timezone.utc)
        language, lock_until, funds, people = await asyncio.to_thread(_prepare_voice_context, session_factory, user_id, now)

        try:
            transcripts = await voice_client.hear(audio_bytes)
        except VoiceUnavailableError:
            return JSONResponse(
                status_code=503,
                content={"code": "failed", "message": say_text("voice.unavailable", language)},
            )
        except VoiceBusyError:
            raise MiraError("busy", language) from None
        except VoiceTooLongError:
            return JSONResponse(
                status_code=422,
                content={"code": "too_long", "message": say_text("voice.too_long", language)},
            )
        except VoiceBadFileError:
            raise MiraError("bad_file", language) from None

        heard = best_of(
            {"hi": transcripts["hi"], "en": transcripts["en"]},
            funds,
            people,
            menu_language=language,
        )
        return VoiceOut(text=heard.text, language=heard.language, chips=list(heard.chips))
    finally:
        audio_bytes = None
        if lock_until is not None:
            await asyncio.to_thread(_release_voice_lock, session_factory, user_id, lock_until)


@router.post("/speak")
async def speak(
    body: SpeakIn,
    db: Session = Depends(get_db),
    user: User = Depends(voice_user),
):
    session_factory = sessionmaker(autoflush=False, bind=db.get_bind())
    user_id = user.id
    db.close()

    now = datetime.now(timezone.utc)
    language, turn_lang, text = await asyncio.to_thread(_load_speak_turn, session_factory, user_id, body.turn_id, now)

    try:
        wav_bytes = await voice_client.say(text, turn_lang)
    except VoiceUnavailableError:
        return JSONResponse(
            status_code=503,
            content={"code": "failed", "message": say_text("voice.unavailable", language)},
        )
    except VoiceBusyError:
        raise MiraError("busy", language) from None

    return Response(content=wav_bytes, media_type="audio/wav")
