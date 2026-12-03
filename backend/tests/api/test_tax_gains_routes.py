from datetime import datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.api.home import get_now_ist
from app.api.tax_gains import router
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.export.pass_routes import PASS_READ_ROUTES
from tests.api.test_export_pass_access import access, _pass  # noqa: F401
from tests.services.tax.conftest import tax_book, rahul_x1, book  # noqa: F401
from tests.services.tax.test_profiles import seeded  # noqa: F401


@pytest.fixture
def api(tax_book, rahul_x1):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: tax_book.db
    app.dependency_overrides[get_data_user] = lambda: tax_book.db.get(User,tax_book.rahul.user_id)
    app.dependency_overrides[get_now_ist] = lambda: datetime(2026,11,25,tzinfo=ZoneInfo('Asia/Kolkata'))
    with TestClient(app) as client:
        yield client


def test_family_route_x1(api, tax_book):
    response = api.get('/household/aggregate/tax-gains?tax_year=2026-27')
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body['year_label'],body['tiles']['lt_taxable'],body['tiles']['estimated_tax'],body['rule_version']) == (
        'FY 2026-27 (Apr–Mar)','61400.00','16780.40','v2026.1')
    assert body['has_sales'] and body['available_years'] == ['2026-27']
    assert body['statements_to'] == '2026-11-25'
    member = api.get(f'/household-members/{tax_book.rahul.id}/tax-gains').json()
    assert member['tiles'] == body['tiles']
    assert api.get('/tax-gains/years').json() == {'available_years':['2026-27']}


def test_missing_equity_rule_returns_fund_explanation_and_null_totals(api, tax_book):
    from app.models.tax import TaxRuleRow
    tax_book.db.query(TaxRuleRow).filter_by(tax_class='equity_oriented').delete()
    response = api.get('/household/aggregate/tax-gains')
    assert response.status_code == 200
    body = response.json()
    assert body['estimated_tax'] is None and body['tiles']['estimated_tax'] is None
    assert body['unavailable_funds'][0]['text'] == "We can't work out tax for this fund yet."
    assert body['parts'][0]['estimate']['total'] is None


def test_missing_rule_withholds_member_tax_components(api, tax_book):
    from datetime import date
    b = tax_book
    b.position(b.rahul, 'Pending CA', date(2024, 1, 1), date(2026, 9, 1),
               category='Other Scheme - Index Funds')
    body = api.get('/household/aggregate/tax-gains').json()
    estimate = body['parts'][0]['estimate']
    assert estimate['exempt_used'] is None and estimate['lt_taxable'] is None
    assert all(line['amount'] is None for line in estimate['lines'])


@pytest.mark.parametrize('year', ['2025-26','2026-28','bad'])
def test_year_without_rules_422(api, year):
    response = api.get('/household/aggregate/tax-gains',params={'tax_year':year})
    assert response.status_code == 422
    if year == '2025-26': assert response.json() == {'detail':'no_rules_for_year'}


def test_foreign_member_404(api, tax_book):
    from app.models.user import HouseholdMember
    other = User(phone_number='+919000001100',created_at=datetime.now(timezone.utc))
    tax_book.db.add(other); tax_book.db.flush()
    outsider = HouseholdMember(user_id=other.id,name='Other',created_at=datetime.now(timezone.utc))
    tax_book.db.add(outsider); tax_book.db.flush()
    for mid in (outsider.id,uuid4()):
        assert api.get(f'/household-members/{mid}/tax-gains').status_code == 404


def test_no_pan_in_response(api, tax_book):
    tax_book.rahul.pan_encrypted = 'hidden-ciphertext'
    tax_book.rahul.pan_lookup_hash = 'hidden-pan-hash'
    text = api.get('/household/aggregate/tax-gains').text
    assert 'pan' not in text.lower() and 'hidden-' not in text
    body = api.get('/household/aggregate/tax-gains').json()
    assert isinstance(body['parts'][0]['realised'][0]['units'],str)
    assert isinstance(body['parts'][0]['estimate']['lines'][0]['amount'],str)


def test_default_year_uses_ist(api):
    # 31 March UTC is already 1 April IST.
    api.app.dependency_overrides[get_now_ist] = lambda: datetime(2027,3,31,20,tzinfo=timezone.utc)
    assert api.get('/household/aggregate/tax-gains').json() == {'detail':'no_rules_for_year'}


def test_pass_reads_tax_gains(access, seeded):
    access.client.app.include_router(router)
    _, family_headers = _pass(access)
    _, member_headers = _pass(access,str(access.members[0].id))
    aggregate = '/household/aggregate/tax-gains'
    member = f'/household-members/{access.members[0].id}/tax-gains'
    assert access.client.get(aggregate,headers=family_headers).status_code == 200
    assert access.client.get(member,headers=member_headers).status_code == 200
    assert access.client.get(aggregate,headers=member_headers).status_code == 403
    assert access.client.get(f'/household-members/{access.members[1].id}/tax-gains',headers=member_headers).status_code == 403
    for suffix in ('tax-gains','fund-xray','portfolio-insights'):
        assert f'/household/aggregate/{suffix}' in PASS_READ_ROUTES
        assert f'/household-members/{{member_id}}/{suffix}' in PASS_READ_ROUTES


def test_routes_require_authentication():
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        for path in ('/household/aggregate/tax-gains',f'/household-members/{uuid4()}/tax-gains','/tax-gains/years'):
            assert client.get(path).status_code == 401
