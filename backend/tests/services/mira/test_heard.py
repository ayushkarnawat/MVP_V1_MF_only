"""Tests for pure transcript selection and cleanup in `app.services.mira.heard`."""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.mira.heard import MAX_HEARD_CHARS, best_of


def _family():
    funds = [
        SimpleNamespace(id=uuid4(), name="Dawn Equity Direct Growth", amc_name="Dawn Mutual Fund"),
        SimpleNamespace(id=uuid4(), name="River Debt Regular Growth", amc_name="River Mutual Fund"),
    ]
    people = [
        SimpleNamespace(id=uuid4(), name="Asha", relationship="self"),
        SimpleNamespace(id=uuid4(), name="Rohan", relationship="spouse"),
    ]
    return funds, people


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("what is my sipe amount", "what is my SIP amount"),
        ("show S I P for Asha", "show SIP for Asha"),
        ("मेरा एसआईपी कितना है", "मेरा SIP कितना है"),
    ],
)
def test_sip_misheard(raw, expected):
    result = best_of({"en": raw, "hi": ""}, funds=[], people=[], menu_language="en")
    assert result.text == expected


def test_choice_by_family_names():
    funds, people = _family()
    result = best_of(
        {
            "hi": "आशा का डॉन इक्विटी फंड दिखाओ",
            "en": "show Asha Dawn Equity Direct Growth ₹1 lakh",
        },
        funds=funds,
        people=people,
        menu_language="hi",
    )
    assert result.language == "en"
    assert "Asha" in result.text
    assert any(c.kind == "person" and c.label == "Asha" for c in result.chips)
    assert any(c.kind == "fund" and c.label == "Dawn Equity Direct Growth" for c in result.chips)


def test_empty_text_never_wins_over_non_empty():
    funds, people = _family()
    result = best_of({"hi": "", "en": "hello"}, funds=funds, people=people, menu_language="hi")
    assert result.language == "en"
    assert result.text == "hello"


def test_menu_language_wins_tie():
    funds, people = _family()
    result = best_of(
        {"hi": "मेरा पोर्टफोलियो दिखाओ", "en": "show my portfolio"},
        funds=funds,
        people=people,
        menu_language="hi",
    )
    assert result.language == "hi"


def test_long_transcript_is_cut_at_word_500():
    words = ["portfolio"] * 80
    long_text = " ".join(words)
    assert len(long_text) > MAX_HEARD_CHARS
    result = best_of({"en": long_text, "hi": ""}, funds=[], people=[], menu_language="en")
    assert len(result.text) <= MAX_HEARD_CHARS
    assert all(tok == "portfolio" for tok in result.text.split())


def test_misheard_name_becomes_chip_with_options_never_replaced():
    funds, people = _family()
    result = best_of(
        {"en": "show Rohann portfolio", "hi": ""},
        funds=funds,
        people=people,
        menu_language="en",
    )
    assert "Rohann" in result.text
    person_chips = [c for c in result.chips if c.kind == "person"]
    assert len(person_chips) == 1
    assert person_chips[0].options is not None
    assert any(opt.label == "Rohan" for opt in person_chips[0].options)


@pytest.mark.parametrize(
    "utterance",
    [
        "I am asking about an SIP",
        "how is my fund doing",
        "मेरा कितना फंड है",
    ],
)
def test_common_words_never_invent_chips(utterance):
    funds, people = _family()
    result = best_of({"en": utterance, "hi": ""}, funds=funds, people=people, menu_language="en")
    assert result.chips == ()


def test_short_name_not_matched_one_letter_off():
    funds, people = _family()
    result = best_of({"en": "show Ashaa portfolio", "hi": ""}, funds=funds, people=people, menu_language="en")
    assert [c for c in result.chips if c.kind == "person"] == []


def test_fund_needs_house_or_two_words():
    funds, people = _family()
    one_word = best_of({"en": "how is equity doing", "hi": ""}, funds=funds, people=people, menu_language="en")
    assert [c for c in one_word.chips if c.kind == "fund"] == []

    two_words = best_of({"en": "show Dawn Equity", "hi": ""}, funds=funds, people=people, menu_language="en")
    assert any(c.kind == "fund" and c.label == "Dawn Equity Direct Growth" for c in two_words.chips)

    house = best_of({"en": "show River", "hi": ""}, funds=funds, people=people, menu_language="en")
    assert any(c.kind == "fund" and c.label == "River Debt Regular Growth" for c in house.chips)


@pytest.mark.parametrize(
    "text,language",
    [
        ("मेरा रिटर्न क्या है", "hi"),
        ("how many funds do I hold", "en"),
        ("money in my bank", "en"),
        ("my life insurance", "en"),
        ("how are my large cap funds doing", "en"),
    ],
)
def test_everyday_words_make_no_chip(text, language):
    funds = [
        SimpleNamespace(id=uuid4(), name="Bank of India Large Cap Fund", amc_name="Bank of India Mutual Fund"),
        SimpleNamespace(id=uuid4(), name="Aditya Birla Sun Life Large Cap Fund", amc_name="Aditya Birla Sun Life Mutual Fund"),
    ]
    people = [SimpleNamespace(id=uuid4(), name=name, relationship="spouse") for name in ("राम", "Manya", "Monet")]
    result = best_of({"en": "", "hi": "", language: text}, funds=funds, people=people, menu_language="en")
    assert not [c for c in result.chips if c.kind in ("person", "fund")]


def test_a_house_made_of_everyday_words_is_still_found():
    funds = [SimpleNamespace(id=uuid4(), name="Bank of India Large Cap Fund", amc_name="Bank of India Mutual Fund")]
    result = best_of({"en": "show my bank of india fund", "hi": ""}, funds=funds, people=[], menu_language="en")
    assert [c.label for c in result.chips if c.kind == "fund"] == ["Bank of India Large Cap Fund"]
