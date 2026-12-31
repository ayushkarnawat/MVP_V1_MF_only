"""Whose money "my" means while the whole family is on screen."""
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from app.models.enums import Relationship
from app.models.mira import MiraThread
from app.models.user import HouseholdMember
from app.services.mira import whose
from app.services.mira.schemas import Chip
from app.services.mira.templates import say
from tests.services.mira.test_turns import _checker_says, adviser, ask, lane  # noqa: F401

FAMILY = [Chip(kind='person', key='family', label='Family')]


def asked(lane, text, **more):
    return ask(lane, text=text, chips=FAMILY, **more)


def pills(turn):
    return [item.label for block in turn.blocks if block.type == 'next' for item in block.items]


def add(lane, name, relationship):
    with lane.factory() as db:
        member = HouseholdMember(user_id=lane.user.id, name=name, relationship=relationship, created_at=datetime.now(timezone.utc))
        db.add(member)
        db.commit()
        return member.id


@pytest.mark.parametrize('text,language', [('Show my SIPs', 'en'), ('What is my total value?', 'en'), ('meri SIP dikhao', 'hi'), ('मेरी SIP दिखाइए', 'hi')])
def test_my_on_the_family_view_asks_who_and_answers_for_the_person_picked(lane, text, language):
    first = asked(lane, text)
    assert first.route == 'asked' and first.blocks[0].text == say('ask.whose', language) and not lane.calls
    labels = pills(first)
    assert labels[-1] == say('month.family', language) and len(labels) == 3
    turn = asked(lane, labels[1], thread_id=first.thread_id, source='button')
    assert len(lane.calls) == 1 and lane.calls[0][1]['member_id'] == lane.other.id
    assert 'Invented Bela' in turn.question and turn.route != 'asked'


def test_the_whole_family_can_be_picked(lane):
    first = asked(lane, 'Show my SIPs')
    turn = asked(lane, 'The whole family', thread_id=first.thread_id, source='button')
    assert lane.calls[0][0] == 'sips.list' and lane.calls[0][1].get('member_id') is None
    # Asking the very same question again, as the language switch does, needs no second pick.
    assert turn.question == "Show my family's SIPs"
    assert asked(lane, turn.question, thread_id=first.thread_id).route != 'asked'


@pytest.mark.parametrize('reply,who', [('Bela', 'other'), ('bela.', 'other'), ("Bela's", 'other'), ('me', 'member'), ('Invented Asha', 'member'), ('everyone', None)])
def test_a_typed_name_answers_too(lane, reply, who):
    first = asked(lane, 'Show my SIPs')
    asked(lane, reply, thread_id=first.thread_id)
    assert lane.calls[0][0] == 'sips.list' and lane.calls[0][1].get('member_id') == (getattr(lane, who).id if who else None)


def test_asking_the_same_question_with_the_name_gives_the_same_person(lane):
    first = asked(lane, 'What is my total value?')
    turn = asked(lane, 'Bela', thread_id=first.thread_id)
    asked(lane, turn.question)
    assert [c[0] for c in lane.calls] == [lane.calls[0][0]] * 2 and lane.calls[1][1]['member_id'] == lane.other.id


def test_another_question_instead_of_a_name_is_a_new_question(lane):
    first = asked(lane, 'Show my SIPs')
    asked(lane, 'Show the total value', thread_id=first.thread_id)
    assert lane.calls[0][0] == 'portfolio.total_value' and lane.calls[0][1].get('member_id') is None


@pytest.mark.parametrize('text', ["Show Bela's SIPs", "Show my family's SIPs", 'Show the SIPs', 'What is an index fund in my words?', 'What is my name?'])
def test_no_question_back_when_it_is_clear_or_the_same_for_all(lane, text):
    turn = asked(lane, text)
    assert turn.blocks[0].type != 'sentence' or turn.blocks[0].text != say('ask.whose', 'en')


def test_no_question_back_on_one_persons_page_or_for_a_single_adult(lane):
    ask(lane, text='Show my SIPs', chips=[Chip(kind='person', key=str(lane.other.id), label='Bela')])
    assert lane.calls[0][1]['member_id'] == lane.member.id
    with lane.factory() as db:
        db.get(HouseholdMember, lane.other.id).relationship = Relationship.CHILD
        db.commit()
    lane.calls.clear()
    assert asked(lane, 'Show my SIPs').route != 'asked' and lane.calls


def test_a_child_is_no_choice(lane):
    add(lane, 'Kabir', Relationship.CHILD)
    first = asked(lane, 'Show my SIPs')
    assert not any('Kabir' in label for label in pills(first))
    asked(lane, 'Kabir', thread_id=first.thread_id)
    assert not any(c[1].get('member_id') for c in lane.calls)


def test_the_next_question_stays_with_the_person_until_my_is_said_again(lane, monkeypatch):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    first = asked(lane, 'Show my returns')
    asked(lane, 'Bela', thread_id=first.thread_id)
    asked(lane, 'and last year?', thread_id=first.thread_id)
    assert len(lane.calls) == 2 and lane.calls[1][1]['member_id'] == lane.other.id
    asked(lane, 'Show the total value', thread_id=first.thread_id)
    assert lane.calls[2][1].get('member_id') is None
    assert asked(lane, 'Show my SIPs', thread_id=first.thread_id).route == 'asked'


def test_a_question_the_checker_understands_asks_too(lane, monkeypatch):
    _checker_says(lane, monkeypatch, 'sips.list')
    first = asked(lane, 'my monthly thing please')
    assert first.blocks[0].text == say('ask.whose', 'en')
    asked(lane, 'Bela', thread_id=first.thread_id)
    assert lane.calls[0][0] == 'sips.list' and lane.calls[0][1]['member_id'] == lane.other.id


def test_advice_is_worked_out_for_the_person_picked(lane, adviser, monkeypatch):  # noqa: F811
    monkeypatch.setattr(lane.mod, 'flag_enabled', lambda *a, **k: True)
    first = asked(lane, 'Where should I invest my ₹10000?')
    assert first.blocks[0].text == say('ask.whose', 'en') and not adviser
    asked(lane, 'Bela', thread_id=first.thread_id)
    assert adviser == [([lane.other.id], Decimal('10000'))]


def test_without_suggestions_advice_gets_its_one_sentence_at_once(lane):
    assert asked(lane, 'Should I sell my Invented Equity fund?').blocks[0].text == say('guard.no_advice', 'en')


def test_the_question_is_not_kept_readable_in_the_thread(lane):
    first = asked(lane, 'Show my SIPs')
    with lane.factory() as db:
        assert 'SIPs' not in str(db.get(MiraThread, UUID(first.thread_id)).slots)


@pytest.mark.parametrize('text,name,expected', [
    ('What is my total?', 'Bela', "What is Bela's total?"), ('meri SIP aur mera total', 'Bela', 'Bela ki SIP aur Bela ka total'),
    ('मेरे फंड', 'Bela', 'Bela के फंड'), ('मेरी SIP', None, 'मेरे परिवार की SIP'), ('mera total', None, 'mere parivar ka total')])
def test_the_name_takes_the_place_of_my(text, name, expected):
    assert whose._with_name(text, name) == expected


@pytest.mark.parametrize('text,yes', [('my SIPs', True), ('what needs my attention', False), ('the economy', False), ('my family total', False), ('अपनी SIP', True)])
def test_what_counts_as_my(text, yes):
    assert whose.says_my(text) is yes


@pytest.mark.parametrize('text,who', [
    ("and the family's total value?", None), ('and the total value for the whole family?', None), ('aur poore parivar ki SIP?', None),
    ('and for everyone last year?', None), ('and for me last year?', 'member'), ('and tell me last year?', 'other'), ('and last year?', 'other')])
def test_a_follow_up_about_the_family_or_me_leaves_the_person(lane, monkeypatch, text, who):
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: date(2026, 12, 29), raising=False)
    first = asked(lane, 'Show my returns')
    asked(lane, 'Bela', thread_id=first.thread_id)
    asked(lane, text, thread_id=first.thread_id)
    assert len(lane.calls) == 2 and lane.calls[1][1].get('member_id') == (getattr(lane, who).id if who else None)


@pytest.mark.parametrize('reply', ['for Bela', 'Bela please', 'Bela ke liye', 'Bela wala', 'बेला के लिए', 'wife', 'my wife', 'only Bela'])
def test_a_reply_in_a_few_words_is_about_the_question_that_was_asked(lane, reply):
    with lane.factory() as db:
        member = db.get(HouseholdMember, lane.other.id)
        member.relationship = Relationship.SPOUSE
        if 'बेला' in reply:
            member.name = 'बेला'
        db.commit()
    first = asked(lane, 'Show the total value')
    asked(lane, 'Show my SIPs', thread_id=first.thread_id)
    asked(lane, reply, thread_id=first.thread_id)
    assert [c[0] for c in lane.calls] == ['portfolio.total_value', 'sips.list'] and lane.calls[1][1]['member_id'] == lane.other.id


@pytest.mark.parametrize('reply', ['all of it please now', 'hmm', 'not family'])
def test_an_unclear_reply_never_answers_the_question_before(lane, reply):
    first = asked(lane, 'Show the total value')
    asked(lane, 'Show my SIPs', thread_id=first.thread_id)
    asked(lane, reply, thread_id=first.thread_id)
    assert len(lane.calls) == 1


@pytest.mark.parametrize('text,key', [('family total value', 'portfolio.total_value'), ('family returns', 'portfolio.')])
def test_a_new_question_with_the_word_family_is_no_reply(lane, text, key):
    first = asked(lane, 'Show my SIPs')
    asked(lane, text, thread_id=first.thread_id)
    assert not any(c[0] == 'sips.list' for c in lane.calls)


@pytest.mark.parametrize('reply', ['the whole family', 'whole family please', 'poora parivar', 'पूरा परिवार', 'all of us'])
def test_the_family_in_other_words(lane, reply):
    first = asked(lane, 'Show my SIPs')
    asked(lane, reply, thread_id=first.thread_id)
    assert lane.calls[0][0] == 'sips.list' and lane.calls[0][1].get('member_id') is None


@pytest.mark.parametrize('name', ['Sona', 'May', 'June Rao', 'Invented Asha Kumar', 'Gold'])
@pytest.mark.parametrize('text', ['Show my SIPs', 'meri SIP dikhao', 'मेरी SIP दिखाइए'])
def test_the_question_can_be_asked_again_whatever_the_name_is(lane, name, text):
    with lane.factory() as db:
        db.get(HouseholdMember, lane.other.id).name = name
        db.commit()
    first = asked(lane, text)
    turn = asked(lane, pills(first)[1], thread_id=first.thread_id, source='button')
    for _ in range(2):                       # once for each change of the language
        turn = asked(lane, turn.question, thread_id=first.thread_id)
    assert [(c[0], c[1]['member_id']) for c in lane.calls] == [('sips.list', lane.other.id)] * 3


@pytest.mark.parametrize('text', ['मेरे हिसाब से कुल रकम बताइए', 'Show the total value in my view', 'apne aap SIP kaise rukti hai', 'in my opinion', 'mere khayal se'])
def test_idioms_with_my_are_not_about_a_person(text):
    assert not whose.says_my(text)
