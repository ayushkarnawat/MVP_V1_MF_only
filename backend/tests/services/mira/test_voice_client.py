"""Unit tests for `app.services.mira.voice_client`."""
import asyncio

import httpx
import pytest

from app.services.mira import voice_client
from app.services.mira.voice_client import (
    MAX_SPEAK_CHARS,
    VoiceUnavailableError,
    speakable_text,
)


def test_container_down_says_type_instead_and_records_degraded(monkeypatch):
    recorded = []

    def fake_degraded(feature, kind, scope_key="", detail=""):
        recorded.append((feature, kind, scope_key, detail))

    monkeypatch.setattr(voice_client, "record_degraded", fake_degraded)

    def failing_handler(request):
        raise httpx.ConnectError("connection refused", request=request)

    transport = httpx.MockTransport(failing_handler)

    async def run():
        async with httpx.AsyncClient(transport=transport) as client:
            await voice_client.hear(b"fake-webm", base_url="http://mira-voice:8010", client=client)

    with pytest.raises(VoiceUnavailableError):
        asyncio.run(run())

    assert len(recorded) == 1
    feature, kind, scope_key, detail = recorded[0]
    assert (feature, kind, scope_key) == ("mira", "voice_unavailable", "mira-voice")
    assert "fake-webm" not in detail


def test_speakable_text_caps_rows_and_chars_and_speaks_figures():
    rows = [{"label": f"Fund {i}", "value": f"₹{i},000"} for i in range(1, 9)]
    blocks = [
        {"type": "figure", "plain": "Total is ₹1,42,000, up 14.2%, change −₹500"},
        {"type": "rows", "plain": "table", "rows": rows},
        {"type": "sentence", "plain": "word " * 200},
    ]
    spoken = speakable_text(blocks, "en")
    assert "1,42,000 rupees" in spoken
    assert "14.2 percent" in spoken
    assert "minus 500 rupees" in spoken
    assert "Fund 5" in spoken
    assert "Fund 6" not in spoken
    assert len(spoken) <= MAX_SPEAK_CHARS


def test_speakable_text_lakh_and_crore_en_and_hi():
    en_spoken = speakable_text(
        [{"type": "figure", "plain": "Total is ₹1.42 lakh and ₹2 crore"}],
        "en",
    )
    assert en_spoken == "Total is 1.42 lakh rupees and 2 crore rupees"

    hi_spoken = speakable_text(
        [{"type": "figure", "plain": "कुल ₹1.42 लाख और ₹2 करोड़"}],
        "hi",
    )
    assert hi_spoken == "कुल 1.42 लाख रुपये और 2 करोड़ रुपये"


def test_hindi_plural_amount_is_one_word():
    from app.services.mira.voice_client import _figures_to_words
    assert _figures_to_words("₹2 लाखों का", "hi") == "2 लाख रुपये का"
