"""API tests for `/mira/voice`, `/mira/speak`, and `voice_server.py`."""
import asyncio
import importlib.util
import io
import logging
import sys
import tempfile
import threading
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import httpx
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
    db_session.commit()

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
    monkeypatch.setattr(status_routes, "flag_enabled", lambda db, key, **kw: key == "mira")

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
    db.commit()
    res_user_busy = client.post("/mira/voice", files={"sound": ("voice.webm", b"audio", "audio/webm")})
    assert res_user_busy.status_code == 409
    assert res_user_busy.json()["code"] == "busy"

    # 2. Clear user lock; container 409 also surfaces as `busy`.
    db.query(MiraPreference).filter_by(user_id=user.id).update({"busy_until": None})
    db.commit()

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

    now = datetime.now(timezone.utc)
    saved_thread = MiraThread(user_id=user.id, saved=True, page_context={}, slots={})
    unsaved_thread = MiraThread(
        user_id=user.id,
        saved=False,
        expires_at=now + timedelta(hours=12),
        page_context={},
        slots={},
    )
    expired_thread = MiraThread(
        user_id=user.id,
        saved=False,
        expires_at=now - timedelta(minutes=1),
        page_context={},
        slots={},
    )
    other_thread = MiraThread(user_id=other.id, saved=True, page_context={}, slots={})
    db.add_all([saved_thread, unsaved_thread, expired_thread, other_thread])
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
    own_expired = MiraTurn(
        user_id=user.id,
        thread_id=expired_thread.id,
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
    db.add_all([own_saved, own_unsaved, own_expired, other_saved])
    db.commit()
    # The route gives its session back, so only the ids stay readable here.
    ids = {name: str(turn.id) for name, turn in (
        ('own_saved', own_saved), ('own_unsaved', own_unsaved), ('own_expired', own_expired), ('other_saved', other_saved))}

    spoken_calls = []

    async def fake_say(text, lang):
        spoken_calls.append((text, lang))
        return b"RIFFfakewav"

    monkeypatch.setattr(voice_api.voice_client, "say", fake_say)

    res_ok = client.post("/mira/speak", json={"turn_id": ids['own_saved']})
    assert res_ok.status_code == 200
    assert res_ok.headers["content-type"].startswith("audio/wav")
    assert res_ok.content == b"RIFFfakewav"
    assert spoken_calls == [("Total is 1,42,000 rupees", "en")]

    res_unsaved = client.post("/mira/speak", json={"turn_id": ids['own_unsaved']})
    assert res_unsaved.status_code == 200
    assert res_unsaved.content == b"RIFFfakewav"

    res_expired = client.post("/mira/speak", json={"turn_id": ids['own_expired']})
    assert res_expired.status_code == 404
    assert res_expired.json()["code"] == "not_found"

    res_other = client.post("/mira/speak", json={"turn_id": ids['other_saved']})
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


def test_2mb_upload_never_touches_tempfile(voice_user_client, monkeypatch):
    _, _, client = voice_user_client
    payload = b"a" * (2 * 1024 * 1024)

    def forbid_tempfile(*args, **kwargs):
        raise AssertionError("voice upload must stay in memory and never use tempfile")

    monkeypatch.setattr(tempfile, "TemporaryFile", forbid_tempfile)
    monkeypatch.setattr(tempfile, "SpooledTemporaryFile", forbid_tempfile)
    monkeypatch.setattr(tempfile, "NamedTemporaryFile", forbid_tempfile)
    monkeypatch.setattr(tempfile, "mkstemp", forbid_tempfile)

    async def fake_hear(audio_bytes):
        assert len(audio_bytes) == 2 * 1024 * 1024
        return {"hi": "", "en": "show portfolio", "seconds": 3.0}

    monkeypatch.setattr(voice_api.voice_client, "hear", fake_hear)

    res = client.post("/mira/voice", files={"sound": ("voice.webm", payload, "audio/webm")})
    assert res.status_code == 200
    assert res.json()["text"] == "show portfolio"


def test_content_length_above_limit_refused_before_reading(voice_user_client):
    _, _, client = voice_user_client
    res = client.post(
        "/mira/voice",
        content=b"tiny",
        headers={
            "Content-Type": "multipart/form-data; boundary=abc",
            "Content-Length": str(MAX_AUDIO_BYTES + 100000),
        },
    )
    assert res.status_code == 422
    assert res.json()["code"] == "too_long"


def test_voice_does_not_free_or_shorten_question_lock(voice_user_client):
    db, user, client = voice_user_client
    question_until = datetime.now(timezone.utc) + timedelta(seconds=60)
    db.add(MiraPreference(user_id=user.id, busy_until=question_until))
    db.commit()

    res = client.post("/mira/voice", files={"sound": ("voice.webm", b"audio", "audio/webm")})
    assert res.status_code == 409
    assert res.json()["code"] == "busy"

    db.expire_all()
    pref = db.get(MiraPreference, user.id)
    assert pref is not None and pref.busy_until is not None
    stored = pref.busy_until.replace(tzinfo=timezone.utc) if pref.busy_until.tzinfo is None else pref.busy_until
    assert stored == question_until.replace(tzinfo=timezone.utc)


def test_voice_server_concurrent_hear_gets_409_and_health_answers(monkeypatch):
    vs = _load_voice_server()
    started = threading.Event()
    release = threading.Event()

    monkeypatch.setattr(vs, "decode_audio_memory", lambda raw: (np.zeros(1600, dtype=np.float32), 0.1))
    monkeypatch.setattr(vs, "_transcribe_hi", lambda rec, samples: "")

    def slow_en(model, samples):
        started.set()
        release.wait(timeout=5)
        return "show portfolio"

    monkeypatch.setattr(vs, "_transcribe_en", slow_en)
    fake_models = SimpleNamespace(hi=object(), en=object(), speak=None)
    voice_app = vs.create_app(fake_models, load_on_start=False)

    async def run():
        transport = httpx.ASGITransport(app=voice_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as async_client:
            first_task = asyncio.create_task(async_client.post("/hear", content=b"audio-1"))
            while not started.is_set():
                await asyncio.sleep(0.01)
            health_res = await async_client.get("/health")
            second_res = await async_client.post("/hear", content=b"audio-2")
            release.set()
            first_res = await first_task
            return health_res, second_res, first_res

    health_res, second_res, first_res = asyncio.run(run())
    assert health_res.status_code == 200
    assert health_res.json()["ok"] is True
    assert second_res.status_code == 409
    assert second_res.json()["code"] == "busy"
    assert first_res.status_code == 200
    assert first_res.json()["en"] == "show portfolio"


def test_decode_stops_after_30_seconds(monkeypatch):
    vs = _load_voice_server()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * (8000 * 60))
    long_quiet_wav = buf.getvalue()

    frames_pulled = 0

    class FakeFrame:
        def __init__(self, arr):
            self._arr = arr

        def to_ndarray(self):
            return self._arr

    class FakeResampler:
        def __init__(self, **kwargs):
            pass

        def resample(self, frame):
            if frame is None:
                return []
            return [frame]

    class FakeContainer:
        def __init__(self, data):
            self.streams = [SimpleNamespace(type="audio")]
            self._data = data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def decode(self, stream):
            nonlocal frames_pulled
            with wave.open(io.BytesIO(self._data.getvalue()), "rb") as wf:
                chunk_frames = wf.getframerate()
                while True:
                    raw = wf.readframes(chunk_frames)
                    if not raw:
                        break
                    frames_pulled += 1
                    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    # Upsample 8 kHz -> 16 kHz (2x) so each 1s frame yields 16000 samples.
                    yield FakeFrame(np.repeat(samples, 2))

    fake_av = SimpleNamespace(
        open=lambda b, mode="r": FakeContainer(b),
        audio=SimpleNamespace(resampler=SimpleNamespace(AudioResampler=FakeResampler)),
    )
    monkeypatch.setitem(sys.modules, "av", fake_av)

    samples, seconds = vs.decode_audio_memory(long_quiet_wav)
    assert seconds > 30.0
    assert len(samples) > 30 * 16000
    assert frames_pulled == 31


def test_supertonic_requires_sid_and_uses_generation_config(tmp_path, monkeypatch):
    vs = _load_voice_server()
    for name in (
        "duration_predictor.int8.onnx",
        "text_encoder.int8.onnx",
        "vector_estimator.int8.onnx",
        "vocoder.int8.onnx",
        "tts.json",
        "unicode_indexer.bin",
        "voice.bin",
    ):
        (tmp_path / name).write_bytes(b"stub")

    captured = {}

    class FakeGenConfig:
        def __init__(self):
            self.sid = 0
            self.num_steps = 0
            self.speed = 0.0
            self.extra = {}

    class FakeTts:
        def __init__(self, config):
            captured["config"] = config

        def generate(self, text, gen_config):
            captured["text"] = text
            captured["gen_config"] = gen_config
            return SimpleNamespace(samples=np.zeros(441, dtype=np.float32), sample_rate=44100)

    fake_sherpa = SimpleNamespace(
        OfflineTtsSupertonicModelConfig=lambda **kw: SimpleNamespace(**kw),
        OfflineTtsModelConfig=lambda **kw: SimpleNamespace(**kw),
        OfflineTtsConfig=lambda **kw: SimpleNamespace(**kw),
        OfflineTts=FakeTts,
        GenerationConfig=FakeGenConfig,
    )
    monkeypatch.setitem(sys.modules, "sherpa_onnx", fake_sherpa)

    tts = vs._load_speak_model(tmp_path)
    assert tts is not None
    assert captured["config"].model.num_threads == 2
    assert captured["config"].model.provider == "cpu"
    assert captured["config"].model.supertonic.voice_style == str(tmp_path / "voice.bin")

    fake_models = SimpleNamespace(hi=None, en=None, speak=tts)
    client = TestClient(vs.create_app(fake_models, load_on_start=False))

    monkeypatch.delenv("MIRA_SPEAK_SID", raising=False)
    assert client.get("/health").json() == {"ok": False, "hi": False, "en": False, "speak": False}
    assert client.post("/say", json={"text": "नमस्ते", "language": "hi"}).status_code == 503

    monkeypatch.setenv("MIRA_SPEAK_SID", "2")
    assert client.get("/health").json() == {"ok": True, "hi": False, "en": False, "speak": True}
    res = client.post("/say", json={"text": "नमस्ते", "language": "hi"})
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("audio/wav")
    assert captured["gen_config"].sid == 2
    assert captured["gen_config"].num_steps == 8
    assert captured["gen_config"].speed == 1.0
    assert captured["gen_config"].extra == {"lang": "hi"}
