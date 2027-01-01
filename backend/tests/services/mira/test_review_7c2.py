"""Second correction round, with synthetic inputs and no network."""
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.models.mira import MiraJob, MiraJobStep, MiraWatch, UserReminder
from app.services.mira import promises
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine, recipe, store
from app.services.mira.jobs.say import read_request
from app.services.mira.numbers import field_number
from app.services.mira.order_check import is_order, read_order
from app.services.mira.picture_rows import mask_sensitive_digits
from tests.services.mira.test_jobs import setup
from tests.services.mira.test_jobs_say import family


@pytest.mark.parametrize('value,want', [
    ('75 000', '75000'), ('1 00 000', '100000'), ('2 50,000', '250000'),
    ('1 lakh 42000', None), ('10 20', None), ('10 10', None),
    ('75000/-', '75000'), ('1 lakh 42 thousand', '142000'),
    ('42 thousand 1 lakh', None), ('1 lakh 42', None), ('1 2 000', None),
    ('75,00', None), ('75 000 000', '75000000'),
])
@pytest.mark.parametrize('weight', [False, True])
def test_01_whole_field(value, want, weight):
    parsed = field_number(value, weight=weight)
    assert (Decimal(parsed) if parsed else None) == (Decimal(want) if want else None)


@pytest.mark.parametrize('value', ['1 lakh 42000', '10 20', '10 10'])
@pytest.mark.parametrize('key', ['amount_paid', 'quantity'])
def test_01_unread_field_cannot_be_confirmed(family, key, value):
    db, user, _, _ = family
    job = engine.start(db, user, recipe.Source('gold', text='add 22k gold coin 10 gram for Arjun 75000 rupees yesterday'))
    edited = engine.change(db, user, job.id, {'fields': {key: value}})
    assert edited.status == 'needs'
    assert next(f for f in edited.fields if f.key == key).unsure
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)


@pytest.mark.parametrize('phrase,want', [
    ('1 1/2 tola', '17.4957'), ('1 ½ tola', '17.4957'), ('3 ½ tola', '40.8233'),
    ('teen aur aadha tola', '40.8233'), ('three and half tola', '40.8233'),
    ('तीन और आधा तोला', '40.8233'), ('saade teen tola', '40.8233'),
    ('sade teen tola', '40.8233'), ('saarhe teen tola', '40.8233'),
    ('साड़े तीन तोला', '40.8233'), ('साढ़े तीन तोला', '40.8233'),
    ('3,5 tola', None), ('3,50 tola', None),
])
def test_02_whole_weight(family, phrase, want):
    db, user, _, _ = family
    draft = read_request(f'add 22k gold coin {phrase} for Arjun 4 lakh yesterday', engine.context(db, user))
    assert (Decimal(draft['quantity']) if draft['quantity'] else None) == (Decimal(want) if want else None)
    assert draft['amount_paid'] == '400000'


@pytest.mark.parametrize('word', ['saade', 'sade', 'saarhe', 'साड़े'])
def test_02_half_amount_spellings(word):
    assert Decimal(field_number(f'{word} teen lakh')) == Decimal('350000')


@pytest.mark.parametrize('price', [
    'at ₹72,000 per 10 gram', '₹7,200 प्रति 10 ग्राम', '7200 rupees a gram',
    '7200 rupees per one gram', '7200 har ek gram', '7200 हर एक ग्राम',
    '7200 gram ka bhav', '7200 gram ke rate', '7200 प्रति दस ग्राम',
])
def test_03_price_is_never_total(family, price):
    db, user, _, _ = family
    draft = read_request(f'add 20 gram gold coin {price}', engine.context(db, user))
    assert draft['amount_paid'] is None and draft['amount_unsure']


@pytest.mark.parametrize('text,purity,amount', [
    ('Arjun ke liye 22k ka sona sikka 10 gram liya 5 march 2024', '22k', None),
    ('add 22k ka sikka 10 gram 1.2 lakh', '22k', '120000'),
    ('add 22k ki gold coin 10 gram 1.2 lakh', '22k', '120000'),
    ('paid 18k for 2 gram gold', None, '18000'),
    ('add gold 2 gram price 18k', None, '18000'),
    ('add gold 2 gram cost 18k', None, '18000'),
    ('add gold 2 gram amount 18k', None, '18000'),
    ('add gold 2 gram worth 18k', None, '18000'),
    ('add gold 2 gram 18k diye', None, '18000'),
    ('add gold 2 gram 18k rupees', None, '18000'),
    ('add gold 2 gram 18k rs', None, '18000'),
    ('add gold 2 gram 18k में liya', None, '18000'),
    ('add gold 2 gram 18k', None, None),
])
def test_04_purity_or_money_needs_evidence(family, text, purity, amount):
    db, user, _, _ = family
    draft = read_request(text, engine.context(db, user))
    assert draft is not None
    assert draft['purity_unsure'] == (purity is None)
    if purity:
        assert draft['purity_code'] == purity
    assert (Decimal(draft['amount_paid']) if draft['amount_paid'] else None) == (Decimal(amount) if amount else None)
    if purity is None and amount is None:
        assert draft['amount_unsure']


@pytest.mark.parametrize('told,found,kind,want', [
    ('guaranteed 8 per cent return', 'guaranteed return 6 per cent', 'guaranteed', 'differs'),
    ('guaranteed ₹5,000 monthly', '₹500 monthly', 'guaranteed', 'differs'),
    ('10-12%', '8-12%', 'past_returns', 'differs'),
    ('12% return', '12 per cent', 'past_returns', 'matches'),
    ('12% return', '12 प्रतिशत', 'past_returns', 'matches'),
    ('guaranteed 12%', 'guaranteed 12 per cent and ₹500', 'guaranteed', 'waiting'),
    ('guaranteed 12% for 5 years', 'guaranteed 12%', 'guaranteed', 'waiting'),
    ('guaranteed 10-12%', 'guaranteed 10–12 percent', 'guaranteed', 'matches'),
    ('guaranteed ₹500', 'guaranteed 500', 'guaranteed', 'waiting'),
    ('guaranteed 8% and ₹500', 'guaranteed 6%', 'guaranteed', 'waiting'),
    ('guaranteed ₹1 lakh', 'guaranteed ₹100000', 'guaranteed', 'matches'),
    ('guaranteed ₹5,00', 'guaranteed ₹500', 'guaranteed', 'waiting'),
    ('guaranteed 0%', 'guaranteed 0 per cent', 'guaranteed', 'matches'),
    ('guaranteed -5%', 'guaranteed 5%', 'guaranteed', 'waiting'),
    ('guaranteed ₹500 and ₹600', 'guaranteed ₹500', 'guaranteed', 'waiting'),
    ('guaranteed 10-12%', 'guaranteed 12%', 'guaranteed', 'waiting'),
])
def test_05_compare_every_figure(monkeypatch, told, found, kind, want):
    monkeypatch.setattr(promises, '_vault_pages', lambda *a: [(1, found)])
    _, status = promises._compare_with_vault(None, None, uuid4(), kind, told)
    assert status == want


@pytest.mark.parametrize('lines,want', [
    (['Dawn Equity Direct Growth', 'Monthly SIP', '₹5,000', 'Invest now'], 'sip'),
    (['Dawn Equity Direct Growth', 'SIP amount ₹5,000', 'Invest'], 'sip'),
    (['Sell order summary', 'Dawn Equity Direct Growth', '₹5,000', 'Confirm'], 'sell'),
    (['Redemption summary', 'Dawn Equity Direct Growth', '₹5,000', 'Proceed'], 'sell'),
    (['Redeeming', 'Dawn Equity Direct Growth', '₹5,000', 'Confirm'], 'sell'),
])
def test_06_actions_survive_general_buttons(lines, want):
    assert is_order(lines)
    order = read_order(lines)
    assert order.kind == want and 'action' not in order.unsure


def test_06_explicit_buy_heading_keeps_its_action():
    order = read_order(['Buy', 'Dawn Equity Direct Growth', '₹5,000', 'Your existing SIP is active'])
    assert order.kind == 'buy' and 'action' not in order.unsure


@pytest.mark.parametrize('text', [
    'Dusk Code Fund | 3000 | 90000', 'verify your folio 9876543',
    'Verify units 1234.567', 'Scheme code: 119551', 'Use code ABC and invest 5000',
    'returns since 2015', 'Verification code folio 9876543', 'OTP amount ₹5000',
])
def test_07_only_security_codes_are_masked(text):
    assert mask_sensitive_digits(text, 'Verify your units') == text


@pytest.mark.parametrize('text', [
    'OTP: 482911', 'PIN 4829', 'security code 482 911', 'verification code: 4 8 2 9 1 1',
    'Enter the code\n482 911', 'Verify your payment\n4 8 2 9 1 1', 'ओटीपी ४८२९११',
    'Enter the code: 482 911', 'OTP code: 482911',
])
def test_07_real_code_is_still_masked(text):
    assert '482' not in mask_sensitive_digits(text)
    assert '4 8' not in mask_sensitive_digits(text)


def test_08_summary_decrypts_only_summary(monkeypatch):
    value = {'source': {'files': [{'data': b'waiting file'}]}, 'preview': {'draft': {'secret': 'private'}, 'fields': []}}
    sealed = store.seal_preview(value)
    envelope = json.loads(sealed)
    assert set(envelope) == {'summary', 'payload'}
    original = store.decrypt_bytes
    opened = []
    def decrypt(cipher):
        opened.append(cipher)
        return original(cipher)
    monkeypatch.setattr(store, 'decrypt_bytes', decrypt)
    assert store.summary(sealed)['preview'] == {'fields': []}
    assert opened == [envelope['summary']]
    assert store.unseal(sealed) == value
    assert store.unseal(store.seal({'summary': store.seal({}), 'payload': store.seal(value)})) == value
    assert store.summary(store.seal(value)) == value


@pytest.mark.parametrize('operation', ['get', 'start', 'expire'])
def test_09_recover_without_using_age(setup, operation):
    db, user, _, _, _, _ = setup
    job = engine.start(db, user, recipe.Source('gold'))
    row = db.get(MiraJob, UUID(job.id))
    row.status, row.confirmed_at = 'running', datetime.now(timezone.utc)
    db.commit()
    if operation == 'get':
        engine.get(db, user, job.id)
    elif operation == 'start':
        engine.start(db, user, recipe.Source('gold'))
    else:
        assert engine.expire_waiting(db) == 0
    db.refresh(row)
    assert row.status == 'ready'


def test_09_expiry_recovers_crashed_and_keeps_saved_steps(setup):
    db, user, _, _, _, _ = setup
    job = engine.start(db, user, recipe.Source('gold', files=[recipe.Upload('coin.pdf', b'waiting')]))
    row = db.get(MiraJob, UUID(job.id))
    row.status, row.expires_at = 'running', datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert engine.expire_waiting(db) == 1
    db.refresh(row)
    assert row.status == 'expired' and row.preview_encrypted is None
    row.status = 'running'
    db.add(MiraJobStep(job_id=row.id, step_no=0, action='add', target_kind='gold', target_id=str(uuid4())))
    db.commit()
    engine.get(db, user, row.id)
    assert row.status == 'running'


def test_09_crashed_report_is_failed(setup):
    db, user, _, _, _, _ = setup
    job = engine.start(db, user, recipe.Source('gold'))
    row = db.get(MiraJob, UUID(job.id))
    row.kind, row.status = 'report', 'running'
    db.commit()
    assert engine.get(db, user, job.id).status == 'failed'


@pytest.mark.parametrize('kind,changed', [
    ('watch', 'active'), ('watch', 'condition'), ('watch', 'inputs'), ('watch', 'member_id'),
    ('reminder', 'title'), ('reminder', 'active'), ('reminder', 'next_on'), ('reminder', 'channels'),
])
def test_10_undo_preserves_edited_item(family, kind, changed):
    db, user, _, meera = family
    fields = {'watch_kind': 'family_value', 'value': '5000'} if kind == 'watch' else {
        'title': 'Review papers', 'next_on': (date.today() + timedelta(days=10)).isoformat()}
    job = engine.start(db, user, recipe.Source(kind))
    engine.change(db, user, job.id, {'fields': fields})
    assert engine.confirm(db, user, job.id).status == 'done'
    model = MiraWatch if kind == 'watch' else UserReminder
    item = db.scalar(select(model).where(model.user_id == user.id))
    changes = {'active': False, 'condition': {'key': 'value', 'op': 'gt', 'value': '9000'},
               'inputs': {'fund': 'changed'}, 'member_id': meera.id, 'title': 'Edited reminder',
               'next_on': date.today() + timedelta(days=20), 'channels': ['in_app']}
    setattr(item, changed, changes[changed])
    db.commit()
    result = engine.undo_job(db, user, job.id)
    assert result.status == 'done' and result.can_undo and result.toast
    assert db.get(model, item.id) is not None
