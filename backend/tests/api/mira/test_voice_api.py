"""API tests for `/mira/voice`, `/mira/speak`, and `voice_server.py`."""
import importlib.util
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api.mira import voice as voice_api
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.mira import MiraPreference, MiraThread, MiraTurn
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_data_user
from app.services.mira import voice_client
from app.services.mira.voice_client import MAX_AUDIO_BYTES, VoiceBusyError, VoiceUnavailableError

VOICE_SERVER_PATH = Path(__file__).resolve().parents[4] / "deploy" / "leapswitch" / "mira" / "voice_server.py"


def _load_voice_server():
    spec = importlib.util.spec_from_file_location("mira_voice_server", VOICE_SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def voice_user_client(db_session, monkeypatch):
    import app.api.mira.status as status_routes

    user = User(phone_number="+919000000110", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    db_session.add(HouseholdMember(user_id=user.id, name="Asha", relationship="self", created_at=datetime.now(timezone.utc)))
    db_session.add(HouseholdMember(user_id=user.id, name="Rohan", relationship="spouse", created_at=datetime.now(timezone.utc)))
    db_session.flush()

    real_status = status_routes.load_status

    def fake_status(db, owner):
        base = real_status(db, owner)
        return base.model_copy(
            update={
                "enabled": True,
                "voice": True,
                "consent": {**base.consent, "mira": "2026-12-29", "mira_voice": "2026-12-29"},
            }
        )

    monkeypatch.setattr(status_routes, "load_status", fake_status)
    monkeypatch.setattr(voice_api, "load_status", fake_status)
    monkeypatch.setattr(
        voice_api,
        "flag_enabled",
        lambda db, key, **kw: True if key in ("mira", "mira_voice") else False,
    )

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    try:
        yield db_session, user, TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_voice_needs_its_consent(db_session, monkeypatch):
    import app.api.mira.status as status_routes

    user = User(phone_number="+919000000111", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()

    real_status = status_routes.load_status
    monkeypatch.setattr(
        voice_api,
        "load_status",
        lambda db, owner: real_status(db, owner).model_copy(
            update={
                "enabled": True,
                "consent": {**real_status(db, owner).consent, "mira": "2026-12-29", "mira_voice": None},
            }
        ),
    )
    monkeypatch.setattr(voice_api, "flag_enabled", lambda db, key, **kw: True)

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        client = TestClient(app)
        res_voice = client.post("/mira/voice", files={"sound": ("voice.webm", b"audio", "audio/webm")})
        assert res_voice.status_code == 403
        assert res_voice.json()["code"] == "consent_needed"

        res_speak = client.post("/mira/speak", json={"turn_id": str(uuid4())})
        assert res_speak.status_code == 403
        assert res_speak.json()["code"] == "consent_needed"
    finally:
        app.dependency_overrides.clear()


def test_heard_text_is_shown_and_not_sent(voice_user_client, monkeypatch):
    db, user, client = voice_user_client

    async def fake_hear(audio_bytes):
        assert audio_bytes == b"fake-webm-bytes"
        return {"hi": "मेरा पोर्टफोलियो", "en": "show Asha SIP", "seconds": 2.4}

    monkeypatch.setattr(voice_api.voice_client, "hear", fake_hear)

    res = client.post("/mira/voice", files={"sound": ("voice.webm", b"fake-webm-bytes", "audio/webm")})
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"text", "language", "chips"}
    assert body["text"] == "show Asha SIP"
    assert body["language"] == "en"
    assert any(c["kind"] == "person" and c["label"] == "Asha" for c in body["chips"])
    assert db.query(MiraTurn).filter_by(user_id=user.id).count() == 0
    assert db.query(MiraThread).filter_by(user_id=user.id).count() == 0


def test_31_seconds_is_too_long(voice_user_client, monkeypatch):
    _, _, client = voice_user_client

    # 1. Upload over 4 MB is rejected before calling the container.
    oversized = b"x" * (MAX_AUDIO_BYTES + 1)
    res_big = client.post("/mira/voice", files={"sound": ("voice.webm", oversized, "audio/webm")})
    assert res_big.status_code == 422
    assert res_big.json()["code"] == "too_long"
    assert "30 seconds" in res_big.json()["message"]

    # 2. Voice server rejects decoded audio over 30 seconds.
    vs = _load_voice_server()
    monkeypatch.setattr(vs, "decode_audio_memory", lambda raw: (np.zeros(31 * 16000, dtype=np.float32), 31.0))
    fake_models = SimpleNamespace(hi=object(), en=object(), speak=None)
    voice_client_app = TestClient(vs.create_app(fake_models, load_on_start=False))
    res_31s = voice_client_app.post("/hear", content=b"valid-container-bytes")
    assert res_31s.status_code == 422
    assert res_31s.json()["code"] == "too_long"


def test_second_recording_waits_or_is_busy(voice_user_client, monkeypatch):
    db, user, client = voice_user_client

    # 1. Per-person DB lock blocks a second concurrent recording.
    db.add(MiraPreference(user_id=user.id, busy_until=datetime.now(timezone.utc) + timedelta(seconds=20)))
    db.flush()
    res_user_busy = client.post("/mira/voice", files={"sound": ("voice.webm", b"audio", "audio/webm")})
    assert res_user_busy.status_code == 409
    assert res_user_busy.json()["code"] == "busy"

    # 2. Clear user lock; container 409 also surfaces as `busy`.
    db.query(MiraPreference).filter_by(user_id=user.id).update({"busy_until": None})
    db.flush()

    async def fake_busy(_audio_bytes):
        raise VoiceBusyError()

    monkeypatch.setattr(voice_api.voice_client, "hear", fake_busy)
    res_container_busy = client.post("/mira/voice", files={"sound": ("voice.webm", b"audio", "audio/webm")})
    assert res_container_busy.status_code == 409
    assert res_container_busy.json()["code"] == "busy"


def test_container_down_says_type_instead_and_records_degraded(voice_user_client, monkeypatch):
    _, _, client = voice_user_client
    recorded = []
    monkeypatch.setattr(
        voice_client,
        "record_degraded",
        lambda feature, kind, scope_key="", detail="": recorded.append((feature, kind, scope_key, detail)),
    )

    async def fake_down(_audio_bytes):
        voice_client._record_unavailable("hear:ConnectError")
        raise VoiceUnavailableError()

    monkeypatch.setattr(voice_api.voice_client, "hear", fake_down)
    res = client.post("/mira/voice", files={"sound": ("voice.webm", b"audio", "audio/webm")})
    assert res.status_code == 503
    assert res.json()["code"] == "failed"
    assert "type instead" in res.json()["message"]
    assert recorded == [("mira", "voice_unavailable", "mira-voice", "hear:ConnectError")]


def test_speak_only_own_saved_turn(voice_user_client, monkeypatch):
    db, user, client = voice_user_client
    other = User(phone_number="+919000000112", created_at=datetime.now(timezone.utc))
    db.add(other)
    db.flush()

    saved_thread = MiraThread(user_id=user.id, saved=True, page_context={}, slots={})
    unsaved_thread = MiraThread(user_id=user.id, saved=False, page_context={}, slots={})
    other_thread = MiraThread(user_id=other.id, saved=True, page_context={}, slots={})
    db.add_all([saved_thread, unsaved_thread, other_thread])
    db.flush()

    blocks = [{"type": "figure", "plain": "Total is ₹1,42,000"}]
    own_saved = MiraTurn(
        user_id=user.id,
        thread_id=saved_thread.id,
        question_encrypted="enc",
        language="en",
        route_step="pattern",
        blocks=blocks,
    )
    own_unsaved = MiraTurn(
        user_id=user.id,
        thread_id=unsaved_thread.id,
        question_encrypted="enc",
        language="en",
        route_step="pattern",
        blocks=blocks,
    )
    other_saved = MiraTurn(
        user_id=other.id,
        thread_id=other_thread.id,
        question_encrypted="enc",
        language="en",
        route_step="pattern",
        blocks=blocks,
    )
    db.add_all([own_saved, own_unsaved, other_saved])
    db.flush()

    spoken_calls = []

    async def fake_say(text, lang):
        spoken_calls.append((text, lang))
        return b"RIFFfakewav"

    monkeypatch.setattr(voice_api.voice_client, "say", fake_say)

    res_ok = client.post("/mira/speak", json={"turn_id": str(own_saved.id)})
    assert res_ok.status_code == 200
    assert res_ok.headers["content-type"].startswith("audio/wav")
    assert res_ok.content == b"RIFFfakewav"
    assert spoken_calls == [("Total is 1,42,000 rupees", "en")]

    res_unsaved = client.post("/mira/speak", json={"turn_id": str(own_unsaved.id)})
    assert res_unsaved.status_code == 404
    assert res_unsaved.json()["code"] == "not_found"

    res_other = client.post("/mira/speak", json={"turn_id": str(other_saved.id)})
    assert res_other.status_code == 404
    assert res_other.json()["code"] == "not_found"


def test_sound_is_never_written_to_disk_or_log(tmp_path, monkeypatch, caplog):
    vs = _load_voice_server()
    secret_phrase = "Asha secret folio 123456"

    monkeypatch.setattr(vs, "decode_audio_memory", lambda raw: (np.zeros(1600, dtype=np.float32), 0.1))
    monkeypatch.setattr(vs, "_transcribe_hi", lambda rec, samples: "")
    monkeypatch.setattr(vs, "_transcribe_en", lambda model, samples: secret_phrase)

    def forbid_open(*args, **kwargs):
        raise AssertionError("voice_server must never open files on disk")

    monkeypatch.setattr("builtins.open", forbid_open)

    fake_models = SimpleNamespace(hi=object(), en=object(), speak=None)
    client = TestClient(vs.create_app(fake_models, load_on_start=False))
    with caplog.at_level(logging.DEBUG):
        res = client.post("/hear", content=b"WEBM_SECRET_AUDIO_BYTES")

    assert res.status_code == 200
    assert res.json()["en"] == secret_phrase
    assert list(tmp_path.iterdir()) == []
    assert secret_phrase not in caplog.text
    assert "WEBM_SECRET_AUDIO_BYTES" not in caplog.text


def test_voice_server_health_and_missing_models():
    vs = _load_voice_server()
    empty_models = vs.VoiceModels(root=Path("/nonexistent/mira-models"))
    empty_models.load()
    client = TestClient(vs.create_app(empty_models, load_on_start=False))

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"ok": False, "hi": False, "en": False, "speak": False}

    assert client.post("/hear", content=b"audio").status_code == 503
    assert client.post("/say", json={"text": "hello", "language": "en"}).status_code == 503
