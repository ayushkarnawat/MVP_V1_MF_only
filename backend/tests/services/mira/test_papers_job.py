from datetime import datetime, timezone
from io import BytesIO
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.enums import Relationship
from app.models.user import HouseholdMember, User
from app.models.vault import VaultDocument
from app.services.import_.crypto import encrypt_pan, hash_pan
from app.services.mira.errors import MiraError
from app.services.mira.jobs import engine
from app.services.mira.jobs.recipe import Source, Upload
from app.services.stored_objects import storage as vault_storage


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
    db.commit()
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
