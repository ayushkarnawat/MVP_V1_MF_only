"""Voice input (/mira/voice) and speech output (/mira/speak) routes."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select, update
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


def _acquire_voice_lock(db: Session, user: User, now: datetime, language: Lang) -> datetime:
    db.execute(
        _insert(db, MiraPreference).values(user_id=user.id).on_conflict_do_nothing(index_elements=["user_id"])
    )
    busy_until = db.scalar(
        select(MiraPreference.busy_until).where(MiraPreference.user_id == user.id).with_for_update()
    )
    if busy_until is not None and busy_until.tzinfo is None:
        busy_until = busy_until.replace(tzinfo=timezone.utc)
    if busy_until is not None and busy_until > now:
        raise MiraError("busy", language)
    until = now + timedelta(seconds=VOICE_LOCK_SECONDS)
    db.execute(
        update(MiraPreference).where(MiraPreference.user_id == user.id).values(busy_until=until),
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


@router.post("/voice", response_model=VoiceOut)
async def voice(
    sound: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(voice_user),
):
    language: Lang = load_status(db, user).language
    audio_bytes: bytes | None = None
    lock_until: datetime | None = None
    session_factory = sessionmaker(autoflush=False, bind=db.get_bind())
    user_id = user.id

    try:
        audio_bytes = await sound.read(MAX_AUDIO_BYTES + 1)
        if len(audio_bytes) > MAX_AUDIO_BYTES:
            return JSONResponse(
                status_code=422,
                content={"code": "too_long", "message": say_text("voice.too_long", language)},
            )
        if not audio_bytes:
            raise MiraError("bad_file", language)

        now = datetime.now(timezone.utc)
        lock_until = _acquire_voice_lock(db, user, now, language)
        held_ids = held_scheme_ids(db, user_id)
        funds = list(db.scalars(select(Scheme).where(Scheme.id.in_(held_ids)))) if held_ids else []
        people = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user_id)))
        db.expunge_all()  # the commit below would empty them, and the session is given back before the long wait
        db.commit()
        db.close()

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
        await sound.close()
        if lock_until is not None:
            _release_voice_lock(session_factory, user_id, lock_until)


@router.post("/speak")
async def speak(
    body: SpeakIn,
    db: Session = Depends(get_db),
    user: User = Depends(voice_user),
):
    language: Lang = load_status(db, user).language
    try:
        turn_uuid = UUID(body.turn_id)
    except ValueError:
        raise MiraError("not_found", language) from None

    turn = db.scalar(
        select(MiraTurn)
        .join(MiraThread, MiraTurn.thread_id == MiraThread.id)
        .where(
            MiraTurn.id == turn_uuid,
            MiraTurn.user_id == user.id,
            MiraThread.user_id == user.id,
            MiraThread.saved.is_(True),
        )
    )
    if turn is None:
        raise MiraError("not_found", language)

    turn_lang: Lang = turn.language if turn.language in ("en", "hi") else language
    text = speakable_text(turn.blocks or [], turn_lang)
    if not text:
        raise MiraError("not_found", language)

    db.close()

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
