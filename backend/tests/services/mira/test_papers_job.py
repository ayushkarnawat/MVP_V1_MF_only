from datetime import date, datetime, timezone
from io import BytesIO
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import AppSetting
from app.models.enums import Relationship
from app.models.journal import JournalNote
from app.models.mira import MiraJob
from app.models.user import HouseholdMember, User
from app.models.vault import VaultDocument
from app.services.import_.crypto import encrypt_pan, hash_pan
from app.services.legal.consent import ConsentEvidence
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine, store
from app.services.mira.jobs.recipe import Source, Upload
from app.services.mira.sorter import choose_kind, sort_paper
from app.services.settings import clear_settings_cache
from app.services.stored_objects import storage as vault_storage
from app.services.vault import consent as vault_consent
from app.services.vault.documents import file_document, stream_document


def _pdf(*lines: str, password: str | None = None) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=600, height=800)
    font = DictionaryObject({
        NameObject('/Type'): NameObject('/Font'),
        NameObject('/Subtype'): NameObject('/Type1'),
        NameObject('/BaseFont'): NameObject('/Helvetica'),
    })
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
    content = DecodedStreamObject()
    content.set_data(('BT /F1 10 Tf 40 750 Td ' + ' 0 -20 Td '.join(f'({line}) Tj' for line in lines) + ' ET').encode())
    page[NameObject('/Contents')] = writer._add_object(content)
    if password:
        writer.encrypt(password)
    data = BytesIO()
    writer.write(data)
    return data.getvalue()


_TINY_PNG = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xdcD\x74\x06\x00\x00\x00\x00IEND\xaeB`\x82'


@pytest.fixture
def world(db_session, monkeypatch, tmp_path):
    db = db_session
    user = User(phone_number='9000000301', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    me = HouseholdMember(
        user_id=user.id,
        name='Invented Owner',
        relationship=Relationship.SELF,
        created_at=datetime.now(timezone.utc),
        pan_encrypted=encrypt_pan('ABCDE1234K'),
        pan_lookup_hash=hash_pan('ABCDE1234K'),
    )
    meera = HouseholdMember(
        user_id=user.id,
        name='Meera Example',
        relationship=Relationship.SPOUSE,
        created_at=datetime.now(timezone.utc),
        pan_encrypted=encrypt_pan('BXQPS5678L'),
        pan_lookup_hash=hash_pan('BXQPS5678L'),
    )
    db.add_all([me, meera])
    admin = AdminUser(email='admin@example.com', name='Admin', role='owner', status='active')
    db.add(admin)
    db.flush()
    db.add(ContentVersion(
        kind='consent', key='vault_storing', version=1,
        body={'text': 'Vault storing consent'}, status='published',
        effective_from=date(2026, 1, 1), created_by=admin.id,
    ))
    db.flush()
    vault_consent.give(
        db, user_id=user.id, key='vault_storing', version='1',
        evidence=ConsentEvidence(None, None, None, None), now=datetime.now(timezone.utc),
    )
    db.commit()
    clear_settings_cache()
    monkeypatch.setattr(vault_storage.vault_file_storage, '_base_dir', tmp_path / 'vault')
    return db, user, me, meera


def test_twelve_papers_of_the_mockup(world):
    db, user, me, _ = world
    policy_bytes = _pdf('Life Insurance Policy', 'PAN: ABCDE1234K', 'Policyholder: Invented Owner')
    uploads = [
        Upload('policy.pdf', policy_bytes),
        Upload('jewellery.pdf', _pdf('Jewellery Bill', '22K Gold Hallmark', 'PAN: ABCDE1234K')),
        Upload('deed.pdf', _pdf('Sale Deed', 'Sub-Registrar', 'PAN: ABCDE1234K')),
        Upload('fd.pdf', _pdf('Fixed Deposit Receipt', 'Maturity Date: 01-Jan-2028', 'PAN: ABCDE1234K')),
        Upload('nominee.pdf', _pdf('Nomination Registration', 'Nominee Letter', 'PAN: ABCDE1234K')),
        Upload('gains.pdf', _pdf('Capital Gains Report', 'STCG LTCG', 'PAN: ABCDE1234K')),
        Upload('loan.pdf', _pdf('Home Loan Statement', 'EMI Principal Outstanding', 'PAN: ABCDE1234K')),
        Upload('rent.pdf', _pdf('Rent Agreement', 'Monthly Rent', 'PAN: ABCDE1234K')),
        # 9th ready paper has no PAN so it asks whose paper it is before filing.
        Upload('demat.pdf', _pdf('NSDL Demat Statement', 'DP ID: IN300123')),
        # 3 left out: duplicate, unreadable/empty photo, photo of something else
        Upload('policy-copy.pdf', policy_bytes),
        Upload('blank.png', _TINY_PNG, 'image/png'),
        Upload('menu.pdf', _pdf('Lunch Menu', 'Masala Dosa')),
    ]
    job = engine.start(db, user, Source('papers', uploads))
    assert len(job.papers) == 12
    assert sum(1 for p in job.papers if p.place == 'left_out') == 3
    assert sum(1 for p in job.papers if p.place == 'question') == 1
    assert sum(1 for p in job.papers if p.place == 'vault') == 8
    assert job.status == 'needs'
    assert job.needs is not None and job.needs.kind == 'person'
    answered = engine.change(db, user, job.id, {'person': str(me.id)})
    assert answered.status == 'ready'
    assert sum(1 for p in answered.papers if p.place == 'vault') == 9


def test_same_file_twice_is_left_out(world):
    db, user, _, _ = world
    data = _pdf('Life Insurance Policy', 'PAN: ABCDE1234K')
    job = engine.start(db, user, Source('papers', [Upload('p1.pdf', data), Upload('p2.pdf', data)]))
    assert len(job.papers) == 2
    assert job.papers[0].place == 'vault'
    assert job.papers[1].place == 'left_out'
    assert 'twice' in job.papers[1].note.lower()


def test_unsure_person_is_a_question_never_a_guess(world):
    db, user, me, meera = world
    job = engine.start(db, user, Source('papers', [Upload('policy.pdf', _pdf('Life Insurance Policy', 'Sum Assured 500000'))]))
    assert job.status == 'needs'
    assert job.needs is not None and job.needs.kind == 'person'
    assert {opt.key for opt in job.needs.options} == {str(me.id), str(meera.id)}
    assert job.papers[0].place == 'question'
    assert job.papers[0].person is None


def test_one_bad_file_does_not_stop_the_rest(world):
    db, user, _, _ = world
    uploads = [
        Upload('corrupt.pdf', b'not-a-real-pdf-at-all', 'application/pdf'),
        Upload('policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K')),
    ]
    job = engine.start(db, user, Source('papers', uploads))
    assert len(job.papers) == 2
    assert job.papers[0].place == 'left_out'
    assert job.papers[1].place == 'vault'
    assert job.status == 'ready'


def test_amount_in_hindi_digits(world):
    db, user, me, _ = world
    uploads = [Upload('bill.png', _TINY_PNG, 'image/png')]
    rows = [{'name': 'bill.png', 'text': 'Jewellery Bill 22K Gold ₹१,००,०००'}]
    job = engine.start(db, user, Source('papers', uploads, rows=rows))
    job = engine.change(db, user, job.id, {'person': str(me.id)})
    assert len(job.fields) == 1
    assert job.fields[0].value == '100000'
    assert job.fields[0].unsure is True
    assert job.status == 'needs'
    assert job.needs is not None and job.needs.kind == 'field'
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)
    confirmed = engine.change(db, user, job.id, {'fields': {job.fields[0].key: '100000'}})
    assert confirmed.status == 'ready'
    assert confirmed.fields[0].unsure is False


def test_yes_files_only_ready_ones_and_undo_takes_all_back(world):
    db, user, _, _ = world
    uploads = [
        Upload('policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K')),
        Upload('cas.pdf', _pdf('Consolidated Account Statement', 'CAMS', 'PAN: ABCDE1234K')),
        Upload('blank.png', _TINY_PNG, 'image/png'),
    ]
    job = engine.start(db, user, Source('papers', uploads))
    assert [p.place for p in job.papers] == ['vault', 'portfolio', 'left_out']
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    assert done.can_undo is True
    filed = db.query(VaultDocument).filter(VaultDocument.user_id == user.id, VaultDocument.deleted_at.is_(None)).all()
    assert len(filed) == 1
    assert filed[0].title == 'policy.pdf'
    undone = engine.undo_job(db, user, job.id)
    assert undone.status == 'undone'
    remaining = db.query(VaultDocument).filter(VaultDocument.user_id == user.id, VaultDocument.deleted_at.is_(None)).all()
    assert remaining == []


def test_eleventh_minute_page_reload_finds_the_job_again(world):
    db, user, _, _ = world
    started = engine.start(db, user, Source('papers', [Upload('policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K'))]))
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[consented_user] = lambda: user
    try:
        response = TestClient(app).get('/mira/jobs')
        assert response.status_code == 200
        items = response.json()
        assert any(item['id'] == started.id and item['kind'] == 'papers' and item['status'] == 'ready' for item in items)
    finally:
        app.dependency_overrides.clear()


def test_demat_cas_is_statement_never_filed(world):
    db, user, _, _ = world
    uploads = [
        Upload('nsdl_cas.pdf', _pdf('Consolidated Account Statement', 'NSDL Demat Account', 'PAN: ABCDE1234K')),
        Upload('policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K')),
    ]
    job = engine.start(db, user, Source('papers', uploads))
    assert job.papers[0].place == 'portfolio'
    assert 'statement' in job.papers[0].note.lower()
    assert any(b.type == 'next' and any(item.do.kind == 'open' and item.do.href == '/import' for item in b.items) for b in job.blocks)
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    filed = db.query(VaultDocument).filter(VaultDocument.user_id == user.id, VaultDocument.deleted_at.is_(None)).all()
    assert [d.title for d in filed] == ['policy.pdf']


def test_too_big_for_vault_setting_and_refused_by_file_document(world):
    db, user, me, _ = world
    db.add(AppSetting(key='vault.upload_max_mb', value=1, effective_from=date(2020, 1, 1), set_by='test', approved_by='test', reason='test'))
    db.commit()
    clear_settings_cache()
    dup_bytes = _pdf('Life Insurance Policy', 'PAN: ABCDE1234K', 'Policyholder: Invented Owner')
    file_document(
        db, user_id=user.id, data=dup_bytes, name='existing.pdf', mime='application/pdf',
        kind='other', source='upload', member_id=me.id, title='existing.pdf',
    )
    db.commit()
    big_bytes = _pdf('Life Insurance Policy', 'PAN: ABCDE1234K') + (b' ' * (1024 * 1024 + 50))
    uploads = [
        Upload('huge.pdf', big_bytes),
        Upload('dup.pdf', dup_bytes),
        Upload('good.pdf', _pdf('Rent Agreement', 'Monthly Rent', 'PAN: ABCDE1234K')),
    ]
    job = engine.start(db, user, Source('papers', uploads))
    assert job.papers[0].place == 'left_out'
    assert '1 MB' in job.papers[0].note
    assert job.papers[1].place == 'left_out'
    assert "couldn't save" in job.papers[1].note.lower() or "couldn’t save" in job.papers[1].note.lower()
    assert job.papers[2].place == 'vault'
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    clear_settings_cache()


def test_vault_permission_needed_first(db_session, monkeypatch, tmp_path):
    db = db_session
    user = User(phone_number='9000000399', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    db.add(HouseholdMember(
        user_id=user.id, name='No Consent', relationship=Relationship.SELF,
        created_at=datetime.now(timezone.utc),
        pan_encrypted=encrypt_pan('ABCDE1234K'), pan_lookup_hash=hash_pan('ABCDE1234K'),
    ))
    db.commit()
    monkeypatch.setattr(vault_storage.vault_file_storage, '_base_dir', tmp_path / 'vault')
    job = engine.start(db, user, Source('papers', [Upload('policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K'))]))
    assert job.status == 'needs'
    assert any(b.type == 'next' and any(item.do.kind == 'open' and item.do.href == '/vault' for item in b.items) for b in job.blocks)
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)


def test_file_names_and_titles_masked(world):
    db, user, _, _ = world
    uploads = [Upload('ABCDE1234K_policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K'))]
    job = engine.start(db, user, Source('papers', uploads))
    assert 'ABCDE1234K' not in job.papers[0].name
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    filed = db.query(VaultDocument).filter(VaultDocument.user_id == user.id, VaultDocument.deleted_at.is_(None)).one()
    assert 'ABCDE1234K' not in filed.title


def test_sorter_word_order_and_whole_words():
    assert sort_paper(None, ['Life Insurance Policy', 'Nominee: Meera']).kind == 'policy'
    assert sort_paper(None, ['Premium member benefits']).place == 'left_out'
    assert sort_paper(None, ['Public notice']).place == 'left_out'


def test_picture_index_and_fileless_note(world):
    db, user, me, _ = world
    rows = [
        {'picture': 0, 'text': 'Life Insurance Policy ABCDE1234K'},
        {'picture': 1, 'text': 'Rent Agreement Monthly Rent'},
    ]
    src = Source('papers', rows=rows)
    job = engine.start(db, user, src)
    assert src.rows == []
    assert len(job.papers) == 2
    job = engine.change(db, user, job.id, {'fields': {f'person_{job.papers[0].id}': str(me.id), f'person_{job.papers[1].id}': str(me.id)}})
    done = engine.confirm(db, user, job.id)
    assert done.status == 'done'
    notes = db.query(JournalNote).filter(JournalNote.user_id == user.id, JournalNote.deleted_at.is_(None)).all()
    assert len(notes) == 2
    assert all('ABCDE1234K' not in n.body_text for n in notes)


def test_bytes_stored_once_in_job(world):
    db, user, _, _ = world
    job = engine.start(db, user, Source('papers', [Upload('policy.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K'))]))
    stored = db.get(MiraJob, UUID(job.id))
    draft_docs = store.unseal(stored.preview_encrypted)['preview']['draft']['documents']
    assert 'data' not in draft_docs[0]
    assert draft_docs[0]['file_index'] == 0


def test_undo_gone_and_changed_papers(world):
    db, user, _, meera = world
    uploads = [
        Upload('p1.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K')),
        Upload('p2.pdf', _pdf('Rent Agreement', 'Monthly Rent', 'PAN: ABCDE1234K')),
    ]
    job = engine.start(db, user, Source('papers', uploads))
    done = engine.confirm(db, user, job.id)
    docs = db.query(VaultDocument).filter(VaultDocument.user_id == user.id).order_by(VaultDocument.title).all()
    docs[0].deleted_at = datetime.now(timezone.utc)
    docs[1].member_id = meera.id
    db.commit()
    blocked = engine.undo_job(db, user, done.id)
    assert blocked.status == 'done'
    assert docs[1].title in (blocked.toast or '')


def test_choose_kind():
    holdings_rows = [
        {'text': 'Fund', 'x': 10, 'y': 10, 'w': 80, 'h': 20},
        {'text': 'Current Value', 'x': 200, 'y': 10, 'w': 80, 'h': 20},
        {'text': 'Alpha Fund', 'x': 10, 'y': 40, 'w': 80, 'h': 20},
        {'text': '10000', 'x': 200, 'y': 40, 'w': 80, 'h': 20},
        {'text': 'Beta Fund', 'x': 10, 'y': 70, 'w': 80, 'h': 20},
        {'text': '5000', 'x': 200, 'y': 70, 'w': 80, 'h': 20},
    ]
    assert choose_kind([], holdings_rows) == 'holdings'
    assert choose_kind([Upload('locked.pdf', _pdf('Secret', password='pw'))], []) == 'statement'
    assert choose_kind([Upload('cas.pdf', _pdf('Consolidated Account Statement', 'CAMS'))], []) == 'statement'
    assert choose_kind([Upload('policy.pdf', _pdf('Life Insurance Policy'))], []) == 'papers'


def test_two_open_jobs_never_mix_their_files(world):
    from app.models.mira import MiraJob
    db, user, me, _ = world
    first = engine.start(db, user, Source('papers', [Upload('first.pdf', _pdf('Life Insurance Policy', 'PAN: ABCDE1234K'))]))
    second = engine.start(db, user, Source('papers', [Upload('second.pdf', _pdf('Rent Agreement', 'Monthly Rent', 'PAN: ABCDE1234K'))]))
    # The first one is stuck half way, as after a crash.
    db.query(MiraJob).filter(MiraJob.id == UUID(first.id)).update({'status': 'running'})
    db.commit()
    done = engine.confirm(db, user, second.id)
    assert done.status == 'done'
    filed = db.query(VaultDocument).filter(VaultDocument.user_id == user.id, VaultDocument.deleted_at.is_(None)).one()
    data, _, _ = stream_document(db, user_id=user.id, document_id=filed.id)
    assert filed.title == 'second.pdf'
    assert data == _pdf('Rent Agreement', 'Monthly Rent', 'PAN: ABCDE1234K')


def test_a_picture_beside_a_file_is_a_paper_of_its_own(world):
    db, user, me, _ = world
    job = engine.start(db, user, Source('papers', [Upload('deed.pdf', _pdf('Sale Deed', 'PAN: ABCDE1234K'))],
                                        rows=[{'picture': 0, 'text': 'Life Insurance Policy'}]))
    assert [p.kind for p in job.papers] == ['sale deed', 'policy']
    assert job.papers[1].name == 'Picture 1'


def test_account_number_on_the_next_line_is_hidden(world):
    from app.services.mira.jobs.papers import _masked_lines
    assert '123456789012' not in ' '.join(_masked_lines(['Bank account number', '123456789012']))


@pytest.mark.parametrize('text,kind', [
    ('Tanishq invoice 22K gold Exchange policy: 30 days', 'jewellery bill'),
    ('Rent Agreement monthly rent, pet policy applies', 'rent agreement'),
    ('Policy number 5512, sum assured', 'policy'),
])
def test_the_word_policy_alone_is_no_insurance(text, kind):
    from app.services.mira.sorter import sort_paper
    assert sort_paper(None, [text]).kind == kind


def test_a_loan_statement_with_an_insurance_line_is_a_loan_statement():
    from app.services.mira.sorter import sort_paper
    assert sort_paper(None, ['INSURANCE PREMIUM', 'REPAYMENT SCHEDULE', 'LOAN ACCOUNT SUMMARY']).kind == 'loan statement'
    assert sort_paper(None, ['POLICY NUMBER 12', 'INSURANCE PREMIUM', 'LOAN ACCOUNT']).kind == 'policy'
    assert sort_paper(None, ['INSURANCE PREMIUM receipt']).kind == 'policy'


@pytest.mark.parametrize('lines', [
    ['Certificate of Insurance', 'Home Loan Account Number', 'Premium Receipt'],
    ['Insurance Policy', 'Loan Account No 12', 'Premium'],
])
def test_insurance_for_a_loan_is_a_policy(lines):
    from app.services.mira.sorter import sort_paper
    assert sort_paper(None, lines).kind == 'policy'
