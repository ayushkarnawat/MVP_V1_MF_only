"""Standalone Mira voice server (IndicConformer + Hindi2Hinglish-Swift + Supertonic 3).

Runs in an isolated internal-only container with no internet access and no imports from `app`.
Audio is decoded from memory with PyAV and never written to disk or logged.
"""
from __future__ import annotations

import asyncio
import io
import logging
import os
import threading
import wave
from pathlib import Path
from typing import Any, Literal

import numpy as np
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

os.environ.setdefault("HF_HUB_OFFLINE", "1")

logger = logging.getLogger("mira_voice")

MAX_AUDIO_BYTES = 4 * 1024 * 1024
MAX_AUDIO_SECONDS = 30.0
SAMPLE_RATE = 16000

_busy_lock = threading.Lock()


class SayRequest(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    language: Literal["en", "hi"] = "en"


def _models_root() -> Path:
    return Path(os.environ.get("MIRA_MODELS_DIR", "/models"))


def _first_existing(directory: Path, names: tuple[str, ...]) -> Path | None:
    for name in names:
        candidate = directory / name
        if candidate.is_file():
            return candidate
    return None


def _load_hi_model(model_dir: Path) -> Any | None:
    if not model_dir.is_dir():
        return None
    model_file = _first_existing(model_dir, ("model.int8.onnx", "model.onnx"))
    tokens_file = _first_existing(model_dir, ("tokens.txt",))
    if model_file is None or tokens_file is None:
        return None
    import sherpa_onnx

    return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
        model=str(model_file),
        tokens=str(tokens_file),
        num_threads=2,
        sample_rate=SAMPLE_RATE,
        feature_dim=80,
        decoding_method="greedy_search",
    )


def _load_en_model(model_dir: Path) -> Any | None:
    if not model_dir.is_dir() or not any(model_dir.iterdir()):
        return None
    from faster_whisper import WhisperModel

    return WhisperModel(str(model_dir), device="cpu", compute_type="int8", local_files_only=True)


_SUPERTONIC_FILES: tuple[str, ...] = (
    "duration_predictor.int8.onnx",
    "text_encoder.int8.onnx",
    "vector_estimator.int8.onnx",
    "vocoder.int8.onnx",
    "tts.json",
    "unicode_indexer.bin",
    "voice.bin",
)


def _speak_sid() -> int | None:
    raw = os.environ.get("MIRA_SPEAK_SID", "").strip()
    if not raw:
        return None
    try:
        sid = int(raw)
    except ValueError:
        return None
    return sid if 0 <= sid <= 9 else None


def _load_speak_model(model_dir: Path) -> Any | None:
    if not model_dir.is_dir():
        return None
    if any(not (model_dir / name).is_file() for name in _SUPERTONIC_FILES):
        return None
    import sherpa_onnx

    supertonic = sherpa_onnx.OfflineTtsSupertonicModelConfig(
        duration_predictor=str(model_dir / "duration_predictor.int8.onnx"),
        text_encoder=str(model_dir / "text_encoder.int8.onnx"),
        vector_estimator=str(model_dir / "vector_estimator.int8.onnx"),
        vocoder=str(model_dir / "vocoder.int8.onnx"),
        tts_json=str(model_dir / "tts.json"),
        unicode_indexer=str(model_dir / "unicode_indexer.bin"),
        voice_style=str(model_dir / "voice.bin"),
    )
    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            supertonic=supertonic,
            num_threads=2,
            provider="cpu",
        )
    )
    return sherpa_onnx.OfflineTts(config)


class VoiceModels:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or _models_root()
        self.hi: Any | None = None
        self.en: Any | None = None
        self.speak: Any | None = None

    def load(self) -> None:
        for attr, sub, loader in (
            ("hi", "hi", _load_hi_model),
            ("en", "en", _load_en_model),
            ("speak", "speak", _load_speak_model),
        ):
            try:
                setattr(self, attr, loader(self.root / sub))
            except Exception as exc:  # noqa: BLE001 - missing/corrupt model must not crash startup
                logger.warning("VOICE_MODEL_LOAD_FAILED part=%s error=%s", sub, type(exc).__name__)
                setattr(self, attr, None)


models = VoiceModels()


def decode_audio_memory(raw_bytes: bytes) -> tuple[np.ndarray, float]:
    """Decode WebM/Ogg Opus or MP4 AAC from memory into 16 kHz mono float32 PCM, stopping after 30 s."""
    import av

    buf = io.BytesIO(raw_bytes)
    chunks: list[np.ndarray] = []
    max_samples = int(MAX_AUDIO_SECONDS * SAMPLE_RATE)
    total_samples = 0
    over_limit = False

    with av.open(buf, mode="r") as container:
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            raise ValueError("no_audio_stream")
        stream = audio_streams[0]
        resampler = av.audio.resampler.AudioResampler(format="flt", layout="mono", rate=SAMPLE_RATE)
        for frame in container.decode(stream):
            for resampled in resampler.resample(frame):
                flat = resampled.to_ndarray().reshape(-1)
                chunks.append(flat)
                total_samples += len(flat)
                if total_samples > max_samples:
                    over_limit = True
                    break
            if over_limit:
                break
        if not over_limit:
            for resampled in resampler.resample(None):
                flat = resampled.to_ndarray().reshape(-1)
                chunks.append(flat)
                total_samples += len(flat)
                if total_samples > max_samples:
                    break

    if not chunks:
        return np.zeros(0, dtype=np.float32), 0.0
    samples = np.concatenate(chunks).astype(np.float32, copy=False)
    return samples, total_samples / float(SAMPLE_RATE)


def _transcribe_hi(recognizer: Any, samples: np.ndarray) -> str:
    stream = recognizer.create_stream()
    stream.accept_waveform(SAMPLE_RATE, samples)
    recognizer.decode_stream(stream)
    return str(getattr(stream.result, "text", "") or "").strip()


def _transcribe_en(model: Any, samples: np.ndarray) -> str:
    segments, _ = model.transcribe(samples)
    return " ".join(str(seg.text).strip() for seg in segments if str(seg.text).strip()).strip()


def _pcm_to_wav_bytes(samples: np.ndarray, sample_rate: int) -> bytes:
    clipped = np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    return buf.getvalue()


def _synthesize_wav(tts: Any, text: str, language: Literal["en", "hi"], sid: int) -> bytes:
    import sherpa_onnx

    g = sherpa_onnx.GenerationConfig()
    g.sid = sid
    g.num_steps = 8
    g.speed = 1.0
    g.extra = {"lang": "hi" if language == "hi" else "en"}
    audio = tts.generate(text, g)
    return _pcm_to_wav_bytes(np.asarray(audio.samples, dtype=np.float32), int(audio.sample_rate))


async def _read_bounded_body(request: Request, limit: int) -> bytes | None:
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def create_app(voice_models: VoiceModels | None = None, *, load_on_start: bool = True) -> FastAPI:
    active_models = voice_models or models
    voice_app = FastAPI(title="Mira Voice Service")

    @voice_app.on_event("startup")
    def _startup() -> None:
        if load_on_start:
            active_models.load()

    @voice_app.get("/health")
    async def health() -> dict[str, bool]:
        hi_ok = active_models.hi is not None
        en_ok = active_models.en is not None
        speak_ok = active_models.speak is not None and _speak_sid() is not None
        return {"ok": hi_ok or en_ok or speak_ok, "hi": hi_ok, "en": en_ok, "speak": speak_ok}

    @voice_app.post("/hear")
    async def hear(request: Request) -> Response:
        raw = await _read_bounded_body(request, MAX_AUDIO_BYTES)
        if raw is None:
            return JSONResponse(status_code=422, content={"code": "too_long"})
        if not raw:
            return JSONResponse(status_code=422, content={"code": "bad_file"})
        if active_models.hi is None and active_models.en is None:
            return JSONResponse(status_code=503, content={"code": "unavailable"})
        if not _busy_lock.acquire(blocking=False):
            return JSONResponse(status_code=409, content={"code": "busy"})
        try:
            def _work() -> tuple[int, dict[str, Any]]:
                try:
                    samples, seconds = decode_audio_memory(raw)
                except Exception:  # noqa: BLE001 - corrupt/unsupported audio returns bad_file without logging payload
                    return 422, {"code": "bad_file"}
                if seconds > MAX_AUDIO_SECONDS:
                    return 422, {"code": "too_long"}
                hi_text = _transcribe_hi(active_models.hi, samples) if active_models.hi is not None else ""
                en_text = _transcribe_en(active_models.en, samples) if active_models.en is not None else ""
                return 200, {"hi": hi_text, "en": en_text, "seconds": round(seconds, 3)}

            status_code, payload = await asyncio.to_thread(_work)
            return JSONResponse(status_code=status_code, content=payload)
        finally:
            _busy_lock.release()

    @voice_app.post("/say")
    async def say(body: SayRequest) -> Response:
        sid = _speak_sid()
        if active_models.speak is None or sid is None:
            return JSONResponse(status_code=503, content={"code": "unavailable"})
        if not _busy_lock.acquire(blocking=False):
            return JSONResponse(status_code=409, content={"code": "busy"})
        try:
            wav_bytes = await asyncio.to_thread(_synthesize_wav, active_models.speak, body.text, body.language, sid)
            return Response(content=wav_bytes, media_type="audio/wav")
        finally:
            _busy_lock.release()

    return voice_app


app = create_app()
