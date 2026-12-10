"""H-R7 contracts; TestClient execution belongs to Claude."""
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.models.assets import Asset, AssetCashFlow, AssetLiability, PropertyDetail, PropertyRecurringItem
from tests.api.test_real_estate import family, add, payload, MEMBERS, ON, seed_family
from tests.api.test_head_change_consent import _signed_up_and_consented
from tests.api.test_head_change_routes import _db

LOAN = {'amount':'5150000', 'emi':'44692.90', 'rate':'8.5', 'months':240,
        'first_emi_date':'2021-07-01'}
RENT = {'amount':'45000', 'from_date':'2021-07-01', 'escalation_pct':'0',
        'deposit':'90000'}


def baner(client, headers):
    aid = add(client, headers, worth_about_today='13500000').json()['property']['id']
    db = _db(client)
    for amount, day in [('500000', date(2021,6,15)), ('300000', date(2021,10,1))]:
        db.add(AssetCashFlow(asset_id=UUID(aid), kind='capital_cost', flow_date=day,
                            amount=Decimal(amount), source='manual'))
    for kind, amount in [('maintenance','60000'), ('property_tax','20000')]:
        db.add(PropertyRecurringItem(asset_id=UUID(aid), kind=kind, amount=Decimal(amount),
            frequency='annual', from_date=ON, escalation_pct=Decimal(0)))
    db.commit()
    db.close()
    return aid


@pytest.mark.parametrize('missing', ['amount', 'emi', 'rate', 'months'])
def test_solve_returns_fourth_value_as_strings(client, family, missing):
    terms = {'amount':'1200', 'emi':'100', 'rate':'0', 'months':12}
    terms.pop(missing)
    response = client.post('/loans/solve', headers=family[0], json=terms)
    assert response.status_code == 200
    assert response.json() == {'amount':'1200', 'emi':'100', 'rate':'0', 'months':12}


@pytest.mark.parametrize('terms,message', [
    ({'amount':'1200','rate':'0','months':12}, None),
    ({'amount':'1200','rate':'12','emi':'12'}, 'monthly interest'),
    ({'amount':'1200','emi':'1000','months':12}, '0 to 30'),
])
def test_solve_rejects_with_message_on_edge_cases(client, family, terms, message):
    response = client.post('/loans/solve', headers=family[0], json=terms)
    if message is None:
        assert response.status_code == 200 and response.json()['emi'] == '100'
    else:
        assert response.status_code == 422 and message in response.json()['detail']


@pytest.mark.parametrize('terms', [
    {}, {'amount':'1200','emi':'100','rate':'0','months':12},
    {'amount':1200.5,'rate':'8.5','months':12},
    {'amount':'NaN','rate':'8.5','months':12},
])
def test_solver_rejects_invalid_input(client, family, terms):
    assert client.post('/loans/solve', headers=family[0], json=terms).status_code == 422


def test_loan_golden_and_manual_balance_override(client, family):
    aid = add(client, family[0], worth_about_today='13500000').json()['property']['id']
    response = client.post(f'/real-estate/properties/{aid}/loan', headers=family[0], json=LOAN)
    assert response.status_code == 201
    actual = response.json()
    expected = payload('re_loan.json')
    assert abs(Decimal(actual.pop('outstanding')) - Decimal(expected.pop('outstanding'))) < 1
    assert abs(Decimal(actual.pop('ltv')) - Decimal(expected.pop('ltv'))) < Decimal('0.00001')
    actual.pop('id')
    assert actual == expected
    response = client.post(f'/real-estate/properties/{aid}/loan', headers=family[0], json={
        **LOAN, 'outstanding':'4500000', 'as_on':'2026-09-30'})
    assert response.status_code == 201
    assert response.json()['outstanding'] == '4500000'
    assert response.json()['source'] == 'manual'


def test_borrower_share_saved_and_used(client, family):
    headers, _ = family
    aid = add(client, headers, worth_about_today='13500000', owners=[
        {'member_id':str(MEMBERS[0]),'share_pct':'50'},
        {'external_label':'Sibling','share_pct':'50'}]).json()['property']['id']
    response = client.post(f'/real-estate/properties/{aid}/loan', headers=headers, json={
        **LOAN, 'outstanding':'4500000', 'borrower_share_pct':'100'})
    assert response.status_code == 201
    db = _db(client)
    assert db.get(AssetLiability, UUID(response.json()['id'])).borrower_share_pct == 100
    db.close()
    prop = client.get(f'/real-estate/properties/{aid}', headers=headers).json()['property']
    assert prop['current_value'] == '6750000'
    assert prop['loans'] == '4500000' and prop['net_value'] == '2250000'
    dashboard = client.get('/real-estate/dashboard', headers=headers).json()
    assert dashboard['tiles']['loans'] == '4500000'


def test_rent_golden(client, family):
    aid = baner(client, family[0])
    response = client.post(f'/real-estate/properties/{aid}/rent', headers=family[0], json=RENT)
    assert response.status_code == 201 and response.json() == payload('re_rent.json')


def test_rent_return_uses_received_income_not_expected_rent(client, family):
    aid = add(client, family[0], purchase_price='1200', worth_about_today='1100').json()['property']['id']
    db = _db(client)
    db.add(AssetCashFlow(asset_id=UUID(aid), kind='income', flow_date=ON,
                        amount=Decimal('100'), source='rent_ledger'))
    db.commit()
    db.close()
    response = client.post(f'/real-estate/properties/{aid}/rent', headers=family[0],
                           json={'amount':'100', 'from_date':ON.isoformat()})
    assert response.status_code == 201
    assert abs(Decimal(response.json()['total_return_with_rent_pct'])) < Decimal('0.000001')


def test_rent_check_changed_closes_and_opens_rows_keeps_history(client, family):
    aid = baner(client, family[0])
    client.post(f'/real-estate/properties/{aid}/rent', headers=family[0], json=RENT)
    response = client.post(f'/real-estate/properties/{aid}/rent-check', headers=family[0], json={
        'action':'changed','from_date':'2026-09-01','amount':'50000'})
    assert response.status_code == 200 and response.json() == payload('re_rent_check.json')
    db = _db(client)
    rows = db.scalars(select(PropertyRecurringItem).where(
        PropertyRecurringItem.asset_id == UUID(aid),
        PropertyRecurringItem.kind == 'rent').order_by(PropertyRecurringItem.from_date)).all()
    assert len(rows) == 2 and rows[0].amount == 45000
    assert rows[0].to_date == date(2026,8,31) and rows[1].amount == 50000
    db.close()


@pytest.mark.parametrize('action', ['same', 'vacant'])
def test_rent_check_same_and_vacant_preserve_history(client, family, action):
    aid = add(client, family[0]).json()['property']['id']
    client.post(f'/real-estate/properties/{aid}/rent', headers=family[0], json=RENT)
    response = client.post(f'/real-estate/properties/{aid}/rent-check', headers=family[0], json={
        'action':action,'from_date':'2026-09-01'})
    assert response.status_code == 200
    body = response.json()
    assert len(body['items']) == (2 if action == 'same' else 1)
    assert body['annual_rent'] == ('540000' if action == 'same' else '0')
    prop = client.get(f'/real-estate/properties/{aid}', headers=family[0]).json()['property']
    assert prop['occupancy'] == ('vacant' if action == 'vacant' else 'rented')


def test_rent_check_invalid_and_overlap_are_atomic(client, family):
    aid = add(client, family[0]).json()['property']['id']
    url = f'/real-estate/properties/{aid}/rent'
    assert client.post(url, headers=family[0], json=RENT).status_code == 201
    assert client.post(url, headers=family[0], json=RENT).status_code == 422
    for body in [{'action':'changed','from_date':'2026-09-01'},
                 {'action':'vacant','from_date':'2021-07-01'},
                 {'action':'same','from_date':'2027-01-01'}]:
        assert client.post(url+'-check', headers=family[0], json=body).status_code == 422
    db = _db(client)
    rows = db.scalars(select(PropertyRecurringItem).where(PropertyRecurringItem.asset_id == UUID(aid))).all()
    assert len(rows) == 1 and rows[0].to_date is None
    db.close()


@pytest.mark.parametrize('extra', [{'value':'13500000'}, {'area_sqft':'1200'}])
def test_quick_capture_creates_rough_property_fixed_mode(client, family, extra):
    response = client.post('/assets/quick-capture', headers=family[0], json={
        'type':'flat','city':'Pune', **extra})
    assert response.status_code == 201
    aid = UUID(response.json()['property']['id'])
    db = _db(client)
    asset = db.get(Asset, aid)
    detail = db.get(PropertyDetail, aid)
    assert (asset.entry_precision, asset.source, asset.cost_basis_kind) == ('rough','quick_capture','unknown')
    assert detail.value_mode == 'fixed' and detail.city == 'Pune'
    assert db.scalar(select(AssetCashFlow.id).where(AssetCashFlow.asset_id == aid)) is None
    assert response.json()['property']['performance_eligible'] is False
    assert response.json()['property']['current_value'] == extra.get('value')
    db.close()


def test_past_golden_scope_and_isolation(client, family):
    headers, user_id = family
    seed_family(client, user_id)
    db = _db(client)
    aid = UUID(int=201)
    db.get(Asset, aid).status = 'past'
    db.add(AssetCashFlow(asset_id=aid, kind='sale', flow_date=ON, amount=Decimal('13500000'), source='manual'))
    db.commit()
    db.close()
    assert client.get('/real-estate/past', headers=headers).json() == payload('re_past.json')
    body = client.get('/real-estate/past', headers=headers, params={'scope':str(MEMBERS[0])}).json()
    assert body['properties'][0]['realised_gain'] == '2600000'
    assert all(p['id'] != str(aid) for p in client.get('/real-estate/dashboard', headers=headers).json()['properties'])
    other, _ = _signed_up_and_consented(client, '+919300009407')
    assert client.get('/real-estate/past', headers=other).json()['properties'] == []


@pytest.mark.parametrize('suffix,body', [('loan', LOAN), ('rent', RENT),
    ('rent-check', {'action':'same','from_date':'2026-09-01'})])
def test_property_routes_hide_foreign_and_missing_ids(client, family, suffix, body):
    aid = add(client, family[0]).json()['property']['id']
    other, _ = _signed_up_and_consented(client, '+919300009408')
    for identifier, headers in [(aid, other), (str(uuid4()), family[0])]:
        assert client.post(f'/real-estate/properties/{identifier}/{suffix}', headers=headers, json=body).status_code == 404


@pytest.mark.parametrize('method,url,body', [
    ('post','/loans/solve',{'amount':'1200','rate':'0','months':12}),
    ('post','/real-estate/properties/00000000-0000-0000-0000-000000000001/loan',LOAN),
    ('post','/real-estate/properties/00000000-0000-0000-0000-000000000001/rent',RENT),
    ('post','/real-estate/properties/00000000-0000-0000-0000-000000000001/rent-check',
        {'action':'same','from_date':'2026-09-01'}),
    ('get','/real-estate/past',None),
    ('post','/assets/quick-capture',{'type':'flat','city':'Pune','value':'13500000'}),
])
def test_every_route_requires_auth_and_consent(client, method, url, body):
    kwargs = {'json':body} if body is not None else {}
    assert getattr(client, method)(url, **kwargs).status_code == 401
    headers, _ = _signed_up_and_consented(client, '+919300009409')
    assert getattr(client, method)(url, headers=headers, **kwargs).status_code == 403
