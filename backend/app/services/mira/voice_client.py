"""HTTP client and speakable-text formatter for the internal `mira-voice` container."""
from __future__ import annotations

import asyncio
import re
from collections.abc import Sequence
from typing import Any

import httpx

from app.config import settings
from app.services.admin.degraded import record_degraded
from app.services.mira.heard import truncate_at_word
from app.services.mira.schemas import Lang

MAX_AUDIO_BYTES = 4 * 1024 * 1024
MAX_AUDIO_SECONDS = 30.0
MAX_SPEAK_CHARS = 600
MAX_SPEAK_ROWS = 5
VOICE_TIMEOUT_SECONDS = 20.0

_RUPEE_RE = re.compile(
    r"₹\s*(\d[\d,]*(?:\.\d+)?)(?<!,)(?:\s*(lakhs?|crores?|लाख(?:ों)?|करोड़(?:ों)?)(?![\w\u0900-\u0963]))?",
    re.IGNORECASE,
)
_PCT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")


class VoiceUnavailableError(Exception):
    pass


class VoiceBusyError(Exception):
    pass


class VoiceTooLongError(Exception):
    pass


class VoiceBadFileError(Exception):
    pass


def _base_url(base_url: str | None) -> str:
    return (base_url or settings.mira_voice_url).rstrip("/")


def _record_unavailable(detail: str) -> None:
    # Never include user text, names, or audio details in degraded records.
    record_degraded("mira", "voice_unavailable", "mira-voice", detail)


def _figures_to_words(text: str, language: Lang) -> str:
    rupee_word = "रुपये" if language == "hi" else "rupees"
    minus_word = "माइनस " if language == "hi" else "minus "
    pct_word = " प्रतिशत" if language == "hi" else " percent"
    unit_map_hi = {"lakh": "लाख", "lakhs": "लाख", "crore": "करोड़", "crores": "करोड़", "लाखों": "लाख", "करोड़ों": "करोड़"}

    def _replace_rupee(match: re.Match[str]) -> str:
        num = match.group(1)
        unit = match.group(2)
        if not unit:
            return f"{num} {rupee_word}"
        spoken_unit = unit_map_hi.get(unit.lower(), unit) if language == "hi" else unit.lower()
        return f"{num} {spoken_unit} {rupee_word}"

    out = text.replace("−", minus_word)
    out = _RUPEE_RE.sub(_replace_rupee, out)
    out = _PCT_RE.sub(lambda m: f"{m.group(1)}{pct_word}", out)
    return " ".join(out.split())


def speakable_text(blocks: Sequence[dict[str, Any]], language: Lang) -> str:
    """Turn a saved turn's blocks into at most 600 characters of speakable words, capping tables at 5 rows."""
    parts: list[str] = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "rows" and isinstance(block.get("rows"), list):
            rows = block["rows"][:MAX_SPEAK_ROWS]
            row_parts: list[str] = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                label = str(row.get("label") or "").strip()
                value = str(row.get("value") or "").strip()
                if label and value:
                    row_parts.append(f"{label}: {value}")
                elif label or value:
                    row_parts.append(label or value)
            if row_parts:
                parts.append(". ".join(row_parts))
                continue
        plain = str(block.get("plain") or "").strip()
        if plain:
            parts.append(plain)

    joined = ". ".join(parts)
    spoken = _figures_to_words(joined, language)
    return truncate_at_word(spoken, MAX_SPEAK_CHARS)


async def hear(
    audio_bytes: bytes,
    *,
    base_url: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Send raw audio bytes to `mira-voice` `/hear` (20s timeout, no retry)."""
    url = f"{_base_url(base_url)}/hear"
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=VOICE_TIMEOUT_SECONDS)
    try:
        try:
            response = await http.post(url, content=audio_bytes)
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            await asyncio.to_thread(_record_unavailable, f"hear:{type(exc).__name__}")
            raise VoiceUnavailableError() from exc
    finally:
        if owns_client:
            await http.aclose()

    if response.status_code == 409:
        raise VoiceBusyError()
    if response.status_code == 422:
        code = ""
        try:
            code = str(response.json().get("code") or "")
        except Exception:  # noqa: BLE001
            code = ""
        if code == "too_long":
            raise VoiceTooLongError()
        raise VoiceBadFileError()
    if response.status_code >= 500:
        await asyncio.to_thread(_record_unavailable, f"hear:status_{response.status_code}")
        raise VoiceUnavailableError()
    if response.status_code != 200:
        raise VoiceBadFileError()

    payload = response.json()
    seconds = float(payload.get("seconds", 0.0) or 0.0)
    if seconds > MAX_AUDIO_SECONDS:
        raise VoiceTooLongError()
    return {
        "hi": str(payload.get("hi", "") or ""),
        "en": str(payload.get("en", "") or ""),
        "seconds": seconds,
    }


async def say(
    text: str,
    language: Lang,
    *,
    base_url: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> bytes:
    """Request WAV speech from `mira-voice` `/say` (20s timeout, no retry)."""
    url = f"{_base_url(base_url)}/say"
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=VOICE_TIMEOUT_SECONDS)
    try:
        try:
            response = await http.post(url, json={"text": text, "language": language})
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            await asyncio.to_thread(_record_unavailable, f"say:{type(exc).__name__}")
            raise VoiceUnavailableError() from exc
    finally:
        if owns_client:
            await http.aclose()

    if response.status_code == 409:
        raise VoiceBusyError()
    if response.status_code >= 500:
        await asyncio.to_thread(_record_unavailable, f"say:status_{response.status_code}")
        raise VoiceUnavailableError()
    if response.status_code != 200:
        raise VoiceUnavailableError()
    return response.content
