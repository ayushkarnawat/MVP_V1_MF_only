"""Run 7c regression inputs; all services stay offline."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from sqlalchemy import event, select, func

from app.models.contacts import Contact
from app.models.journal import JournalNote
from app.models.mira import MiraJob, MiraJobStep
from app.models.reference import NavHistory
from app.models.user import HouseholdMember
from app.models.vault import VaultDocument
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine, recipe, store
from app.services.mira.jobs.say import read_request
from app.services.mira.order_check import read_order
from app.services.mira.picture_rows import mask_sensitive_digits, rows_to_table
from tests.services.mira.test_jobs_say import family
from tests.services.mira.test_jobs import setup
from tests.services.mira.test_papers_job import world, _pdf
from tests.services.mira.test_order_check import _make_family, _make_scheme
from tests.services.mira.test_statement_job import world as statement_world
from tests.services.mira.test_holdings_compare import portfolio_world


@pytest.mark.parametrize('phrase,grams', [
    ('saadhe teen tola', '40.8233'), ('साढ़े तीन तोला', '40.8233'),
    ('sava do tola', '26.24355'), ('paune do tola', '20.41165'),
    ('1/2 tola', '5.8319'), ('3½ tola', '40.8233'), ('3.5 tola', '40.8233'),
    ('aadha gram', '0.5'), ('dedh gram', '1.5'), ('dhai gram', '2.5'),
    ('सवा दो ग्राम', '2.25'), ('पौने दो ग्राम', '1.75'), ('आधा ग्राम', '0.5'),
    ('डेढ़ ग्राम', '1.5'), ('ढाई ग्राम', '2.5'), ('10 gram 500 mg', '10.5'),
])
def test_01_fraction_weight_does_not_leak_into_money(family, phrase, grams):
    db, user, _, _ = family
    draft = read_request(f'Arjun ke liye 22k sona ka sikka liya {phrase} 4 lakh mein 5 march 2024', engine.context(db, user))
    assert Decimal(draft['quantity']) == Decimal(grams).quantize(Decimal('0.0001'))
    assert Decimal(draft['amount_paid']) == Decimal('400000')
    job = engine.start(db, user, recipe.Source('gold', text=f'Arjun ke liye 22k sona ka sikka liya {phrase} 4 lakh mein 5 march 2024'))
    assert engine.confirm(db, user, job.id).status == 'done'


@pytest.mark.parametrize('text', [
    'bought 10 gram gold at ₹7,200 per gram', 'sona 10 gram liya 7200 rupees per gram',
    'bought 10 gram gold at 7200/g', 'bought 10 gram gold at 7200 प्रति ग्राम',
    'bought 10 gram gold at 7200 har gram', 'bought 1 tola gold at 7200 per tola',
    'bought 10 gram gold at ₹7200 per gm', 'bought 10 gram gold at ₹7200/gm',
])
def test_02_unit_price_is_not_total(family, text):
    db, user, _, _ = family
    draft = read_request(text, engine.context(db, user))
    assert draft['amount_paid'] is None or draft['amount_unsure']


def test_03_order_does_not_read_unconsented_journal(db_session, monkeypatch):
    import app.services.mira.order_check as orders
    user, _ = _make_family(db_session)
    scheme = _make_scheme(db_session)
    monkeypatch.setattr(orders, 'find_funds', lambda *a: SimpleNamespace(kind='one', options=[SimpleNamespace(key=str(scheme.id))]))
    monkeypatch.setattr(orders, 'load_status', lambda *a: SimpleNamespace(language='en', consent={'mira_journal': None}))
    def private(*a, **kw):
        pytest.fail('PRIVATE: selling to pay the hospital must never be read')
    monkeypatch.setattr(orders, 'search_notes', private)
    orders.check_order(db_session, user, fields={'action': 'buy', 'fund': 'Dawn Equity Direct Growth', 'amount': '500'})


@pytest.mark.parametrize('kind,key,value,want', [
    ('gold', 'amount_paid', '75,000', '75000'), ('gold', 'amount_paid', '₹75000', '75000'),
    ('gold', 'amount_paid', '1.42 lakh', '142000'), ('gold', 'quantity', '10 gram', '10'),
    ('property', 'purchase_price', '85,00,000', '8500000'), ('watch', 'value', '1.42 lakh', '142000'),
    ('holdings', 'row_0_value', '1.42 lakh', '142000'), ('holdings', 'row_0_units', 'ten', '10'),
    ('papers', 'amount_p', '1.42 lakh', '142000'),
])
def test_05_field_reader(family, kind, key, value, want):
    db, user, _, _ = family
    draft = {'rows': [{'fund': 'Dawn', 'units': '1', 'value': '1'}], 'documents': [{'id': 'p'}]}
    result = recipe.for_kind(kind).change_fields(engine.context(db, user), draft, {key: value})
    actual = result['rows'][0][key[6:]] if kind == 'holdings' else result['documents'][0]['amount'] if kind == 'papers' else result[key]
    assert Decimal(actual) == Decimal(want)


@pytest.mark.parametrize('kind,key', [('gold','amount_paid'), ('gold','quantity'), ('property','purchase_price'), ('watch','value')])
def test_05_unreadable_field_stays_unsure(family, kind, key):
    db, user, _, _ = family
    handler, ctx = recipe.for_kind(kind), engine.context(db, user)
    draft = handler.change_fields(ctx, {}, {key: 'perhaps a lot'})
    field = next(f for f in handler.preview(ctx, draft).fields if f.key == key)
    assert field.value == 'perhaps a lot' and field.unsure


@pytest.mark.parametrize('kind,model,fields', [
    ('note', JournalNote, {'title': 'Original note', 'body': 'Text'}),
    ('contact', Contact, {'name': 'Original contact', 'role': 'ca'}),
])
def test_06_undo_stops_after_edit(family, kind, model, fields):
    db, user, _, _ = family
    job = engine.start(db, user, recipe.Source(kind))
    engine.change(db, user, job.id, {'fields': fields})
    engine.confirm(db, user, job.id)
    item = db.scalar(select(model))
    if kind == 'note':
        item.title, item.version = 'Edited note', item.version + 1
    else:
        item.name, item.updated_at = 'Edited contact', datetime.now(timezone.utc) + timedelta(seconds=2)
    db.commit()
    result = engine.undo_job(db, user, job.id)
    assert result.status == 'done'
    assert ('Edited note' if kind == 'note' else 'Edited contact') in result.toast
    assert item.deleted_at is None


def test_07_report_undo_after_export_receipt_expires(world, monkeypatch):
    from contextlib import contextmanager
    from app.api import reports
    from app.services.export import jobs
    from app.services.mira.jobs import report
    from app.services.vault.documents import save_report
    import app.db.session as sessions
    db, user, me, _ = world
    receipt = {}
    doc_ids = []
    monkeypatch.setattr(reports, '_create', lambda *a: ('export-example', {'which':'all','filter':{}}))
    async def render(*args):
        doc = save_report(db, user_id=user.id, member_ids=[me.id], kind='journal', params={}, pdf=_pdf('Journal Report'), title='Journal report')
        db.commit()
        doc_ids.append(doc.id)
        receipt.update(status='ready', saved_document_id=str(doc.id))
    monkeypatch.setattr(reports, 'run_document', render)
    monkeypatch.setattr(jobs, 'read_job', lambda *a: receipt or None)
    @contextmanager
    def session():
        yield db
    monkeypatch.setattr(sessions, 'SessionLocal', session)
    class Thread:
        def __init__(self, target, **kw):
            self.target = target
        def start(self):
            self.target()
    monkeypatch.setattr(report.threading, 'Thread', Thread)
    job = engine.start(db, user, recipe.Source('report'))
    engine.change(db, user, job.id, {'fields':{'report_kind':'journal'}})
    engine.confirm(db, user, job.id)
    assert doc_ids
    receipt.clear()  # export retention has elapsed
    assert engine.undo_job(db, user, job.id).status == 'undone'
    assert db.get(VaultDocument, doc_ids[0]).deleted_at is not None


def test_07_unknown_report_does_not_claim_undone(family, monkeypatch):
    from app.services.export import jobs
    db, user, _, _ = family
    monkeypatch.setattr(jobs, 'read_job', lambda *a: None)
    monkeypatch.setattr(jobs, 'request_cancel', lambda *a: None)
    with pytest.raises(MiraError, match='failed'):
        recipe.for_kind('report').undo(engine.context(db, user), recipe.StepDone('report_job', 'expired-report', None))


@pytest.mark.parametrize('lines,kind', [
    (['Invest','Dawn Equity Direct Growth','One time','₹500','Exit load: 1% on redemption within 1 year','Invest now'], 'buy'),
    (['Redeem','Dawn Equity Direct Growth','Amount ₹5,000','Your SIP in this fund will continue'], 'sell'),
])
def test_08_heading_beats_small_print(lines, kind):
    assert read_order(lines).kind == kind


def test_08_conflicting_actions_ask():
    assert 'action' in read_order(['Buy', 'Redeem', 'Dawn Equity', '₹500']).unsure


def test_08_sheet_marks_conflicting_action_unsure(family):
    from app.services.mira.order_check import check_order
    db, user, _, _ = family
    sheet = check_order(db, user, lines=['Buy','Redeem','Dawn Equity','₹500'])
    assert next(f for f in sheet.fields if f.key == 'action').unsure


@pytest.mark.parametrize('promised,found,kind,status', [
    ('Invest now and earn 12.5% returns in 3 years.', 'The fund gave 12.1% returns in 3 years.', 'past_returns','differs'),
    ('12% guaranteed for 5 years', 'Guaranteed return 12% per annum', 'guaranteed','waiting'),
    ('१२% guaranteed', 'Guaranteed return 12%', 'guaranteed','matches'),
    ('12% guaranteed', 'Guaranteed for 12 years', 'guaranteed','waiting'),
    ('12% guaranteed for 3 years', 'Guaranteed return 12% for 5 years', 'guaranteed','differs'),
])
def test_09_compare_like_figures(monkeypatch, promised, found, kind, status):
    from app.services.mira import promises
    monkeypatch.setattr(promises, '_vault_pages', lambda *a: [(1, found)])
    result, actual = promises._compare_with_vault(None, None, uuid4(), kind, promised)
    assert actual == status
    assert result['text'] == found


@pytest.mark.parametrize('text,amount', [
    ('bought gold coin 2 gram for ₹18k yesterday','18000'),
    ('add gold for 22k, 3 gram','22000'),
])
def test_10_price_is_not_purity(family, text, amount):
    db, user, _, _ = family
    draft = read_request(text, engine.context(db, user))
    assert draft['purity_unsure']
    assert Decimal(draft['amount_paid']) == Decimal(amount)


def test_10_two_purities_do_not_become_money(family):
    db, user, _, _ = family
    draft = read_request('bought 22k gold coin 10 gram and 18k 5 gram for ₹1,20,000 yesterday', engine.context(db, user))
    assert draft['purity_unsure']
    assert Decimal(draft['amount_paid']) == Decimal('120000')


@pytest.mark.parametrize('status', ['done', 'undone'])
def test_11_missing_picture_is_not_zero(family, status):
    from app.services.mira.compare_app import compare_sheet
    db, user, _, _ = family
    row = MiraJob(user_id=user.id, kind='holdings', status=status)
    db.add(row)
    db.commit()
    for key in (str(row.id), None):
        with pytest.raises(MiraError, match='not_found'):
            compare_sheet(db, user, id=key)


@pytest.mark.parametrize('kind,model,fields', [
    ('note', JournalNote, {'title':'A note'}), ('contact', Contact, {'name':'A contact','role':'ca'}),
    ('member', HouseholdMember, {'name':'New person','relationship':'parent'}),
])
def test_12_manual_removal_counts_as_undo(family, kind, model, fields):
    db, user, _, _ = family
    job = engine.start(db, user, recipe.Source(kind))
    engine.change(db, user, job.id, {'fields': fields})
    engine.confirm(db, user, job.id)
    step = db.scalar(select(MiraJobStep).where(MiraJobStep.job_id == UUID(job.id)))
    item = db.get(model, UUID(step.target_id))
    if kind == 'member':
        db.delete(item)
    else:
        item.deleted_at = datetime.now(timezone.utc)
    db.commit()
    assert engine.undo_job(db, user, job.id).status == 'undone'


def test_13_failed_commit_removes_paper_blobs(world, monkeypatch, tmp_path):
    from app.services.mira.jobs import papers
    db, user, me, _ = world
    monkeypatch.setattr(papers, '_has_vault_permission', lambda *a: True)
    job = engine.start(db, user, recipe.Source('papers', [recipe.Upload('policy.pdf', _pdf('Life Insurance Policy', 'Policyholder: Invented Owner'))]))
    engine.change(db, user, job.id, {'person': str(me.id)})
    original, calls = db.commit, []
    def commit():
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError('commit failed')
        return original()
    monkeypatch.setattr(db, 'commit', commit)
    with pytest.raises(RuntimeError, match='commit failed'):
        engine.confirm(db, user, job.id)
    assert not list((tmp_path / 'vault').rglob('*.enc'))
    assert not [p for p in (tmp_path / 'vault').rglob('*') if p.is_file()]
    assert db.scalar(select(func.count()).select_from(VaultDocument)) == 0


def test_14_spaced_pan_mask():
    assert '1234' not in mask_sensitive_digits('PAN ABCDE 1234 F')
    assert '1 2 3 4' not in mask_sensitive_digits('PAN A B C D E 1 2 3 4 F')


@pytest.mark.parametrize('lines', [['Enter the code', '482 911'], ['Verify your payment','4 8 2 9 1 1']])
def test_14_spaced_code_is_payment(lines):
    assert read_order(lines).kind == 'payment'


@pytest.mark.parametrize('text', ['note: call 9876543210 with card 4111 1111 1111 1111', 'remind me tomorrow to call 9876543210'])
def test_14_title_masks_private_numbers(family, text):
    db, user, _, _ = family
    draft = read_request(text, engine.context(db, user))
    assert '9876543210' not in draft['title']
    assert '4111' not in draft['title']


def test_14_statement_filename_masked(statement_world):
    db, user, _, _, statement, _, Source, Upload, _, data = statement_world
    ctx = engine.context(db, user)
    draft = statement.recipe.read(ctx, Source('statement', [Upload('ABCDE1234K_9876543210_CAS.pdf', data)]))
    assert 'ABCDE1234K' not in draft['documents'][0]['name']
    assert '9876543210' not in draft['documents'][0]['name']


def test_15_financial_year_asks_month(family):
    db, user, _, _ = family
    draft = read_request('bought flat in 2011-12 for 85 lakh', engine.context(db, user))
    assert draft['date_unsure']


@pytest.mark.parametrize('row', [{'picture':'abc'}, {'picture':{}}, {'picture':float('inf')}, {'box':['x',0,1,2]}, {'box':{}}, {'box':[0,0,float('inf'),2]}])
@pytest.mark.parametrize('target', ['papers','holdings'])
def test_15_bad_picture_metadata_is_bad_file(family, row, target):
    db, user, _, _ = family
    with pytest.raises(MiraError, match='bad_file'):
        recipe.for_kind(target).read(engine.context(db, user), recipe.Source(target, rows=[{'text':'Dawn Equity', **row}]))


def test_15_statement_fingerprint_does_not_load_full_nav(statement_world):
    db, user, _, _, statement, _, _, _, _, _ = statement_world
    queries = []
    def observe(conn, cursor, sql, params, context, many):
        if 'nav_history' in sql.lower():
            queries.append(sql.lower())
    event.listen(db.get_bind(), 'before_cursor_execute', observe)
    try:
        statement._fingerprint(engine.context(db, user), [])
    finally:
        event.remove(db.get_bind(), 'before_cursor_execute', observe)
    assert queries and all('count(' in q or 'max(' in q or ' between ' in q for q in queries)


def test_16_long_do_cannot_be_claimed_twice(setup, monkeypatch):
    db, user, _, _, _, handler = setup
    clock = [datetime.now(timezone.utc)]
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
    monkeypatch.setattr(engine, 'datetime', Clock)
    job = engine.start(db, user, recipe.Source('gold'))
    original = handler.do
    def slow(ctx, preview):
        clock[0] += timedelta(minutes=6)
        assert engine.get(db, user, job.id).status == 'ready'
        assert engine.expire_waiting(db, now=clock[0] + timedelta(days=2)) == 0
        monkeypatch.setattr(engine, 'sleep', lambda *a: None)
        with pytest.raises(MiraError, match='busy'):
            engine.confirm(db, user, job.id)
        return original(ctx, preview)
    monkeypatch.setattr(handler, 'do', slow)
    assert engine.confirm(db, user, job.id).status == 'done'
    assert db.scalar(select(func.count()).select_from(MiraJobStep)) == 1
    assert engine.undo_job(db, user, job.id).status == 'undone'


def test_17_listing_never_decrypts_waiting_files(setup, monkeypatch):
    db, user, _, _, _, _ = setup
    job = engine.start(db, user, recipe.Source('gold', files=[recipe.Upload('coin.pdf', b'large file')]))
    original = store.unseal
    def unseal(value):
        payload = original(value)
        assert not payload.get('source', {}).get('files'), 'List decrypted waiting files'
        return payload
    monkeypatch.setattr(store, 'unseal', unseal)
    assert [item.id for item in engine.list_jobs(db, user)] == [job.id]


def test_17_sixth_waiting_task_refused(setup):
    db, user, _, _, _, _ = setup
    for _ in range(5):
        engine.start(db, user, recipe.Source('gold'))
    with pytest.raises(MiraError, match='busy'):
        engine.start(db, user, recipe.Source('gold'))


@pytest.mark.parametrize('typed', ['75,000', '₹75000', '1.42 lakh'])
def test_05_gold_change_and_yes(family, typed):
    db, user, _, _ = family
    job = engine.start(db, user, recipe.Source('gold', text='add 10 gram 22k gold coin for Arjun yesterday'))
    edited = engine.change(db, user, job.id, {'fields': {'amount_paid': typed, 'quantity':'10 gram'}})
    assert edited.status == 'ready'
    assert engine.confirm(db, user, job.id).status == 'done'


def test_12_renamed_member_is_kept(family):
    db, user, _, _ = family
    job = engine.start(db, user, recipe.Source('member'))
    engine.change(db, user, job.id, {'fields':{'name':'New person','relationship':'parent'}})
    engine.confirm(db, user, job.id)
    step = db.scalar(select(MiraJobStep).where(MiraJobStep.job_id == UUID(job.id)))
    member = db.get(HouseholdMember, UUID(step.target_id))
    member.name = 'Edited person'
    db.commit()
    result = engine.undo_job(db, user, job.id)
    assert result.status == 'done' and 'Edited person' in result.toast
    assert db.get(HouseholdMember, member.id) is not None


@pytest.mark.parametrize('kind', ['note','reminder'])
def test_14_edited_title_uses_same_masker(family, kind):
    db, user, _, _ = family
    draft = recipe.for_kind(kind).change_fields(engine.context(db, user), {}, {'title':'Call 9876543210'})
    assert '9876543210' not in draft['title']


def test_15_fingerprint_tracks_count_latest_date_and_price(portfolio_world):
    from app.services.mira.jobs.statement import _fingerprint
    db, user, _, _ = portfolio_world
    ctx = engine.context(db, user)
    price = db.scalar(select(NavHistory).order_by(NavHistory.date.desc()))
    first = _fingerprint(ctx, [])
    price.nav += Decimal('1')
    db.commit()
    second = _fingerprint(ctx, [])
    assert first != second
    db.add(NavHistory(scheme_id=price.scheme_id, date=date(2020,1,1), nav=Decimal('1')))
    db.commit()
    third = _fingerprint(ctx, [])
    assert third != second
    db.add(NavHistory(scheme_id=price.scheme_id, date=date(2026,12,21), nav=price.nav))
    db.commit()
    assert _fingerprint(ctx, []) != third


def test_11_auto_compare_skips_removed_latest_picture(family):
    from app.services.mira.compare_app import compare_sheet
    db, user, _, _ = family
    old = MiraJob(user_id=user.id, kind='holdings', status='ready', created_at=datetime.now(timezone.utc)-timedelta(hours=1))
    engine._save(old, {}, recipe.Preview(draft={'rows':[{'fund':'Dawn Equity','value':'5000'}]}, fingerprint='example'))
    db.add_all([old, MiraJob(user_id=user.id, kind='holdings', status='done')])
    db.commit()
    assert compare_sheet(db, user).id == str(old.id)


def test_05_compound_amount_field_uses_sentence_reader(family):
    db, user, _, _ = family
    draft = recipe.for_kind('gold').change_fields(engine.context(db, user), {}, {'amount_paid':'एक लाख पचास हजार'})
    assert draft['amount_paid'] == '150000' and not draft['amount_unsure']


def test_14_ordinary_words_and_money_are_not_a_spaced_pan():
    assert mask_sensitive_digits('I paid 5000 a month') == 'I paid 5000 a month'


def test_13_second_paper_failure_removes_first_file(world, monkeypatch, tmp_path):
    from app.services.mira.jobs import papers
    db, user, me, _ = world
    monkeypatch.setattr(papers, '_has_vault_permission', lambda *a: True)
    uploads = [recipe.Upload('one.pdf', _pdf('Life Insurance Policy', 'First policy')),
               recipe.Upload('two.pdf', _pdf('Life Insurance Policy', 'Second policy'))]
    job = engine.start(db, user, recipe.Source('papers', uploads))
    engine.change(db, user, job.id, {'fields':{f'person_{paper.id}':str(me.id) for paper in job.papers}})
    original, count = papers.file_document, []
    def fail_second(*args, **kwargs):
        count.append(1)
        if len(count) == 2:
            raise RuntimeError('second paper failed')
        return original(*args, **kwargs)
    monkeypatch.setattr(papers, 'file_document', fail_second)
    with pytest.raises(RuntimeError, match='second paper failed'):
        engine.confirm(db, user, job.id)
    assert db.scalar(select(func.count()).select_from(VaultDocument)) == 0
    assert not [p for p in (tmp_path / 'vault').rglob('*') if p.is_file()]
