"""Tests for jobs/say.py and the nine small action recipes."""
from __future__ import annotations

import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import ModuleType, SimpleNamespace
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select

from app.api.gold import HoldingIn
from app.models.assets import Asset
from app.models.contacts import Contact
from app.models.enums import Relationship
from app.models.journal import JournalNote
from app.models.mira import MiraJob, MiraWatch, UserReminder
from app.models.reference import Scheme
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.models.user import HouseholdMember, User, UserWatchlist
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine, recipe
from app.services.mira.jobs.say import read_request, today_ist
from app.services.mira.templates.doing import TEXTS


@pytest.fixture
def family(db_session):
    now = datetime.now(timezone.utc)
    user = User(phone_number='9000000404', created_at=now)
    db_session.add(user)
    db_session.flush()
    arjun = HouseholdMember(user_id=user.id, name='Arjun', relationship=Relationship.SELF, created_at=now)
    meera = HouseholdMember(user_id=user.id, name='Meera', relationship=Relationship.PARENT, created_at=now)
    db_session.add_all([arjun, meera])
    db_session.commit()
    return db_session, user, arjun, meera


def _ctx(db, user, *, memories=None, today=None):
    ctx = engine.context(db, user)
    if memories is not None:
        ctx.memories = memories
    if today is not None:
        ctx.today = today
    return ctx


def test_kal_mummy_ke_liye_10_gram(family):
    db, user, _, meera = family
    ctx = _ctx(db, user, memories={'mummy': meera.id}, today=date(2026, 12, 30))
    draft = read_request('kal mummy ke liye 10 gram gold coin liya 1.42 lakh ka', ctx)
    assert draft is not None
    assert draft['kind'] == 'gold'
    assert draft['member_id'] == str(meera.id)
    assert draft['form'] == 'coin'
    assert Decimal(draft['quantity']) == Decimal('10')
    assert draft['acquired_on'] == '2026-12-29'
    assert Decimal(draft['amount_paid']) == Decimal('142000')
    assert draft['purity_code'] == '24k'
    assert draft['purity_unsure'] is True

    preview = recipe.for_kind('gold').preview(ctx, draft)
    by_key = {f.key: f for f in preview.fields}
    assert by_key['purity_code'].value == '24k'
    assert by_key['purity_code'].unsure is True
    assert preview.needs is not None and preview.needs.key == 'purity_code'


def test_future_date_is_asked(family):
    db, user, arjun, _ = family
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    draft = read_request('add 5 gram 22k gold coin for Arjun tomorrow ₹45,000', ctx)
    assert draft is not None
    assert draft['acquired_on'] == (today_ist() + timedelta(days=1)).isoformat() or draft['acquired_on'] == '2026-12-31'

    job = engine.start(db, user, recipe.Source(kind='gold', text='add 5 gram 22k gold coin for Arjun tomorrow ₹45,000'))
    assert job.status == 'needs'
    assert job.needs is not None
    assert job.needs.key == 'acquired_on'
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)
    assert db.scalar(select(func.count()).select_from(Asset)) == 0


def test_two_people_called_mummy_is_asked(family):
    db, user, _, meera = family
    kavita = HouseholdMember(
        user_id=user.id, name='Kavita', relationship=Relationship.PARENT, created_at=datetime.now(timezone.utc)
    )
    db.add(kavita)
    db.commit()

    ctx = _ctx(db, user, memories={}, today=date(2026, 12, 30))
    draft = read_request('kal mummy ke liye 10 gram gold coin liya ₹80,000', ctx)
    assert draft is not None
    assert draft['member_id'] is None
    assert draft['member_unsure'] is True
    preview = recipe.for_kind('gold').preview(ctx, draft)
    assert preview.needs is not None
    assert preview.needs.kind == 'person'
    assert len(preview.needs.options or []) >= 2


def test_person_aliases_standin_module(family, monkeypatch):
    db, user, _, meera = family
    mem_mod = ModuleType('app.services.mira.memory')
    mem_mod.person_aliases = lambda _db, _user: {'mummy': meera.id}
    monkeypatch.setitem(sys.modules, 'app.services.mira.memory', mem_mod)

    ctx = _ctx(db, user, today=date(2026, 12, 30))
    draft = read_request('kal mummy ke liye 10 gram gold coin liya ₹80,000', ctx)
    assert draft is not None
    assert draft['member_id'] == str(meera.id)
    assert draft['member_unsure'] is False


def test_fields_equal_the_pages_form(family):
    db, user, arjun, _ = family
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    draft = recipe.for_kind('gold').read(ctx, recipe.Source(kind='gold', text='add 10g gold coin for Arjun ₹80,000'))
    preview = recipe.for_kind('gold').preview(ctx, draft)
    field_keys = {f.key for f in preview.fields}
    assert field_keys.issubset(set(HoldingIn.model_fields.keys()))

    too_long = 'G' * (next(m.max_length for m in HoldingIn.model_fields['name'].metadata if hasattr(m, 'max_length')) + 1)
    bad = recipe.for_kind('gold').change_fields(ctx, draft, {'name': too_long, 'purity_code': '24k', 'acquired_on': '2026-12-29'})
    with pytest.raises(MiraError):
        recipe.for_kind('gold').do(ctx, recipe.for_kind('gold').preview(ctx, bad))


def test_question_is_not_a_request(family):
    db, user, _, meera = family
    ctx = _ctx(db, user, memories={'mummy': meera.id}, today=date(2026, 12, 30))
    for q in (
        'How much gold does Mummy have?',
        'maine kitna gold liya?',
        'should I add gold',
        'how to add gold',
        'can I add a family member',
        'gold add kiya kya',
        'क्या मैंने सोना जोड़ा?',
        "don't add gold",
        'mat jodo',
        'मत जोड़ो',
        'remove Dawn Equity from watchlist',
        'buy ₹10,000 of HDFC Flexi Cap',
        'sell my mutual fund',
    ):
        assert read_request(q, ctx) is None, q


def test_delete_or_change_phone_opens_the_page(family):
    db, user, _, _ = family
    ctx = _ctx(db, user)
    for phrase, expected_href in (
        ('Delete my account', '/profile/data-privacy'),
        ('change my phone number', '/profile/personal'),
        ('sign consent', '/profile/data-privacy'),
        ('give permission', '/profile/data-privacy'),
    ):
        draft = read_request(phrase, ctx)
        assert draft is not None
        assert draft['kind'] == 'open'
        assert draft['href'] == expected_href
        assert draft['sentence_key'] == 'job.opens_page'


def test_member_not_visible(family):
    db, user, _, _ = family
    other_user = User(phone_number='9000000405', created_at=datetime.now(timezone.utc))
    db.add(other_user)
    db.flush()
    stranger_member = HouseholdMember(
        user_id=other_user.id, name='Secret Person', relationship=Relationship.SELF, created_at=datetime.now(timezone.utc)
    )
    db.add(stranger_member)
    db.commit()

    for kind in ('gold', 'property', 'contact', 'note', 'reminder', 'watch', 'report'):
        handler = recipe.for_kind(kind)
        ctx = _ctx(db, user)
        draft = handler.read(ctx, recipe.Source(kind=kind))
        with pytest.raises(MiraError) as exc:
            handler.select_person(ctx, draft, str(stranger_member.id))
        assert exc.value.code == 'not_found'


def test_reminder_on_every_5th_and_no_quarterly(family):
    db, user, _, _ = family
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    draft = read_request('remind me on every 5th to check SIPs', ctx)
    assert draft is not None
    assert draft['kind'] == 'reminder'
    assert draft['repeat'] == 'monthly'
    assert draft['next_on'] == '2027-01-05'

    preview = recipe.for_kind('reminder').preview(ctx, draft)
    rep_field = next(f for f in preview.fields if f.key == 'repeat')
    assert [o.key for o in (rep_field.options or [])] == ['none', 'weekly', 'monthly', 'yearly']
    with pytest.raises(MiraError):
        recipe.for_kind('reminder').change_fields(ctx, draft, {'repeat': 'quarterly'})


def test_tola_hindi_digits_and_purity_not_amount(family):
    db, user, arjun, _ = family
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    draft = read_request('kal Arjun ke liye ek tola 22k gold coin liya ₹१,००,०००', ctx)
    assert draft is not None
    assert Decimal(draft['quantity']) == Decimal('11.6638')
    assert Decimal(draft['amount_paid']) == Decimal('100000')
    assert draft['purity_code'] == '22k'
    assert draft['purity_unsure'] is False
    assert draft['acquired_on'] == '2026-12-29'

    # 22k alone must never be read as ₹22,000
    d2 = read_request('add 10 gram 22k gold coin for Arjun on 3/11/2026', ctx)
    assert d2 is not None
    assert d2['purity_code'] == '22k'
    assert d2['purity_unsure'] is False
    assert d2['amount_paid'] is None
    assert d2['acquired_on'] == '2026-11-03'

    # Two amounts left -> ask
    d3 = read_request('add 10 gram gold coin for Arjun ₹50,000 or ₹55,000', ctx)
    assert d3 is not None
    assert d3['amount_paid'] is None
    assert d3['amount_unsure'] is True


def test_dates_and_gold_types(family):
    db, user, arjun, _ = family
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    # Month alone is unsure for gold, kept for property
    g = read_request('add 10g gold coin for Arjun last month ₹60,000', ctx)
    assert g is not None and g['date_unsure'] is True
    p = read_request('add flat for Arjun in March 2026 ₹50 lakh', ctx)
    assert p is not None and p['purchase_month'] == '2026-03-01' and p['date_unsure'] is False

    # SGB, ETF, gold fund vs physical vs unknown
    assert read_request('add SGB for Arjun ₹50,000', ctx)['gold_type'] == 'sgb'
    assert read_request('add gold ETF for Arjun ₹50,000', ctx)['gold_type'] == 'etf'
    assert read_request('add gold fund for Arjun ₹50,000', ctx)['gold_type'] == 'fund'
    assert read_request('add gold for Arjun ₹50,000', ctx)['gold_type'] is None

    # Reminder precedence over pay/sign, note precedence over sell
    r1 = read_request('remind me to pay LIC premium on 10 January', ctx)
    assert r1 is not None and r1['kind'] == 'reminder' and r1['next_on'] == '2027-01-10'
    r2 = read_request('remind me to sign the form', ctx)
    assert r2 is not None and r2['kind'] == 'reminder'
    n1 = read_request('add note: sell Axis fund next year', ctx)
    assert n1 is not None and n1['kind'] == 'note' and 'sell Axis fund next year' in n1['body']
    n2 = read_request('add note: review tax report', ctx)
    assert n2 is not None and n2['kind'] == 'note' and 'review tax report' in n2['body']
    rep = read_request('generate tax report for FY26', ctx)
    assert rep is not None and rep['kind'] == 'report' and rep['member_unsure'] is False


_84_SENTENCES = [
    # 28 English
    ('add 10 gram 22k gold coin for Arjun ₹80,000', 'gold'),
    ('record SGB for Arjun ₹50,000 on 15 January 2026', 'gold'),
    ('add gold ETF for Arjun ₹25,000 on 3/11/2026', 'gold'),
    ('add gold fund for Arjun ₹15,000', 'gold'),
    ('add 2 tola 916 gold jewellery for Arjun ₹1.5 lakh', 'gold'),
    ('add flat in 400001 for Arjun ₹80 lakh in March 2026', 'property'),
    ('record plot for Arjun ₹30 lakh last month', 'property'),
    ('add family member Rohan brother', 'member'),
    ('add contact Suresh CA', 'contact'),
    ('add note: review ELSS lock-in', 'note'),
    ('add note: sell Axis fund next year', 'note'),
    ('remind me to pay LIC premium on 10 January', 'reminder'),
    ('remind me to sign the form tomorrow', 'reminder'),
    ('remind me every week to check portfolio', 'reminder'),
    ('remind me every year on 31 March to review tax', 'reminder'),
    ('add Dawn Equity to watchlist', 'watchlist'),
    ('watch when portfolio crosses 10 lakh', 'watch'),
    ('alert me when IT sector share goes above 25%', 'watch'),
    ('watch when Dawn Equity drops 5%', 'watch'),
    ('tell me when exit load on Dawn Equity ends', 'watch'),
    ('generate tax report for FY26', 'report'),
    ('generate journal report', 'report'),
    ('Delete my account', 'open'),
    ('change my phone number', 'open'),
    ('sign consent', 'open'),
    ('should I add gold', None),
    ("don't add gold", None),
    ('remove Dawn Equity from watchlist', None),
    # 28 Hindi (Devanagari)
    ('अर्जुन के लिए 10 ग्राम सोना सिक्का ₹80,000 जोड़ो', 'gold'),
    ('अर्जुन के लिए 2 तोला 22 कैरेट सोना गहने ₹1.5 लाख लिया', 'gold'),
    ('अर्जुन के लिए एसजीबी ₹50,000 जोड़ो', 'gold'),
    ('अर्जुन के लिए गोल्ड फंड ₹20,000 जोड़ो', 'gold'),
    ('अर्जुन के लिए फ्लैट ₹80 लाख मार्च 2026 जोड़ो', 'property'),
    ('अर्जुन के लिए मकान ₹50 लाख पिछले महीने लिया', 'property'),
    ('परिवार का सदस्य जोड़ो बहन', 'member'),
    ('संपर्क जोड़ो रमेश', 'contact'),
    ('नोट लिखो: अगले साल टैक्स प्लान करना है', 'note'),
    ('लिखो: म्यूचुअल फंड रिव्यू करना है', 'note'),
    ('15 जनवरी को एलआईसी प्रीमियम भरने की याद दिलाना', 'reminder'),
    ('हर हफ़्ते पोर्टफोलियो देखने की याद दिलाना', 'reminder'),
    ('हर महीने 5 तारीख को एसआईपी याद दिलाना', 'reminder'),
    ('हर साल 31 मार्च को टैक्स रिपोर्ट याद दिलाना', 'reminder'),
    ('डॉन इक्विटी को वॉचलिस्ट में जोड़ो', 'watchlist'),
    ('जब पोर्टफोलियो 10 लाख से ऊपर जाए तो नज़र रखो', 'watch'),
    ('जब डॉन इक्विटी 5% गिरे तो नज़र रखो', 'watch'),
    ('डॉन इक्विटी का एग्ज़िट लोड खत्म हो तो बताना', 'watch'),
    ('टैक्स रिपोर्ट बनाओ', 'report'),
    ('जर्नल रिपोर्ट बनाओ', 'report'),
    ('खाता हटाना है', 'open'),
    ('फ़ोन नंबर बदलना है', 'open'),
    ('सहमति देनी है', 'open'),
    ('क्या मैंने सोना जोड़ा?', None),
    ('कितना सोना लिया?', None),
    ('मत जोड़ो', None),
    ('सोना जोड़ना चाहिए क्या', None),
    ('डॉन इक्विटी को वॉचलिस्ट से हटाओ', None),
    # 28 Hinglish
    ('Arjun ke liye 10 gram 22k gold coin liya ₹80,000', 'gold'),
    ('kal Arjun ke liye ek tola gold bar liya ₹1,00,000', 'gold'),
    ('Arjun ke liye SGB liya ₹50,000', 'gold'),
    ('Arjun ke liye gold ETF jodo ₹30,000', 'gold'),
    ('Arjun ke liye flat liya 60 lakh pichle mahine', 'property'),
    ('Arjun ke liye plot jodo 400001 ₹25 lakh', 'property'),
    ('family member jodo sister Priya', 'member'),
    ('contact jodo CA Verma', 'contact'),
    ('likho: Axis fund next year review karna hai', 'note'),
    ('note: SIP date change karni hai', 'note'),
    ('har mahine 5 tarikh ko SIP yaad dilana', 'reminder'),
    ('har hafte portfolio check karne ka reminder lagao', 'reminder'),
    ('15 January 2027 ko LIC premium yaad dilana', 'reminder'),
    ('kal form sign karne ka yaad dilana', 'reminder'),
    ('Dawn Equity ko watchlist mein jodo', 'watchlist'),
    ('jab portfolio 10 lakh cross kare to watch lagao', 'watch'),
    ('jab IT sector share 25% se upar jaye alert lagao', 'watch'),
    ('jab Dawn Equity 5% gire to alert lagao', 'watch'),
    ('Dawn Equity ka exit load khatam ho to alert lagao', 'watch'),
    ('tax report banao', 'report'),
    ('journal report banao', 'report'),
    ('account delete karna hai', 'open'),
    ('phone number change karna hai', 'open'),
    ('consent dena hai', 'open'),
    ('gold add kiya kya', None),
    ('maine kitna gold liya?', None),
    ('mat jodo gold', None),
    ('Dawn Equity ko watchlist se hatao', None),
]


@pytest.mark.parametrize('sentence,expected_kind', _84_SENTENCES)
def test_84_sentences_en_hi_hinglish(family, sentence, expected_kind):
    db, user, arjun, meera = family
    if not db.scalar(select(Scheme.id).limit(1)):
        db.add(Scheme(name='Dawn Equity Direct Growth', amc_name='Dawn AMC', sebi_category='Flexi Cap', is_active=True, search_key='dawn equity direct growth'))
        db.commit()
    ctx = _ctx(db, user, memories={'mummy': meera.id}, today=date(2026, 12, 30))
    draft = read_request(sentence, ctx)
    if expected_kind is None:
        assert draft is None, sentence
    else:
        assert draft is not None, sentence
        assert draft['kind'] == expected_kind, sentence


def test_watchlist_already_on_list_and_bad_inputs(family):
    db, user, _, _ = family
    scheme = Scheme(name='Dawn Equity Direct Growth', amc_name='Dawn AMC', sebi_category='Flexi Cap', is_active=True, search_key='dawn equity direct growth')
    db.add(scheme)
    db.flush()
    db.add(UserWatchlist(user_id=user.id, scheme_id=scheme.id, added_at=datetime.now(timezone.utc), alerts=True))
    db.commit()

    handler = recipe.for_kind('watchlist')
    ctx = _ctx(db, user)
    preview = handler.preview(ctx, {'kind': 'watchlist', 'scheme_id': str(scheme.id), 'alerts': True})
    assert 'already_on_list' not in preview.draft
    assert any(b.type == 'sentence' for b in preview.blocks)
    steps = handler.do(ctx, preview)
    assert steps == []
    assert ctx.toast == TEXTS['job.watchlist.already_here']['en'][0].format(fund=scheme.name)

    with pytest.raises(MiraError) as exc1:
        handler.change_fields(ctx, {'kind': 'watchlist'}, {'scheme_id': 'not-a-uuid'})
    assert exc1.value.code == 'failed'
    with pytest.raises(MiraError) as exc2:
        handler.change_fields(ctx, {'kind': 'watchlist'}, {'alerts': 'maybe'})
    assert exc2.value.code == 'failed'


def test_member_never_offers_self_or_pan_and_undo_blocks_later_tables(family):
    db, user, _, _ = family
    ctx = _ctx(db, user)
    handler = recipe.for_kind('member')
    draft = handler.read(ctx, recipe.Source(kind='member', text='add family member'))
    preview = handler.preview(ctx, draft)
    keys = {f.key for f in preview.fields}
    assert 'pan' not in keys
    rel_field = next(f for f in preview.fields if f.key == 'relationship')
    assert 'self' not in {o.key for o in (rel_field.options or [])}
    with pytest.raises(MiraError):
        handler.change_fields(ctx, draft, {'relationship': 'self'})
    with pytest.raises(MiraError):
        handler.change_fields(ctx, draft, {'pan': 'ABCDE1234F'})

    # Create member via engine, then add a UserReminder and MiraWatch for them -> undo must block & name it.
    mem_job = engine.start(db, user, recipe.Source(kind='member'))
    mem_job = engine.change(db, user, mem_job.id, {'fields': {'name': 'Rohan', 'relationship': 'sibling'}})
    done_mem = engine.confirm(db, user, mem_job.id)
    assert done_mem.status == 'done'
    rohan = db.scalar(select(HouseholdMember).where(HouseholdMember.user_id == user.id, HouseholdMember.name == 'Rohan'))
    assert rohan is not None

    rem = UserReminder(user_id=user.id, member_id=rohan.id, title='Rohan SIP', next_on=date(2027, 1, 5))
    db.add(rem)
    db.commit()
    blocked_rem = engine.undo_job(db, user, mem_job.id)
    assert blocked_rem.status == 'done'
    assert 'Rohan SIP' in (blocked_rem.toast or '')

    db.delete(rem)
    watch = MiraWatch(user_id=user.id, member_id=rohan.id, skill_key='fund_value', inputs={}, condition={})
    db.add(watch)
    db.commit()
    blocked_watch = engine.undo_job(db, user, mem_job.id)
    assert blocked_watch.status == 'done'
    assert 'Rohan' in (blocked_watch.toast or '')


def test_pan_refused_in_all_actions(family):
    db, user, arjun, _ = family
    for kind in ('gold', 'property', 'member', 'contact', 'note', 'reminder', 'watchlist', 'watch', 'report'):
        with pytest.raises(MiraError) as exc:
            engine.start(db, user, recipe.Source(kind=kind, text='add ABCDE 1234 F'))
        assert exc.value.message == TEXTS['say.pan_refused']['en'][0]

        job = engine.start(db, user, recipe.Source(kind=kind))
        field_key = {
            'gold': 'name', 'property': 'name', 'member': 'name', 'contact': 'name',
            'note': 'body', 'reminder': 'title', 'watchlist': 'scheme_id', 'watch': 'sector', 'report': 'tax_year',
        }[kind]
        with pytest.raises(MiraError) as exc2:
            engine.change(db, user, job.id, {'fields': {field_key: 'abcde1234f'}})
        assert exc2.value.message == TEXTS['say.pan_refused']['en'][0]
        row = db.get(MiraJob, UUID(job.id))
        assert row is not None and 'abcde1234f' not in (row.preview_encrypted or '').lower()
        from app.services.mira.jobs import store
        unsealed = store.unseal(row.preview_encrypted) if row.preview_encrypted else {}
        assert 'abcde1234f' not in str(unsealed.get('preview', {}).get('draft', {})).lower()
        engine.cancel(db, user, job.id)


def test_reminder_and_watch_with_standin_modules(family, monkeypatch):
    db, user, arjun, _ = family
    created_reminders = []
    removed_reminders = []
    rem_mod = ModuleType('app.services.reminders_personal')
    rem_mod.create = lambda db, **kw: created_reminders.append(kw) or SimpleNamespace(id=uuid4())
    rem_mod.remove = lambda db, **kw: removed_reminders.append(kw)
    monkeypatch.setitem(sys.modules, 'app.services.reminders_personal', rem_mod)

    created_watches = []
    removed_watches = []
    watch_mod = ModuleType('app.services.mira.watches')
    watch_mod.create = lambda db, **kw: created_watches.append(kw) or SimpleNamespace(id=uuid4())
    watch_mod.remove = lambda db, **kw: removed_watches.append(kw)
    monkeypatch.setitem(sys.modules, 'app.services.mira.watches', watch_mod)

    # Reminder
    rem_job = engine.start(db, user, recipe.Source(kind='reminder', text='remind me on every 5th to check SIPs'))
    done_rem = engine.confirm(db, user, rem_job.id)
    assert done_rem.status == 'done'
    assert created_reminders[0]['repeat'] == 'monthly'
    undone_rem = engine.undo_job(db, user, rem_job.id)
    assert undone_rem.status == 'undone'
    assert len(removed_reminders) == 1

    # Watch
    watch_job = engine.start(db, user, recipe.Source(kind='watch', text='watch when portfolio drops 5% in a day'))
    done_watch = engine.confirm(db, user, watch_job.id)
    assert done_watch.status == 'done'
    assert created_watches[0]['kind'] == 'day_change'
    assert created_watches[0]['op'] == 'move'
    assert created_watches[0]['value'] == Decimal('5')
    undone_watch = engine.undo_job(db, user, watch_job.id)
    assert undone_watch.status == 'undone'
    assert len(removed_watches) == 1


def test_undo_each_kind(family, tmp_path, monkeypatch):
    db, user, arjun, _ = family
    scheme = Scheme(name='Dawn Equity Direct Growth', amc_name='Dawn AMC', sebi_category='Flexi Cap', is_active=True, search_key='dawn equity direct growth')
    db.add(scheme)
    db.add(TaxRuleRow(
        tax_class='equity_oriented',
        tax_year='2025-26',
        version_no=1,
        version_label='v1',
        effective_from=date(2025, 4, 1),
        status=TaxRuleStatus.ACTIVE,
    ))
    db.commit()

    # 1. gold (sentence -> change -> confirm -> check DB -> undo)
    gold_job = engine.start(db, user, recipe.Source(kind='gold', text='add 10 gram 22k gold coin for Arjun yesterday ₹80,000'))
    assert engine.confirm(db, user, gold_job.id).status == 'done'
    gold_row = db.scalar(select(Asset).where(Asset.user_id == user.id, Asset.asset_class == 'gold'))
    assert gold_row is not None
    assert engine.undo_job(db, user, gold_job.id).status == 'undone'
    assert db.scalar(select(func.count()).select_from(Asset).where(Asset.asset_class == 'gold')) == 0

    # 2. property
    prop_job = engine.start(db, user, recipe.Source(kind='property', text='add flat for Arjun in March 2026 ₹50 lakh'))
    prop_job = engine.change(db, user, prop_job.id, {'fields': {'pin': '400001'}})
    assert engine.confirm(db, user, prop_job.id).status == 'done'
    prop_row = db.scalar(select(Asset).where(Asset.user_id == user.id, Asset.asset_class == 'real_estate'))
    assert prop_row is not None
    assert engine.undo_job(db, user, prop_job.id).status == 'undone'
    assert db.scalar(select(func.count()).select_from(Asset).where(Asset.asset_class == 'real_estate')) == 0

    # 3. member
    mem_job = engine.start(db, user, recipe.Source(kind='member', text='add family member brother'))
    mem_job = engine.change(db, user, mem_job.id, {'fields': {'name': 'Rohan'}})
    assert engine.confirm(db, user, mem_job.id).status == 'done'
    assert db.scalar(select(HouseholdMember).where(HouseholdMember.user_id == user.id, HouseholdMember.name == 'Rohan')) is not None
    assert engine.undo_job(db, user, mem_job.id).status == 'undone'
    assert db.scalar(select(HouseholdMember).where(HouseholdMember.user_id == user.id, HouseholdMember.name == 'Rohan')) is None

    # 4. contact
    con_job = engine.start(db, user, recipe.Source(kind='contact', text='add CA contact'))
    con_job = engine.change(db, user, con_job.id, {'fields': {'name': 'Suresh'}})
    assert engine.confirm(db, user, con_job.id).status == 'done'
    con_row = db.scalar(select(Contact).where(Contact.user_id == user.id, Contact.deleted_at.is_(None)))
    assert con_row is not None and con_row.name == 'Suresh'
    assert engine.undo_job(db, user, con_job.id).status == 'undone'
    assert db.scalar(select(func.count()).select_from(Contact).where(Contact.user_id == user.id, Contact.deleted_at.is_(None))) == 0

    # 5. note
    note_job = engine.start(db, user, recipe.Source(kind='note', text='add note: Check ELSS lock-in'))
    assert engine.confirm(db, user, note_job.id).status == 'done'
    note_row = db.scalar(select(JournalNote).where(JournalNote.user_id == user.id, JournalNote.deleted_at.is_(None)))
    assert note_row is not None and 'Check ELSS lock-in' in note_row.title
    assert engine.undo_job(db, user, note_job.id).status == 'undone'
    assert db.scalar(select(func.count()).select_from(JournalNote).where(JournalNote.user_id == user.id, JournalNote.deleted_at.is_(None))) == 0

    # 6. watchlist
    wl_job = engine.start(db, user, recipe.Source(kind='watchlist', text='add Dawn Equity to my watchlist'))
    assert engine.confirm(db, user, wl_job.id).status == 'done'
    assert db.scalar(select(UserWatchlist).where(UserWatchlist.user_id == user.id, UserWatchlist.scheme_id == scheme.id)) is not None
    assert engine.undo_job(db, user, wl_job.id).status == 'undone'
    assert db.scalar(select(func.count()).select_from(UserWatchlist).where(UserWatchlist.user_id == user.id)) == 0

    # 7 & 8. reminder & watch (stand-in modules)
    created_rem, removed_rem = [], []
    rem_mod = ModuleType('app.services.reminders_personal')
    rem_mod.create = lambda db, **kw: created_rem.append(kw) or SimpleNamespace(id=uuid4())
    rem_mod.remove = lambda db, **kw: removed_rem.append(kw)
    monkeypatch.setitem(sys.modules, 'app.services.reminders_personal', rem_mod)

    created_w, removed_w = [], []
    watch_mod = ModuleType('app.services.mira.watches')
    watch_mod.create = lambda db, **kw: created_w.append(kw) or SimpleNamespace(id=uuid4())
    watch_mod.remove = lambda db, **kw: removed_w.append(kw)
    monkeypatch.setitem(sys.modules, 'app.services.mira.watches', watch_mod)

    rem_job = engine.start(db, user, recipe.Source(kind='reminder', text='remind me on every 5th to pay rent'))
    assert engine.confirm(db, user, rem_job.id).status == 'done'
    assert len(created_rem) == 1
    assert engine.undo_job(db, user, rem_job.id).status == 'undone'
    assert len(removed_rem) == 1

    w_job = engine.start(db, user, recipe.Source(kind='watch', text='watch when portfolio crosses 10 lakh'))
    assert engine.confirm(db, user, w_job.id).status == 'done'
    assert created_w[0]['kind'] == 'family_value' and created_w[0]['value'] == Decimal('1000000')
    assert engine.undo_job(db, user, w_job.id).status == 'undone'
    assert len(removed_w) == 1


def test_undo_reports(family, tmp_path, monkeypatch):
    try:
        import fcntl  # noqa: F401
    except ImportError:     # Windows has no file locks; the lock itself is tested on Linux
        monkeypatch.setitem(sys.modules, 'fcntl', SimpleNamespace(flock=lambda *a: None, lockf=lambda *a: None, LOCK_EX=2, LOCK_SH=1, LOCK_NB=4, LOCK_UN=8))
    db, user, _, _ = family
    db.add(TaxRuleRow(tax_class='equity_oriented', tax_year='2025-26', version_no=1, version_label='v1',
                      effective_from=date(2025, 4, 1), status=TaxRuleStatus.ACTIVE))
    db.commit()
    from app.config import settings
    import app.services.mira.jobs.report as report_mod
    monkeypatch.setattr(settings, 'export_lock_dir', str(tmp_path))
    monkeypatch.setattr(settings, 'export_job_dir', str(tmp_path / 'jobs'))
    monkeypatch.setattr(report_mod, '_dispatch_background', lambda *a, **kw: None)

    rep_j = engine.start(db, user, recipe.Source(kind='report', text='generate journal report'))
    assert engine.confirm(db, user, rep_j.id).status == 'done'
    assert engine.undo_job(db, user, rep_j.id).status == 'undone'

    rep_t = engine.start(db, user, recipe.Source(kind='report', text='generate tax report'))
    assert engine.confirm(db, user, rep_t.id).status == 'done'
    assert engine.undo_job(db, user, rep_t.id).status == 'undone'


@pytest.fixture
def funds(family):
    from app.models.reference import StockMaster
    db, user, arjun, meera = family
    db.add(Scheme(name='Dawn Equity Direct Growth', amc_name='Dawn AMC', sebi_category='Flexi Cap', is_active=True, search_key='dawn equity direct growth'))
    for isin, sector in (('INE000A01011', 'Information Technology'), ('INE000A01012', 'Financial Services'), ('INE000A01013', 'Healthcare')):
        db.add(StockMaster(isin=isin, name=isin, sector=sector, as_of_date=date(2026, 12, 1), source='test'))
    db.commit()
    return db, user, arjun, meera


@pytest.mark.parametrize('sentence', [
    'delete my reminder', 'reminder band karo', 'मेरा रिमाइंडर हटाओ', 'cancel my reminder for LIC',
    'Dawn Equity ko watchlist se hatao', 'maine sona liya tha kya', 'sona kab liya tha batao',
    'gold add karne ka tarika batao', 'tax report kab milegi', 'if I add gold will tax change',
    'I want to add gold later, not now', 'my watchlist', 'I have set a budget for my house', 'stop my LIC reminder',
])
def test_sentences_that_are_no_order(funds, sentence):
    db, user, _, _ = funds
    assert read_request(sentence, _ctx(db, user, today=date(2026, 12, 30))) is None


@pytest.mark.parametrize('sentence,amount', [
    ('add 5 gram gold coin for Arjun ₹74,999', '74999'), ('add 10 gram gold coin for Arjun ₹1,42,750', '142750'),
    ('add 1,500 gram gold bar for Arjun ₹1.5 crore', '15000000.0'), ('Arjun ke liye 10 gram sona ₹80,000 jodo', '80000'),
    ('अर्जुन के लिए 10 ग्राम सोना ₹80,000 जोड़ो', '80000'),
])
def test_amounts_are_never_cut_short(funds, sentence, amount):
    db, user, _, _ = funds
    draft = read_request(sentence, _ctx(db, user, today=date(2026, 12, 30)))
    assert Decimal(draft['amount_paid']) == Decimal(amount) and draft['purity_unsure'] is True


def test_weight_is_whole_or_asked(funds):
    db, user, _, _ = funds
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    assert Decimal(read_request('add 1,500 gram gold bar for Arjun', ctx)['quantity']) == 1500
    for sentence in ('add two gold coins of 10 gram each for Arjun', 'add 5 gram and 10 gram gold for Arjun'):
        assert read_request(sentence, ctx)['quantity'] is None


@pytest.mark.parametrize('sentence,kind,value,fund', [
    ('alert me when Dawn Equity drops 5%', None, None, True),
    ('jab Dawn Equity 5% gire to alert lagao', None, None, True),
    ('alert me when my portfolio drops 5%', 'day_change', '5', False),
    ('alert me when Dawn Equity crosses 2 lakh rupees', 'fund_value', '200000', True),
    ('alert me when Zzyzx Bluechip crosses 2 lakh', None, None, False),
    ('tell me when my portfolio crosses 50 lakh', 'family_value', '5000000', False),
    ('tell me when exit load on Dawn Equity ends', 'exit_load', None, True),
])
def test_a_named_fund_never_becomes_the_whole_portfolio(funds, sentence, kind, value, fund):
    db, user, _, _ = funds
    draft = read_request(sentence, _ctx(db, user, today=date(2026, 12, 30)))
    assert draft['watch_kind'] == kind and bool(draft['scheme_id']) is fund
    assert (Decimal(draft['value']) if draft['value'] else None) == (Decimal(value) if value else None)


@pytest.mark.parametrize('sentence,sector', [
    ('alert me when IT sector share goes above 25%', 'Information Technology'),
    ('alert me if my banking sector is above 30%', 'Financial Services'),
    ('alert me when unicorn sector goes above 25%', None),
])
def test_sector_is_one_we_know(funds, sentence, sector):
    db, user, _, _ = funds
    assert read_request(sentence, _ctx(db, user, today=date(2026, 12, 30)))['sector'] == sector


@pytest.mark.parametrize('sentence,repeat,unsure', [
    ('remind me every 2 weeks to check SIPs', 'none', True), ('remind me every 3 months to check SIPs', 'none', True),
    ('har do mahine SIP yaad dilana', 'none', True), ('remind me daily to check SIPs', 'none', True),
    ('har ek mahine SIP yaad dilana', 'monthly', False), ('remind me on every 5th to check SIPs', 'monthly', False),
])
def test_repeat_is_read_or_asked(funds, sentence, repeat, unsure):
    db, user, _, _ = funds
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    draft = read_request(sentence, ctx)
    assert (draft['repeat'], draft['repeat_unsure']) == (repeat, unsure)
    preview = recipe.for_kind('reminder').preview(ctx, {**draft, 'next_on': '2027-02-01'})
    assert next(f for f in preview.fields if f.key == 'repeat').unsure is unsure


def test_past_reminder_note_and_plain_sentences(funds):
    db, user, _, _ = funds
    ctx = _ctx(db, user, today=date(2026, 12, 30))
    past = read_request('remind me on 5 January 2025 to pay LIC', ctx)
    assert recipe.for_kind('reminder').preview(ctx, past).needs.key == 'next_on'
    assert read_request('note: call bank', ctx)['body'] == 'call bank'
    assert read_request('note: I paid 5000 a month', ctx)['kind'] == 'note'
    assert read_request('add contact Ramesh, needs my permission to call', ctx)['kind'] == 'contact'


def test_undo_when_it_was_deleted_in_settings(funds):
    from app.models.mira import UserReminder as Reminder
    db, user, _, _ = funds
    for text, model in (('remind me on 5 January 2099 to pay LIC', Reminder), ('alert me when my portfolio drops 5%', MiraWatch)):
        job = engine.start(db, user, recipe.Source(kind='reminder' if model is Reminder else 'watch', text=text))
        assert engine.confirm(db, user, job.id).status == 'done'
        db.delete(db.scalar(select(model)))
        db.commit()
        assert engine.undo_job(db, user, job.id).status == 'undone'


def test_a_watch_that_cannot_work_is_said_before_the_yes(funds):
    db, user, arjun, _ = funds
    job = engine.start(db, user, recipe.Source(kind='watch', text='tell me when exit load on Dawn Equity ends'))
    assert job.needs.key == 'member_id'
    job = engine.change(db, user, job.id, {'fields': {'member_id': str(arjun.id)}})
    assert job.status == 'needs' and job.needs.text == TEXTS['job.watch.cannot']['en'][0]
    assert db.scalar(select(func.count()).select_from(MiraWatch)) == 0


def test_the_bank_day_button_is_understood_as_a_reminder():
    from app.services.mira.jobs.say import _clean_reminder_title
    assert _clean_reminder_title('Remind me on 3 January 2027 that ₹65,300 leaves on 5 January 2027') == '₹65,300 leaves on 5 January 2027'
    assert _clean_reminder_title('3 जनवरी 2027 को याद दिलाना कि 5 जनवरी 2027 को ₹65,300 जाएँगे') == '5 जनवरी 2027 को ₹65,300 जाएँगे'


@pytest.mark.parametrize('sentence', [
    'Dawn Equity ko watchlist me daal do', 'Dawn Equity watchlist mein jod do', 'Dawn Equity को वॉचलिस्ट में डाल दो',
    'Dawn Equity को वॉचलिस्ट में शामिल करें', 'Dawn Equity को वॉचलिस्ट में डालिए', 'Dawn Equity को वॉचलिस्ट में जोड़ दीजिए', 'add Dawn Equity to my watchlist',
])
def test_watchlist_sentences_find_the_fund(funds, sentence):
    db, user, _, _ = funds
    draft = read_request(sentence, _ctx(db, user, today=date(2026, 12, 30)))
    assert draft['kind'] == 'watchlist' and db.get(Scheme, UUID(str(draft['scheme_id']))).name.startswith('Dawn Equity')
