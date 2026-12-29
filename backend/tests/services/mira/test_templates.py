import re
from string import Formatter

import pytest


def test_every_sentence_exists_in_both_languages_with_the_same_slots():
    from app.services.mira.templates import sentences
    assert len(sentences()) > 250
    for key, entry in sentences().items():
        assert set(entry) == {'en', 'hi'}, key
        slots = [{field for _, field, _, _ in Formatter().parse(text) if field}
                 for versions in entry.values() for text in versions]
        assert all(slot == slots[0] for slot in slots), key


@pytest.mark.parametrize('language,who,form,want', [
    ('en', 'you', '', 'you'), ('en', 'you', 's', 'your'), ('en', 'you', 'S', 'Your'),
    ('en', 'your family', '', 'your family'), ('en', 'your family', 's', "your family's"),
    ('en', 'your family', 'S', "Your family's"),
    ('en', 'Papa', '', 'Papa'), ('en', 'Papa', 's', "Papa's"), ('en', 'Papa', 'S', "Papa's"),
    ('hi', 'you', '', 'आप'), ('hi', 'you', 'ka', 'आपका'), ('hi', 'you', 'ke', 'आपके'),
    ('hi', 'you', 'ki', 'आपकी'), ('hi', 'you', 'ko', 'आपको'),
    ('hi', 'your family', '', 'आपका परिवार'), ('hi', 'your family', 'ka', 'आपके परिवार का'),
    ('hi', 'your family', 'ke', 'आपके परिवार के'), ('hi', 'your family', 'ki', 'आपके परिवार की'),
    ('hi', 'your family', 'ko', 'आपके परिवार को'),
    ('hi', 'पापा', '', 'पापा'), ('hi', 'पापा', 'ka', 'पापा का'), ('hi', 'पापा', 'ke', 'पापा के'),
    ('hi', 'पापा', 'ki', 'पापा की'), ('hi', 'पापा', 'ko', 'पापा को'),
])
def test_person_forms(language, who, form, want):
    from app.services.mira.templates import PersonWords
    assert format(PersonWords(who, language), form) == want


def test_say_excludes_consent_and_receipt_words():
    from app.services.mira.templates import sentences
    from app.services.mira.templates.working import TEXTS
    assert not sentences().keys() & TEXTS.keys()
    assert not any(k.startswith('consent.') for k in sentences())


def test_three_versions_are_stable_by_turn_id():
    from app.services.mira.templates import say
    versions = {say('portfolio.total_value', 'en', who='you', total='₹100', turn_id=str(n)) for n in range(30)}
    assert len(versions) == 3
    assert say('portfolio.total_value', 'en', who='you', total='₹100', turn_id='same') == say(
        'portfolio.total_value', 'en', who='you', total='₹100', turn_id='same')


def test_amounts_and_fund_names_are_not_translated():
    from app.services.mira.templates import say
    for language in ['en', 'hi']:
        text = say('fund.returns', language, fund='Dawn Equity Direct Growth', value='₹47,55,900',
                   period='1Y', category_value='14.2%')
        assert 'Dawn Equity Direct Growth' in text and '₹47,55,900' in text and '14.2%' in text


def test_standard_line_in_both_languages():
    from app.services.mira.templates import say
    assert say('guard.no_advice', 'en') == 'This decision is yours. Unifolio cannot give investment advice.'
    assert re.search(r'[\u0900-\u097f]', say('guard.no_advice', 'hi'))
