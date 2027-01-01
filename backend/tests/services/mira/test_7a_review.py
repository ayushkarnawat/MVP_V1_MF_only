"""What the review of run 7a found: ordinary words are no people, names across scripts, replies to an open question."""
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.mira import registry, run
from app.services.mira.errors import MiraError
from app.services.mira.redact import redact
from app.services.mira.resolve import name_spans, read_people, read_periods
from app.services.mira.schemas import PageContext
from app.services.mira.talk.facts import scrub_names
from test_turns import ask, lane  # noqa: F401

TODAY = date(2026, 12, 29)


def family(*names):
    kinds = ('self', 'spouse', 'parent')
    return [SimpleNamespace(id=uuid4(), name=name, relationship=kind) for name, kind in zip(names or ('Rohan Mehta', 'Asha Mehta'), kinds)]


@pytest.mark.parametrize('text', [
    'Meri bikri ka tax dikhao', 'Mere kharid ke lots dikhao', 'IT sector ka asar hua kya?', 'munafe ka tax', 'kharche ka hisaab',
    'loan ka byaj', 'bachat ka total', 'company ke share', '2 lakh ka kya hoga', 'What is the price of silver', 'history of transactions',
    'split of assets', 'total of both', 'holdings of Mirae', 'RBI ne rate badhaya', 'Sensex ne kya kiya', 'सेंसेक्स ने क्या किया',
    'is hafte ka change', 'Bluechip ka return', 'ब्लूचिप का रिटर्न', 'quant ki SIP', 'nikalne ka tax', 'स्कीमों का कुल', 'निकालने का टैक्स',
    'What is beta', 'beta kya hai', 'SIP kitna jama hua', 'How much has gold made'])
def test_ordinary_words_are_no_people(text):
    assert read_people(text, family(), {}) == []


@pytest.mark.parametrize('name', ['Rajesh', 'Priya', 'Vikram', 'Gurpreet', 'Fatima', 'suresh', 'neha', 'Guddu', 'राजेश', 'प्रिया', 'गुड्डू'])
@pytest.mark.parametrize('text', ['{} ka portfolio dikhao', '{} ka kitna paisa hai', '{} ne kitna lagaya', '{} kitna invest kiya', '{} का पोर्टफोलियो'])
def test_an_unknown_name_is_never_answered_with_the_family(name, text):
    with pytest.raises(MiraError):
        read_people(text.format(name), family(), {})


@pytest.mark.parametrize('text', ["Show Rajesh's portfolio", 'portfolio of Rajesh', 'How much has Guddu invested', 'total value of Rajesh'])
def test_an_unknown_name_in_english(text):
    with pytest.raises(MiraError):
        read_people(text, family(), {})


@pytest.mark.parametrize('latin, hindi', [
    ('Pooja', 'पूजा'), ('Deepak', 'दीपक'), ('Meena', 'मीना'), ('Sanjeev', 'संजीव'), ('Neelam', 'नीलम'), ('Seema', 'सीमा'), ('Preeti', 'प्रीति'),
    ('Geeta', 'गीता'), ('Sandeep', 'संदीप'), ('Poonam', 'पूनम'), ('Neeraj', 'नीरज'), ('Kamla', 'कमला'), ('Rajkumar', 'राजकुमार'),
    ('Mohammed', 'मोहम्मद'), ('Imran', 'इमरान'), ('Sushma', 'सुषमा'), ('Bela', 'बेला'), ('Asha', 'आशा'), ('Rao', 'राव'), ('Sharma', 'शर्मा'),
    ('Rahul', 'राहुल'), ('Lakshmi', 'लक्ष्मी'), ('Anjali', 'अंजलि'), ('Fatima', 'फ़ातिमा')])
def test_a_name_is_known_in_both_scripts(latin, hindi):
    assert name_spans(hindi, latin) and name_spans(latin, hindi)


@pytest.mark.parametrize('name, word', [('Bela', 'बोला'), ('Mala', 'मिला'), ('Kamal', 'कमाई'), ('Dina', 'दिन'), ('Asha', 'इस'), ('Rita', 'रात')])
def test_ordinary_hindi_words_are_not_the_name(name, word):
    assert not name_spans(word, name)


def test_a_full_name_in_hindi():
    people = family('Bela Rao', 'Pooja Rao')
    assert [p.name for p in read_people('बेला राव का कुल', people, {})] == ['Bela Rao']
    assert [p.name for p in read_people('पूजा का कुल कितना है', people, {})] == ['Pooja Rao']


@pytest.mark.parametrize('text', ['How did the market do last year', 'my summary last year', 'SIPs I may have missed last year',
                                  'last year decisions', 'total separately last year'])
def test_a_month_inside_a_word_does_not_hide_last_year(text):
    assert read_periods(text, TODAY) == read_periods('last year', TODAY) != []


def test_secrets_go_and_the_words_stay():
    assert 'hunter2' not in redact('my password is hunter2') and '4821' not in redact('otp is 4821')
    assert '4321' not in redact('account number ending with 4321') and '4321' not in redact('account ending 4321')
    for text in ('forgot password of CAS', 'password reset kaise kare', 'फोन पर पासवर्ड मांग रहा है', 'They asked for my password'):
        assert redact(text) == text


def test_a_surname_is_not_cut_out_of_ordinary_words():
    text = 'दस लाख पर टैक्स और फंड की दर'
    assert scrub_names(text, (), ('Das', 'Dar'), 'hi') == text


@pytest.fixture
def talk(lane, monkeypatch):  # noqa: F811
    monkeypatch.setattr(lane.mod, 'today_ist', lambda: TODAY, raising=False)
    with lane.factory() as db:
        db.get(HouseholdMember, lane.member.id).name = 'Asha Rao'
        db.get(HouseholdMember, lane.other.id).name = 'Bela Rao'
        scheme = db.get(Scheme, lane.scheme.id)
        scheme.name, scheme.amc_name = 'Nova Flexi Cap Fund', 'Nova'
        db.add(Transaction(folio_id=db.query(Folio).first().id, import_id=uuid4(), type=TransactionType.PURCHASE, date=date(2026, 1, 1),
                           amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
        db.commit()

    def say(*texts, member=False):
        thread = None
        for text in texts:
            extra = {'thread_id': thread} if thread else {}
            if member:
                extra['page'] = PageContext(route='/home', member_id=str(lane.member.id))
            thread = ask(lane, text=text, **extra).thread_id
        return lane.calls[-1] if lane.calls else None
    return lane, say


@pytest.mark.parametrize('name', ['Bela', 'bela', 'बेला', 'Bela Rao'])
@pytest.mark.parametrize('amount, value', [('50000', 50000), ('दो लाख', 200000), ('ek lakh', 100000), ('fifty thousand', 50000),
                                           ('about 50000', 50000), ('50000 ka', 50000), ('50000 rupaye', 50000)])
def test_tax_if_i_sell_keeps_every_answer(talk, name, amount, value):
    lane, say = talk  # noqa: F811
    key, inputs = say('tax if i sell', name, 'Nova Flexi Cap', amount)
    assert key == 'tax.sale_what_if' and Decimal(str(inputs['amount'])) == value and str(inputs['member_id']) == str(lane.other.id)


def test_the_sector_stays_with_the_open_question(talk):
    _, say = talk
    key, inputs = say('Did technology shares affect my fund?', 'Nova Flexi Cap', member=True)
    assert key == 'explain.why_moved' and inputs['kind'] == 'sector' and inputs['sector']


def test_a_new_question_is_no_amount(talk):
    lane, say = talk  # noqa: F811
    say('tax if i sell', 'Bela', 'Nova Flexi Cap', 'what is my total value')
    assert not any(key == 'tax.sale_what_if' for key, _ in lane.calls)


@pytest.mark.parametrize('said, value', [('75 000', 75000), ('2 lakh', 200000), ('₹50,000', 50000), ('lagbhag do lakh', 200000), ('50 lakh rupees', 5000000),
                                         ('1 lakh 42000', None), ('do lakh pachas hazaar', None), ('10 20', None), ('2 funds', None), ('what about tax', None)])
def test_an_amount_is_read_whole_or_not_at_all(said, value):
    from app.services.mira.turns import _amount_reply
    assert _amount_reply(said) == value
