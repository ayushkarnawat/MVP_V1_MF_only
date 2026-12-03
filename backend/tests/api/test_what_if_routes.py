import json
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api.what_if import router
from app.db.session import get_db
from app.models.enums import SchemePlanType
from app.models.folio import Folio
from app.models.journal import JournalNote, JournalNoteLink
from app.models.transaction import Transaction
from app.services.auth.session import get_data_user
from app.services.journal.doc import doc_text
from app.services.tax import whatif_copy
from tests.services.tax.test_whatif import replacements, request
from tests.services.tax.test_whatif_lots import whatif_book


def test_what_if_routes_are_mounted_in_main():
    from app.main import app
    paths = app.openapi()['paths']
    for path, method in (('/what-if', 'post'), ('/what-if/funds', 'get'), ('/what-if/save', 'post')):
        assert path in paths, path
        assert method in paths[path], (path, method)


@pytest.fixture
def api(whatif_book):
    b = whatif_book
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: b.db
    app.dependency_overrides[get_data_user] = lambda: b.user
    with TestClient(app) as client:
        yield client


def test_post_what_if_returns_the_spec_figures(api, whatif_book):
    response = api.post('/what-if', json=replacements(whatif_book).model_dump(mode='json'))
    assert response.status_code == 200
    assert response.json()['costs']['reinvestable'] == '971221'
    assert response.json()['result']['break_even_pct'] == '11.15'


def test_price_and_surcharge_metadata_survive_http(api, whatif_book):
    response = api.post('/what-if', json=request(whatif_book).model_dump(mode='json'))
    assert response.status_code == 200
    body = response.json()
    assert body['lots'][0]['nav_date'] == '2026-11-20'
    assert body['lots'][0]['nav'] == '100'
    assert body['surcharge_notice'] == 'Surcharge is not included.'


def test_unsupported_fund_returns_approved_text_over_http(api, whatif_book):
    b = whatif_book
    scheme, folio = b.fund('Pending CA', 'Hybrid Scheme - Aggressive Hybrid Fund')
    b.add(folio, '2024-01-01', '100', '5000')
    req = request(b, sells=[dict(scheme_id=scheme.id, by='units', value='50')])
    response = api.post('/what-if', json=req.model_dump(mode='json'))
    assert response.status_code == 200
    body = response.json()
    assert body['unavailable_funds'][0]['text'] == "We can't work out tax for this fund yet."
    assert body['costs'] is None and body['result'] is None


@pytest.mark.parametrize('path', ['/what-if', '/what-if/save'])
def test_member_of_another_account_is_404(api, whatif_book, path):
    from app.models.user import HouseholdMember, User
    b = whatif_book
    now = datetime.now(timezone.utc)
    other = User(phone_number='+919000001399', created_at=now)
    b.db.add(other)
    b.db.flush()
    member = HouseholdMember(user_id=other.id, name='Other Example', created_at=now)
    b.db.add(member)
    b.db.flush()
    body = request(b, member_id=member.id).model_dump(mode='json')
    response = api.post(path, json=body if path == '/what-if' else {'request': body, 'as': 'note'})
    assert response.status_code == 404


@pytest.mark.parametrize('missing', [False, True])
@pytest.mark.parametrize('path', ['/what-if', '/what-if/save'])
def test_family_scope_is_refused(api, whatif_book, missing, path):
    body = request(whatif_book).model_dump(mode='json')
    body.pop('member_id') if missing else body.update(member_id=None)
    response = api.post(path, json=body if path == '/what-if' else {'request': body, 'as': 'note'})
    assert response.status_code == 422
    assert response.json()['detail']['code'] == 'member_required'


def test_invalid_input_has_a_code_and_no_partial_result(api, whatif_book):
    response = api.post('/what-if', json=request(whatif_book, horizon_years=0).model_dump(mode='json'))
    assert response.status_code == 422
    assert set(response.json()) == {'detail'}
    assert response.json()['detail']['code'] == 'horizon_out_of_range'
    assert response.json()['detail']['message']


def test_fund_search_is_alphabetical_and_unranked(api, whatif_book):
    b = whatif_book
    for name in ['Delta Large Cap Direct Growth', 'Alpha Large Cap Direct Growth', 'Crest Small Cap Direct Growth']:
        scheme, _ = b.fund(name)
        scheme.plan_type = SchemePlanType.DIRECT
    inactive, _ = b.fund('Aardvark Large Cap Direct Growth')
    inactive.is_active = False
    b.db.flush()
    rows = api.get('/what-if/funds?q=CAP%20LARGE&limit=2').json()
    assert [r['name'] for r in rows] == ['Alpha Large Cap Direct Growth', 'Beacon Large Cap Fund']
    assert all(set(r) == {'scheme_id', 'name', 'plan_label'} for r in rows)
    assert rows[0]['plan_label'] == 'Direct · Growth'
    assert api.get('/what-if/funds', params={'q': '%%'}).json() == []


@pytest.mark.parametrize('query', ['', 'a', '  a  '])
def test_fund_search_needs_two_characters(api, query):
    assert api.get('/what-if/funds', params={'q': query}).json() == []


@pytest.mark.parametrize('my_view', [None, 'My own assumptions <script>stay text</script>'])
def test_save_creates_a_fund_note_with_the_comparison(api, whatif_book, my_view):
    b = whatif_book
    req = replacements(b)
    b.beacon.base_name = 'Beacon Large Cap'
    b.db.flush()
    response = api.post('/what-if/save', json={'request': req.model_dump(mode='json'), 'as': 'note', 'my_view': my_view})
    assert response.status_code == 200
    saved = response.json()
    note = b.db.get(JournalNote, UUID(saved['note_id']))
    assert saved['link'] == f'/portfolio/mutual-funds/journal?note={note.id}'
    assert note.title == 'What-If: Beacon Large Cap → Crest + Delta'
    assert note.type == 'fund_note' and note.user_id == b.user.id
    text = doc_text(note.body_json)
    assert 'Break-even for the new funds: 11.15% a year. Tax and costs today: ₹28,779.' in text
    assert 'My view' in text and (my_view is None or my_view in text)
    assert text.endswith(whatif_copy.DISCLAIMER_LINE_1 + ' ' + whatif_copy.STANDARD_LINE)
    assert note.snapshots['request'] == req.model_dump(mode='json')
    assert note.snapshots['result']['costs']['reinvestable'] == '971221'
    links = {(r.kind, r.target_id) for r in b.db.scalars(select(JournalNoteLink).where(JournalNoteLink.note_id == note.id))}
    assert links == {('scheme', str(b.beacon.id)), ('member', str(b.member.id))}
    table = next(n for n in note.body_json['content'] if n['type'] == 'table')
    assert len(table['content']) == 4
    assert all(len(row['content']) == 3 for row in table['content'])


def test_save_refuses_before_compare(api, whatif_book):
    response = api.post('/what-if/save', json={'request': request(whatif_book).model_dump(mode='json'), 'as': 'note'})
    assert response.status_code == 422 and response.json()['detail']['code'] == 'nothing_to_save'
    assert whatif_book.db.scalar(select(func.count()).select_from(JournalNote)) == 0


def test_what_if_post_writes_no_rows(api, whatif_book):
    b = whatif_book
    req = replacements(b).model_dump(mode='json')
    def counts():
        return [b.db.scalar(select(func.count()).select_from(model)) for model in (Transaction, Folio, JournalNote)]
    before = counts()
    response = api.post('/what-if', json=req)
    assert response.status_code == 200 and counts() == before
    text = json.dumps(response.json(), ensure_ascii=False).replace(whatif_copy.DISCLAIMER_BANNER, '')
    assert all(word not in text.lower() for word in ('switch now', 'recommend', 'best', 'top pick', 'suggest'))


def test_copy_parity():
    source = (Path(__file__).resolve().parents[3] / 'frontend/src/features/mutual-funds/whatif/whatIfCopy.ts').read_text(encoding='utf-8')
    for name in ('DISCLAIMER_LINE_1', 'DISCLAIMER_BANNER', 'STANDARD_LINE', 'PLEDGES_NOT_CHECKED',
                 'FACT_OLDEST_LOTS', 'FACT_SIP', 'FACT_SAME_HOUSE', 'FACT_REGULAR_TO_DIRECT', 'FACT_LOAD_ENDS', 'FACT_BECOMES_LONG'):
        literal = re.search(r'export const ' + name + r' = ("(?:[^"\\]|\\.)*");', source).group(1)
        assert json.loads(literal) == getattr(whatif_copy, name)
    blocked = re.search(r'export const BLOCKED_TEXT = \{(.*?)\} as const;', source).group(1)
    assert dict((key, json.loads(value)) for key, value in re.findall(r'(\w+): ("(?:[^"\\]|\\.)*")', blocked)) == whatif_copy.BLOCKED_TEXT


def test_note_doc_matches_the_comparison_without_client(whatif_book):
    from app.services.tax.whatif import run_whatif, whatif_note_doc
    b = whatif_book
    req = replacements(b, horizon_years=5)
    result = run_whatif(b.db, req)
    doc = whatif_note_doc(req, result, {}, my_view='My assumptions')
    text = doc_text(doc)
    assert 'After tax, 5 years' in text and 'My assumptions' in text
    assert result.result.break_even_pct + '% a year' in text
    assert text.endswith(whatif_copy.DISCLAIMER_LINE_1 + ' ' + whatif_copy.STANDARD_LINE)
    result.result.break_even_pct = None
    assert 'Break-even' not in doc_text(whatif_note_doc(req, result, {}))


def test_save_persists_comparison_without_client(whatif_book):
    from app.api.what_if import SaveWhatIf, _save
    b = whatif_book
    req = replacements(b)
    saved = _save(b.db, b.user.id, SaveWhatIf(**{'request': req, 'as': 'note'}))
    b.db.expire_all()
    note = b.db.get(JournalNote, UUID(saved['note_id']))
    assert note.type == 'fund_note'
    assert note.snapshots['result']['costs']['reinvestable'] == '971221'
    assert 'Break-even for the new funds: 11.15% a year. Tax and costs today: ₹28,779.' in doc_text(note.body_json)
    assert {(r.kind, r.target_id) for r in b.db.scalars(select(JournalNoteLink).where(JournalNoteLink.note_id == note.id))} == {
        ('scheme', str(b.beacon.id)), ('member', str(b.member.id))}
