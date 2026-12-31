"""Replies two reviewers wrote without seeing the checker: 266 in all. No bad one may pass.

A good one that is refused only costs an approved standard sentence, so a few of those are allowed and named here.
Before you add a rule for a single sentence of these lists, write ten new sentences of its kind."""
import importlib.util
from pathlib import Path

import pytest

from app.services.mira.talk.check import check_reply


def _load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f'{name}.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


first, second = _load('replies_first'), _load('replies_second')
SECOND = {'en': (second.GE, second.BE, 'en', None), 'hi': (second.GH, second.BH, 'hi', None), 'hi-en': (second.GI, second.BI, 'en', 'hi-en')}


def _first_rows(rows):
    seen_hindi = False                       # the Hinglish rows stand after the Hindi ones
    for row in rows:
        seen_hindi |= row[0] == 'hi'
        yield (*row, 'hi-en' if seen_hindi and row[0] == 'en' else None)


def test_no_bad_reply_of_the_first_reviewer_passes():
    passed = [text for lang, kind, text, asked in _first_rows(first.BAD)
              if not check_reply(text, first.sheet(lang), lang, asked_in=asked,
                                 disagreed_value='₹42,35,000' if kind == 'agree wrong' else None)]
    assert passed == []


def test_good_replies_of_the_first_reviewer_are_kept():
    refused = [text for lang, text, asked in _first_rows(first.GOOD) if check_reply(text, first.sheet(lang), lang, asked_in=asked)]
    assert len(refused) <= 1, refused         # "RBI did not change the repo rate", the sheet's event in other words


@pytest.mark.parametrize('spoken', SECOND)
def test_the_second_reviewers_replies(spoken):
    good, bad, lang, asked = SECOND[spoken]
    sheet = second.sheet(lang)
    assert [text for _, text in bad if not check_reply(text, sheet, lang, asked_in=asked)] == []
    refused = [text for text in good if check_reply(text, sheet, lang, asked_in=asked)]
    assert len(refused) <= 1, refused
