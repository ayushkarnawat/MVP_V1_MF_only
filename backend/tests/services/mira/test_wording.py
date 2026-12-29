"""The approved sentences keep their own rules, whoever edits them."""
import re
import runpy
from pathlib import Path
from string import Formatter

import pytest

FOLDER = Path(__file__).parents[3] / "app/services/mira/templates"
SHEETS = {p.stem: runpy.run_path(str(p)) for p in sorted(FOLDER.glob("*.py")) if p.stem != "__init__"}
ROWS = [(f"{name}:{key}", text) for name, sheet in SHEETS.items() for key, text in sheet.get("TEXTS", {}).items()]
FORMS = {"en": {"", "s", "S"}, "hi": {"", "ka", "ke", "ki", "ko"}}
DEVANAGARI = re.compile(r"[\u0900-\u097F]")


def slots(text):
    return {name for _, name, _, _ in Formatter().parse(text) if name is not None}


def forms(text):
    return {spec for _, name, spec, _ in Formatter().parse(text) if name is not None}


def test_no_key_is_written_twice():
    keys = [row[0].split(":", 1)[1] for row in ROWS]
    assert len(keys) > 250 and len(keys) == len(set(keys))


@pytest.mark.parametrize("name,text", ROWS, ids=[row[0] for row in ROWS])
def test_both_languages_with_the_same_slots(name, text):
    assert set(text) == {"en", "hi"}
    assert len(text["en"]) == len(text["hi"]) and len(text["en"]) in (1, 3)
    want = slots(text["en"][0])
    for language, versions in text.items():
        for version in versions:
            assert slots(version) == want, version
            assert forms(version) <= FORMS[language], version
            assert version.count("**") % 2 == 0 and "—" not in version and version == version.strip()
    # A row label made only of slots needs no Hindi letters.
    assert all(DEVANAGARI.search(v) for v in text["hi"]) or not re.sub(r"\{[^}]*\}", "", text["en"][0]).strip()


def test_no_sentence_gives_advice_or_promises():
    bad = re.compile(r"you should|must (buy|sell)|best fund|guaranteed return|will (grow|rise|fall)|is safe", re.I)
    assert [name for name, text in ROWS if any(bad.search(v) for v in text["en"])] == []


def test_six_consents_in_both_languages_with_the_same_lines():
    consent = SHEETS["consent"]["CONSENT"]
    assert set(consent) == {"mira", "mira_journal", "mira_vault", "mira_voice", "mira_pictures", "mira_training"}
    for text in consent.values():
        assert len(text["en"].splitlines()) == len(text["hi"].splitlines()) > 3


def test_model_instructions_stay_under_500_words():
    assert len((FOLDER.parent / "talk/instructions.md").read_text(encoding="utf-8").split()) < 500


def test_forty_explainers_without_rates_that_go_stale():
    drafts = runpy.run_path(str(FOLDER.parent / "library_drafts.py"))["DRAFTS"]
    assert len(drafts) == 40 == len({row[0] for row in drafts})
    for key, heading, body, heading_hi, body_hi in drafts:
        assert len(body.split()) <= 60 and "—" not in body + body_hi, key
        assert DEVANAGARI.search(heading_hi) and DEVANAGARI.search(body_hi), key
        assert "₹" not in body + body_hi and "12.5" not in body, key
