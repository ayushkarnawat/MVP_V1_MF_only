"""What the review of run 7c2 found. Read whole, or ask: a wrong value must never be marked as sure."""
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.mira import MiraWatch, UserReminder
from app.services.mira import promises
from app.services.mira.jobs import engine, recipe
from app.services.mira.jobs.say import read_request
from app.services.mira.numbers import words_to_digits
from app.services.mira.order_check import read_order
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.resolve import read_amounts
from tests.services.mira.test_jobs import setup  # noqa: F401
from tests.services.mira.test_jobs_say import family  # noqa: F401


@pytest.mark.parametrize('text', [
    'Your OTP is 482 911', 'OTP is 482911', '482911 is your OTP', 'Your code is 482911', 'Code 482911', 'verification code is 482911',
    'Use code 482911 to verify', 'OTP for txn of Rs 5000 is 482911', 'कोड 482911', 'सत्यापन कोड 482911', 'सत्यापन कोड\n482911', 'आपका कोड 482911 है',
    'Login code: 482911', 'Enter your 6 digit code\n482911', 'OTP (482911)', 'OTP #482911', 'verify with 482911', 'ओटीपी 482911', 'Enter OTP\n482 911'])
def test_every_one_time_code_is_hidden(text):
    hidden = mask_sensitive_digits(text)
    assert '482911' not in hidden.replace(' ', '') and ('5000' in hidden) == ('5000' in text)


@pytest.mark.parametrize('text', [
    'Dusk Code Fund | 3000 | 90000', 'verify your folio 9876543', 'Verify units 1234.567', 'Scheme code: 119551', 'Use code ABC and invest 5000',
    'returns since 2015', 'AMFI code 119551', 'Units 1234', 'Scheme code\n119551', 'Dusk Code Fund\n3000', 'Current value 90000', 'Verify amount ₹5000'])
def test_what_is_no_code_stays(text):
    assert mask_sensitive_digits(text) == text


def gold(family, text):  # noqa: F811
    db, user, _, _ = family
    draft = read_request(text, engine.context(db, user))
    assert draft is not None, text
    return draft


def number(value):
    return Decimal(value) if value else None


@pytest.mark.parametrize('phrase, grams', [
    ('1-1/2 tola', '17.4957'), ('1 - 1/2 tola', '17.4957'), ('saadey teen tola', '40.8233'), ('saadhe-teen tola', '40.8233'), ('10 000 gram', '10000'),
    ('1 000 gram', '1000'), ('3 tola aur aadha', None), ('3, 5 tola', None), ('3 point 5 tola', None), ('10 20 gram', None), ('ek aadha tola', None),
    ('10 gram', '10'), ('2.5 tola', '29.1595'), ('aadha tola', '5.8319'), ('teen aur aadha tola', '40.8233'), ('das gram', '10')])
def test_the_weight_is_whole_or_open(family, phrase, grams):  # noqa: F811
    assert number(gold(family, f'add 22k gold coin {phrase} for Arjun 4 lakh yesterday')['quantity']) == number(grams)


def test_do_is_also_do_it(family):  # noqa: F811
    assert number(gold(family, 'sona add kar do aadha tola 22k')['quantity']) == Decimal('5.8319')
    assert [a.value for a in read_amounts('laga do aadha lakh')] == [50000]
    assert Decimal('500050000') not in [a.value for a in read_amounts('maine 5000 aur aadha lakh lagaya')]
    assert words_to_digits('do aur aadha lakh') == '2.5 lakh' and words_to_digits('3 1/2 lakh') == '3.5 lakh'


@pytest.mark.parametrize('price', [
    'gram rate ₹7,200', 'gold rate ₹7,200', 'gram ka aaj ka bhav ₹7,200', 'bhav ₹7,200', '@ ₹7,200', 'ek gram ka ₹7,200', '₹7,200 for one gram',
    '₹7200 प्रत्येक ग्राम', 'भाव ₹7,200', '₹7,200 per gram'])
def test_a_rate_is_never_the_total(family, price):  # noqa: F811
    draft = gold(family, f'add 20 gram gold coin {price}')
    assert draft['amount_paid'] is None and draft['amount_unsure']


@pytest.mark.parametrize('text, purity, grams, amount', [
    ('add gold 22k 10 gram', '22k', 10, None), ('add 10 gram gold 22k', '22k', 10, None), ('add 10 gram sona 22k', '22k', 10, None),
    ('add 2 tola gold 22k 1.5 lakh', '22k', '23.3276', 150000), ('add 22k hallmarked gold 10 gram', '22k', 10, None),
    ('add gold 10 gram purity 22k', '22k', 10, None), ('मेरा 22k का 10 ग्राम सोना जोड़ो', '22k', 10, None),
    ('add 22k gold coin 10 gram 72000 rupees', '22k', 10, 72000), ('add 22 carat gold 8 gram for ₹58,000', '22k', 8, 58000),
    ('add 24k gold bar 20 gram ₹1,44,000', '24k', 20, 144000), ('22k ka sikka 10 gram 1.2 lakh add karo', '22k', 10, 120000),
    ('मेरे लिए 20 ग्राम 22 कैरेट सोना सिक्का 20/01/2026 को ₹1,25,000 जोड़ो', '22k', 20, 125000), ('मेरे लिए 5 ग्राम 22 कैरेट सोना ₹50,000 जोड़ो', '22k', 5, 50000),
    ('add 18k gold ring 5 gram 1 lakh 42 thousand', '18k', 5, 142000), ('add gold 2 gram 18k', None, 2, None), ('paid 18k for 2 gram gold', None, 2, 18000)])
def test_ordinary_sentences_are_read_fully(family, text, purity, grams, amount):  # noqa: F811
    draft = gold(family, text)
    assert draft['purity_unsure'] == (purity is None) and (purity is None or draft['purity_code'] == purity)
    assert number(draft['quantity']) == Decimal(grams)
    if amount != 142000:
        assert number(draft['amount_paid']) == amount
    else:                                                # read whole or asked, never one lakh
        assert number(draft['amount_paid']) in (None, 142000)


@pytest.mark.parametrize('told, found, want', [
    ('guaranteed twelve percent return', 'guaranteed six percent return', 'differs'),
    ('guaranteed बारह प्रतिशत return', 'guaranteed छह प्रतिशत return', 'differs'),
    ('guaranteed double in five years', 'guaranteed double in ten years', 'differs'),
    ('guaranteed double money', 'guaranteed triple money', 'differs'),
    ('guaranteed ₹5,000 monthly', 'guaranteed ₹5,000 yearly', 'waiting'), ('guaranteed ₹5,000 monthly', 'guaranteed ₹5,000 once', 'waiting'),
    ('guaranteed 12% monthly', 'guaranteed 12% per annum', 'waiting'), ('guaranteed 12% return', 'guaranteed 12% per annum', 'matches'),
    ('guaranteed twelve percent return', 'guaranteed 12% return', 'matches'), ('guaranteed ₹5,000 monthly', 'guaranteed ₹5,000 per month', 'matches'),
    ('guaranteed for 5 years 12% return', 'guaranteed 12% return for 5 years', 'matches'), ('guaranteed return', 'returns are guaranteed', 'matches'),
    ('guaranteed double money', 'guaranteed 2 times money', 'matches')])
def test_promises(monkeypatch, told, found, want):
    monkeypatch.setattr(promises, '_vault_pages', lambda *a: [(1, found)])
    assert promises._compare_with_vault(None, None, uuid4(), 'guaranteed', told)[1] == want


@pytest.mark.parametrize('lines, kind', [
    (['One time', 'Monthly SIP', '₹5,000', 'Invest now'], None), (['One time investment', 'You can also start a SIP', '₹5,000', 'Invest now'], None),
    (['Sell order summary', '₹5,000', 'Invest', 'Confirm'], None), (['Monthly SIP', '₹5,000', 'Invest now'], 'sip'),
    (['One time investment', '₹5,000', 'Invest now'], 'buy'), (['Redeem', '₹5,000', 'Confirm'], 'sell'),
    (['Lumpsum', '₹5,000', 'Exit load 1% if redeemed within 1 year', 'Invest now'], 'buy')])
def test_the_action_is_sure_only_when_the_page_says_one(lines, kind):
    order = read_order(['Dawn Equity Direct Growth', *lines])
    assert ('action' in order.unsure) == (kind is None) and (kind is None or order.kind == kind)


@pytest.mark.parametrize('kind', ['reminder', 'watch'])
def test_the_nightly_run_does_not_block_undo(family, monkeypatch, kind):  # noqa: F811
    db, user, _, _ = family
    day = date.today() + timedelta(days=10)
    job = engine.start(db, user, recipe.Source(kind))
    engine.change(db, user, job.id, {'fields': {'watch_kind': 'family_value', 'value': '5000'} if kind == 'watch'
                                     else {'title': 'Review papers', 'next_on': day.isoformat()}})
    assert engine.confirm(db, user, job.id).status == 'done'
    model = MiraWatch if kind == 'watch' else UserReminder
    item = db.scalar(select(model).where(model.user_id == user.id))
    if kind == 'watch':
        item.inputs = {**(item.inputs or {}), '_last_fired_price_day': day.isoformat()}
    else:
        from app.services.mira.jobs import reminder
        monkeypatch.setattr(reminder, 'today_ist', lambda: day + timedelta(days=1))
        item.next_on = day + timedelta(days=30)
    db.commit()
    engine.undo_job(db, user, job.id)
    assert db.scalar(select(model).where(model.user_id == user.id, model.active.is_(True))) is None
