"""H-R4 API contracts. Run with TestClient under Claude, never from the worker."""
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.api import real_estate as api
from app.models.assets import (Asset, AssetCashFlow, AssetLiability, AssetOwner,
    AssetValuation, LiabilityBalance, PropertyDetail, PropertyRecurringItem)
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_asset_user, get_data_user
from tests.api.test_head_change_consent import _signed_up_and_consented, _withdraw
from tests.api.test_head_change_routes import _db

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures' / 'gre'
ON = date(2026, 9, 30)
MEMBERS = [UUID(int=101), UUID(int=102)]


def payload(name):
    return json.loads((FIXTURES / 'payloads' / name).read_text())


@pytest.fixture
def family(client):
    headers, user_id = _signed_up_and_consented(client, '+919300009401')
    client.app.dependency_overrides[get_asset_user] = get_data_user
    client.app.dependency_overrides[api.today_ist] = lambda: ON
    db = _db(client)
    members = [HouseholdMember(id=mid, user_id=UUID(user_id), name=name,
               created_at=datetime.now(timezone.utc))
               for mid, name in zip(MEMBERS, ('Mr X', 'Mrs X'))]
    db.add_all(members)
    db.commit()
    db.close()
    yield headers, UUID(user_id)
    client.app.dependency_overrides.pop(get_asset_user, None)
    client.app.dependency_overrides.pop(api.today_ist, None)


def seed_family(client, user_id):
    source = json.loads((FIXTURES / 're_family_x.json').read_text())
    db = _db(client)
    for index, prop in enumerate(source['properties'], 1):
        aid = UUID(int=200 + index)
        db.add(Asset(id=aid, user_id=user_id, asset_class='real_estate',
            subtype=prop['type'], name=prop['name'], status='active',
            acquired_on=date.fromisoformat(prop['purchase_date']), acquired_on_precision='day',
            cost_basis_kind='purchase', entry_precision='exact', source='manual'))
        db.flush()
        db.add(PropertyDetail(asset_id=aid, group=prop['type'], type=prop['type'],
            occupancy='rented' if prop['monthly_rent'] != '0' else 'self_occupied',
            value_mode='fixed'))
        for owner in prop['owners']:
            db.add(AssetOwner(asset_id=aid, household_member_id=MEMBERS[owner['member'] == 'Mrs X'],
                              share_pct=Decimal(owner['share_percent'])))
        for flow in prop['capital_flows']:
            db.add(AssetCashFlow(asset_id=aid, flow_date=date.fromisoformat(flow['date']),
                kind=flow['kind'], amount=abs(Decimal(flow['amount'])), source='manual'))
        for val in prop['valuations']:
            db.add(AssetValuation(asset_id=aid, as_of=date.fromisoformat(val['date']),
                value=Decimal(val['value']), source={'self_estimate':'self',
                'broker_estimate':'broker'}.get(val['source'], val['source'])))
        for loan in prop['loans']:
            liability = AssetLiability(asset_id=aid, kind='home_loan')
            db.add(liability)
            db.flush()
            db.add(LiabilityBalance(liability_id=liability.id, as_on=ON,
                outstanding=Decimal(loan['balance']), source='manual'))
        if prop['monthly_rent'] != '0':
            db.add(PropertyRecurringItem(asset_id=aid, kind='rent', frequency='monthly',
                amount=Decimal(prop['monthly_rent']), from_date=date(2021,7,1),
                escalation_pct=Decimal(0)))
    db.commit()
    db.close()


def add(client, headers, **changes):
    return client.post('/real-estate/properties', headers=headers, json={
        'type':'flat', 'pin':'411001', 'purchase_price':'7500000',
        'purchase_month':'2021-06', **changes})


def test_add_property_four_fields_creates_asset_with_estimate_preview(client, family):
    headers, _ = family
    response = add(client, headers)
    assert response.status_code == 201
    body = response.json()
    assert body['property']['type'] == 'flat'
    assert body['property']['current_value'] == '7500000'
    assert 'estimate_preview' in body
    db = _db(client)
    aid = UUID(body['property']['id'])
    assert db.get(Asset, aid).acquired_on == date(2021,6,1)
    assert db.scalar(select(AssetOwner).where(AssetOwner.asset_id == aid)).share_pct == 100
    assert db.scalar(select(AssetValuation).where(AssetValuation.asset_id == aid)).source == 'purchase'
    db.close()


def test_value_date_and_source_saved_atomically(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    url = f'/real-estate/properties/{aid}/valuations'
    assert client.post(url, headers=headers, json={'value':'9800000', 'as_of':'2023-03-31'}).status_code == 422
    assert client.post(url, headers=headers, json={'value':'9800000','as_of':'2023-03-31','source':'broker'}).status_code == 201
    db = _db(client)
    rows = db.scalars(select(AssetValuation).where(AssetValuation.asset_id == UUID(aid))).all()
    assert len(rows) == 2
    assert {(v.value, v.as_of, v.source) for v in rows} >= {(Decimal('9800000'), date(2023,3,31), 'broker')}
    db.close()


def test_duplicate_property_warning_in_response(client, family):
    headers, _ = family
    first = add(client, headers, member_id=str(MEMBERS[0])).json()['property']['id']
    second = add(client, headers, member_id=str(MEMBERS[1]), purchase_price='8000000')
    assert second.status_code == 201
    assert second.json()['possible_duplicate_of'] == [first]


def test_old_purchase_returns_worth_about_today_prompt_flag(client, family):
    response = add(client, family[0])
    assert response.json()['property']['needs_worth_about_today'] is True
    assert response.json()['property']['appreciation_pct'] is None


def test_dashboard_payload_matches_golden_json(client, family):
    headers, uid = family
    seed_family(client, uid)
    response = client.get('/real-estate/dashboard', headers=headers)
    assert response.status_code == 200
    expected = payload('re_dashboard_family.json')
    expected['tiles'].update(share_of_tracked_wealth_pct='100', oldest_valuation_date='2025-07-30')
    assert response.json() == expected


def test_empty_payload_matches_golden_json(client, family):
    expected = payload('re_empty.json')
    expected['tiles'].update(share_of_tracked_wealth_pct=None, oldest_valuation_date=None)
    assert client.get('/real-estate/dashboard', headers=family[0]).json() == expected


def test_member_and_aggregate_share_one_function(client, family, monkeypatch):
    headers, uid = family
    seed_family(client, uid)
    calls = []
    original = api.build_dashboard
    def record(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)
    monkeypatch.setattr(api, 'build_dashboard', record)
    combined = client.get('/real-estate/dashboard', headers=headers).json()
    member = client.get('/real-estate/dashboard', headers=headers, params={'scope':str(MEMBERS[1])}).json()
    assert len(calls) == 2
    assert Decimal(combined['tiles']['current_value']) == Decimal('85000000')
    assert Decimal(member['tiles']['current_value']) == Decimal('12750000')
    assert len(member['properties']) == 2


def test_other_users_member_id_returns_404(client, family):
    assert client.get('/real-estate/dashboard', headers=family[0], params={'scope':str(uuid4())}).status_code == 404
    assert add(client, family[0], member_id=str(uuid4())).status_code == 404


@pytest.mark.parametrize('suffix,method', [('', 'get'), ('','patch'), ('/growth','get'), ('/valuations','post')])
def test_missing_property_returns_404(client, family, suffix, method):
    url = f'/real-estate/properties/{uuid4()}{suffix}'
    kwargs = {'json':{'value':'1','as_of':'2026-09-30','source':'self'}} if suffix == '/valuations' else ({'json':{'name':'Flat'}} if method == 'patch' else {})
    assert getattr(client, method)(url, headers=family[0], **kwargs).status_code == 404


def test_cross_account_property_is_hidden(client, family):
    aid = add(client, family[0]).json()['property']['id']
    other, _ = _signed_up_and_consented(client, '+919300009402')
    for suffix in ('', '/growth'):
        assert client.get(f'/real-estate/properties/{aid}{suffix}', headers=other).status_code == 404
    assert client.patch(f'/real-estate/properties/{aid}', headers=other, json={'name':'Other'}).status_code == 404
    assert client.post(f'/real-estate/properties/{aid}/valuations', headers=other,
        json={'value':'1','as_of':'2026-09-30','source':'self'}).status_code == 404


def test_no_consent_returns_403(client):
    headers, uid = _signed_up_and_consented(client, '+919300009403')
    assert client.get('/real-estate/dashboard', headers=headers).status_code == 403
    assert add(client, headers).status_code == 403
    _withdraw(client, uid, 'head_change')
    assert client.get('/real-estate/dashboard', headers=headers).status_code == 403


def test_money_fields_are_strings_and_payload_has_footnote_fields(client, family):
    seed_family(client, family[1])
    body = client.get('/real-estate/dashboard', headers=family[0]).json()
    for key in ('current_value','invested','loans','net_value','annual_rent','excluded_value'):
        assert isinstance(body['tiles'][key], str)
    assert body['tiles']['excluded_count'] == 0
    for prop in body['properties']:
        for key in ('current_value','invested','loans','net_value','annual_rent'):
            assert isinstance(prop[key], str)


@pytest.mark.parametrize('changes', [{'purchase_price':1.5}, {'purchase_price':'NaN'},
    {'purchase_price':'-1'}, {'purchase_month':'2027-01'}, {'type':'unknown'}, {'pin':'123'}])
def test_invalid_add_does_not_write(client, family, changes):
    assert add(client, family[0], **changes).status_code == 422
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.user_id == family[1])) is None
    db.close()


def test_patch_mode_and_valuation_history(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    assert client.patch(f'/real-estate/properties/{aid}', headers=headers,
        json={'name':'Our flat','value_mode':'fixed','occupancy':'vacant'}).status_code == 200
    body = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert body['property']['name'] == 'Our flat'
    assert body['property']['occupancy'] == 'vacant'
    assert len(body['valuations']) == 1


def test_growth_is_dated_and_keeps_negative_net_value(client, family):
    headers, uid = family
    seed_family(client, uid)
    response = client.get(f'/real-estate/properties/{UUID(int=201)}/growth', headers=headers)
    assert response.status_code == 200
    points = response.json()['points']
    assert points[-1]['gross_value'] == '13500000'
    assert points[-1]['net_value'] == '9000000'
    assert points[-1]['invested'] == '8300000'


def test_estimate_uncovered_and_agricultural_returns_null(client, family):
    params = {'pin':'411001','type':'flat','anchor_value':'7500000','anchor_date':'2021-06-01'}
    assert client.get('/real-estate/estimate', headers=family[0], params=params).json()['estimate'] is None
    assert client.get('/real-estate/estimate', headers=family[0], params=params | {'type':'agricultural'}).json()['estimate'] is None


def test_property_and_growth_goldens_match_live_routes(client, family):
    seed_family(client, family[1])
    url = f'/real-estate/properties/{UUID(int=201)}'
    expected = payload('re_property_valuation.json')
    # R6 loads the RR provider; the worked example remains explicitly a placeholder.
    expected['ready_reckoner'] = None
    body = client.get(url, headers=family[0]).json()
    assert {key:value for key,value in body.items() if key not in {'loans','rent','owners'}} == expected
    assert body['loans'][0]['outstanding'] == '4500000'
    assert body['rent']['annual_rent'] == '540000'
    assert body['owners'][0]['member_id'] == str(MEMBERS[0])
    assert client.get(url + '/growth', headers=family[0]).json() == payload('re_growth.json')


def test_every_hand_authored_payload_validates():
    api.Dashboard.model_validate(payload('re_dashboard_family.json'))
    api.Dashboard.model_validate(payload('re_empty.json'))
    api.PropertyResponse.model_validate(payload('re_property_valuation.json'))
    api.PropertyValueIn.model_validate(payload('re_update_value_sheet.json'))
    api.GrowthResponse.model_validate(payload('re_growth.json'))
    for card in payload('re_card_variants.json'):
        api.PropertyView.model_validate(card)
    for name in ('re_index_check.json', 're_index_revised.json'):
        api.EstimateResponse.model_validate(payload(name))
    rr = payload('re_property_valuation.json')['ready_reckoner']
    assert rr['rr_source'] == 'placeholder'
    assert rr['value'] == '10702341' and rr['difference_percent'] == '26.14'


def test_covered_estimate_preview_is_read_only_and_continuous(client, family):
    from app.models.price_index import PriceIndexSeries
    from app.models.real_estate_ref import PinDirectory
    db = _db(client)
    db.add(PinDirectory(pin='411001', office_name='Synthetic locality', office_type='S.O',
        district='Pune', state_code='MH', index_geo_code='2'))
    for end, value in ((date(2026,3,31),'100'), (date(2026,6,30),'120')):
        db.add(PriceIndexSeries(index_code='NHB_BY2024_ASSESS', geo_code='2', geo_name='Pune',
            geo_level='city', period_end=end, vintage=date(2026,7,1), value=Decimal(value),
            base_period='BY2024', source_url='https://residex.nhbonline.org.in/', raw_payload={}))
    db.commit()
    db.close()
    response = add(client, family[0], purchase_month='2026-02-15', purchase_price='1000000')
    assert response.status_code == 201
    body = response.json()
    assert body['estimate_preview']['value'] == '1200000'
    assert body['property']['current_value'] == '1200000'
    assert body['property']['value_mode'] == 'follow_index'
    assert body['property']['needs_worth_about_today'] is False
    estimate = client.get('/real-estate/estimate', headers=family[0], params={
        'pin':'411001','type':'flat','anchor_value':'1000000','anchor_date':'2026-02-15'})
    assert estimate.status_code == 200 and estimate.json()['estimate']['value'] == '1200000'
    db = _db(client)
    rows = db.scalars(select(AssetValuation).where(AssetValuation.asset_id == UUID(body['property']['id']))).all()
    assert len(rows) == 1 and rows[0].source == 'purchase'
    db.close()


def test_outside_owner_and_negative_net_keep_gross_positive(client, family):
    headers, _ = family
    response = add(client, headers, owners=[{'member_id':str(MEMBERS[0]), 'share_pct':'50'},
        {'external_label':'Sibling','share_pct':'50'}], worth_about_today='10000000')
    assert response.status_code == 201
    aid = UUID(response.json()['property']['id'])
    db = _db(client)
    loan = AssetLiability(asset_id=aid, kind='home_loan')
    db.add(loan)
    db.flush()
    db.add(LiabilityBalance(liability_id=loan.id, as_on=ON, outstanding=Decimal('12000000'), source='manual'))
    db.commit()
    db.close()
    body = client.get(f'/real-estate/properties/{aid}', headers=headers).json()['property']
    assert body['current_value'] == '5000000'
    assert body['net_value'] == '-1000000'


def test_invalid_ownership_rolls_back_whole_creation(client, family):
    response = add(client, family[0], owners=[{'member_id':str(MEMBERS[0]),'share_pct':'40'}])
    assert response.status_code == 422
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.user_id == family[1])) is None
    assert db.scalar(select(AssetValuation.id)) is None
    db.close()


def test_rough_and_unknown_cost_count_in_value_but_not_performance(client, family):
    headers, _ = family
    aid = UUID(add(client, headers, worth_about_today='10000000').json()['property']['id'])
    db = _db(client)
    db.get(Asset, aid).entry_precision = 'rough'
    db.get(Asset, aid).cost_basis_kind = 'unknown'
    db.commit()
    db.close()
    body = client.get('/real-estate/dashboard', headers=headers).json()
    assert body['tiles']['current_value'] == '10000000'
    assert body['tiles']['excluded_count'] == 1 and body['tiles']['excluded_value'] == '10000000'
    assert body['tiles']['appreciation_pct'] is None


def test_under_construction_uses_payments_and_hides_growth(client, family):
    body = add(client, family[0], possession_status='under_construction', worth_about_today='9000000').json()
    assert body['property']['current_value'] == '7500000'
    assert body['property']['annual_rent'] == '0'
    assert body['property']['appreciation_pct'] is None
    assert body['estimate_preview'] is None


@pytest.mark.parametrize('method,suffix,body', [
    ('get','dashboard',None), ('get','properties/00000000-0000-0000-0000-000000000001',None),
    ('get','properties/00000000-0000-0000-0000-000000000001/growth',None),
    ('post','properties',{'type':'flat','pin':'411001','purchase_price':'1','purchase_month':'2021-06'}),
    ('patch','properties/00000000-0000-0000-0000-000000000001',{'name':'Flat'}),
    ('post','properties/00000000-0000-0000-0000-000000000001/valuations',
        {'value':'1','as_of':'2026-09-30','source':'self'}),
    ('get','estimate?pin=411001&type=flat&anchor_value=1&anchor_date=2021-06-01',None),
])
def test_every_new_route_requires_auth_and_asset_consent(client, method, suffix, body):
    kwargs = {'json':body} if body is not None else {}
    url = '/real-estate/' + suffix
    assert getattr(client, method)(url, **kwargs).status_code == 401
    headers, _ = _signed_up_and_consented(client, '+919300009404')
    assert getattr(client, method)(url, headers=headers, **kwargs).status_code == 403


def test_construction_growth_is_hidden_until_possession(client, family):
    result = add(client, family[0], possession_status='under_construction').json()
    aid = result['property']['id']
    assert client.get(f'/real-estate/properties/{aid}/growth', headers=family[0]).json()['points'] == []


# H-R8 contracts: Claude runs RED/GREEN; the worker does not execute TestClient.
def test_r8_costs_area_and_nested_property_data(client, family):
    headers, _ = family
    response = add(client, headers, stamp_duty='500000', area_sqft='1200',
        capital_items=[{'amount':'300000','flow_date':'2022-01-01','note':'Renovation'}],
        owners=[{'member_id':str(MEMBERS[0]),'share_pct':'50'},
                {'external_label':'Sibling','share_pct':'50'}])
    assert response.status_code == 201
    body = response.json()
    assert body['property']['invested'] == '4150000'
    assert body['loans'] == [] and body['rent']['items'] == []
    assert body['owners'] == [
        {'member_id':str(MEMBERS[0]),'name':'Mr X','share_pct':'50','relation':None},
        {'member_id':None,'name':None,'share_pct':'50','relation':'Sibling'}]
    db = _db(client)
    aid = UUID(body['property']['id'])
    assert db.get(PropertyDetail, aid).area_sqft == Decimal(1200)
    flows = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == aid)).all()
    assert next(f for f in flows if f.kind == 'purchase').charges == Decimal(500000)
    assert next(f for f in flows if f.kind == 'capital_cost').note == 'Renovation'
    db.close()


@pytest.mark.parametrize('changes', [
    {'stamp_duty':1.5}, {'area_sqft':'0'},
    {'capital_items':[{'amount':'10','flow_date':'2020-01-01'}]},
    {'capital_items':[{'amount':'10','flow_date':'2027-01-01'}]},
])
def test_r8_invalid_costs_roll_back(client, family, changes):
    assert add(client, family[0], **changes).status_code == 422
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.user_id == family[1])) is None
    db.close()


def test_r8_duplicate_preview_precedes_uuid_route_and_is_read_only(client, family):
    headers, _ = family
    aid = add(client, headers, member_id=str(MEMBERS[0])).json()['property']['id']
    params = {'pin':'411001','type':'flat','price':'8000000','member_ids':str(MEMBERS[1])}
    response = client.get('/real-estate/properties/duplicates', headers=headers, params=params)
    assert response.status_code == 200
    assert response.json() == {'properties':[{'id':aid,'name':'Flat','type':'flat',
        'pin':'411001','invested':'7500000'}]}
    assert client.get('/real-estate/properties/duplicates', headers=headers,
        params=params | {'member_ids':str(uuid4())}).status_code == 404
    other, _ = _signed_up_and_consented(client, '+919300009482')
    assert client.get('/real-estate/properties/duplicates', headers=other,
        params=params).status_code == 404
    db = _db(client)
    assert len(db.scalars(select(Asset)).all()) == 1
    db.close()


def test_r8_typed_rr_is_reference_only_until_used(client, family):
    headers, _ = family
    aid = add(client, headers, area_sqft='1200', worth_about_today='13500000').json()['property']['id']
    url = f'/real-estate/properties/{aid}/ready-reckoner'
    response = client.post(url, headers=headers,
        json={'rate':'80000','unit':'sqm','area_basis':'built_up','zone':'Zone 4'})
    assert response.status_code == 200
    rr = response.json()
    assert rr['rr_source'] == 'typed'
    assert rr['value'] == '10702341.14' and rr['difference_percent'] == '26.14'
    # Additive fields the card needs: the area computed on, stored year and zone label.
    assert rr['area_sqft'] == '1200' and rr['area_sqm'] == '111.48'
    assert rr['zone_label'] == 'Zone 4' and isinstance(rr['year'], int) and rr['category'] is None
    body = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert body['property']['current_value'] == '13500000'
    assert body['ready_reckoner']['rr_source'] == 'typed'
    assert len(body['valuations']) == 2
    assert client.get(url, headers=headers).json() == rr
    used = client.post(url + '/use', headers=headers, json={'value':rr['value'],'on':str(ON)})
    assert used.status_code == 200
    assert used.json()['valuations'][-1]['source'] == 'ready_reckoner'
    assert used.json()['property']['current_value'] == rr['value']
    assert client.post(url + '/use', headers=headers,
        json={'value':'10','on':'2027-01-01'}).status_code == 422
    assert client.post(url, headers=headers, json={'rate':1.5,'unit':'sqm'}).status_code == 422


def test_r8_delhi_rr_never_claims_placeholder_and_does_not_guess_basis(client, family):
    from app.models.real_estate_ref import PinDirectory, RrRate
    headers, _ = family
    db = _db(client)
    db.add(PinDirectory(pin='110001', office_name='Synthetic Delhi', office_type='S.O',
        district='Delhi', state_code='DL'))
    row = RrRate(state_code='DL', fy='2026-27', district='Delhi', zone_code='D',
        zone_label='Category D', property_kind='residential', rate=Decimal(127680),
        unit='sqm', area_basis='plot', source_url='https://revenue.delhi.gov.in/',
        source_note='Delhi Gazette 22/09/2014, revision pending')
    db.add(row)
    db.commit()
    rid = row.id
    db.close()
    aid = add(client, headers, pin='110001', area_sqft='1200').json()['property']['id']
    url = f'/real-estate/properties/{aid}/ready-reckoner'
    rr = client.get(url, headers=headers, params={'zone_code':'D'}).json()
    assert rr['rr_source'] == 'delhi_circle_rates' and rr['rate'] == '127680'
    assert rr['categories'] == list('ABCDEFGH') and rr['reference_value'] is None
    assert rr['category'] == 'D' and rr['area_sqft'] == '1200' and rr['year'] is None
    db = _db(client)
    detail = db.get(PropertyDetail, UUID(aid))
    detail.area_basis, detail.rr_zone_ref = 'plot', rid
    db.commit()
    db.close()
    rr = client.get(url, headers=headers).json()
    assert rr['reference_value'] == '14234113.71'
    body = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert body['ready_reckoner']['rr_source'] == 'delhi_circle_rates'
    assert body['property']['current_value'] == '7500000'


def r8_loan(client, headers, aid):
    response = client.post(f'/real-estate/properties/{aid}/loan', headers=headers,
        json={'amount':'1200','rate':'0','months':12,'first_emi_date':'2026-01-01',
              'outstanding':'500','as_on':'2026-08-01'})
    assert response.status_code == 201
    return response.json()['id']


def test_r8_loan_edit_balance_history_and_soft_close(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    lid = r8_loan(client, headers, aid)
    url = f'/real-estate/properties/{aid}/loan/{lid}'
    changed = client.patch(url, headers=headers, json={'emi':'110','outstanding':'400','as_on':str(ON)})
    assert changed.status_code == 200
    assert changed.json()['emi'] == '110' and changed.json()['outstanding'] == '400'
    detail = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert detail['loans'][0]['id'] == lid and detail['property']['loans'] == '400'
    assert client.delete(url, headers=headers).status_code == 204
    detail = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert detail['loans'] == [] and detail['property']['loans'] == '0'
    db = _db(client)
    assert db.get(AssetLiability, UUID(lid)).closed_on == ON
    assert len(db.scalars(select(LiabilityBalance).where(LiabilityBalance.liability_id == UUID(lid))).all()) == 2
    db.close()
    assert client.patch(url, headers=headers, json={'rate':'1'}).status_code == 422


@pytest.mark.parametrize('body', [{'rate':None}, {'rate':1.5}, {'outstanding':'10','as_on':'2027-01-01'},
    {'outstanding':'10','as_on':'2025-12-01'}, {'as_on':str(ON)}, {'emi':'0.01','rate':'12'}])
def test_r8_invalid_loan_patch_keeps_terms_and_history(client, family, body):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    lid = r8_loan(client, headers, aid)
    assert client.patch(f'/real-estate/properties/{aid}/loan/{lid}', headers=headers, json=body).status_code == 422
    db = _db(client)
    assert db.get(AssetLiability, UUID(lid)).emi == Decimal(100)
    assert len(db.scalars(select(LiabilityBalance).where(LiabilityBalance.liability_id == UUID(lid))).all()) == 1
    db.close()


@pytest.mark.parametrize('method,suffix,body', [
    ('get','ready-reckoner',None), ('post','ready-reckoner',{'rate':'10','unit':'sqm'}),
    ('post','ready-reckoner/use',{'value':'10','on':str(ON)}), ('get','reminders',None),
    ('patch','loan/{loan}',{'outstanding':'10'}), ('delete','loan/{loan}',None),
])
def test_r8_foreign_property_and_loan_ids_return_404(client, family, method, suffix, body):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    lid = r8_loan(client, headers, aid)
    other, _ = _signed_up_and_consented(client, '+919300009483')
    suffix = suffix.format(loan=lid)
    kwargs = {'json':body} if body is not None else {}
    assert getattr(client, method)(f'/real-estate/properties/{aid}/{suffix}', headers=other, **kwargs).status_code == 404
    if suffix.startswith('loan/'):
        second = add(client, headers).json()['property']['id']
        assert getattr(client, method)(f'/real-estate/properties/{second}/{suffix}', headers=headers, **kwargs).status_code == 404


def test_r8_reminders_reuse_due_dates_and_are_read_only(client, family):
    headers, _ = family
    aid = add(client, headers, purchase_month='2025-09-30', worth_about_today=None).json()['property']['id']
    response = client.get(f'/real-estate/properties/{aid}/reminders', headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body['property_name'] == 'Flat' and body['typed_value'] == '7500000'
    assert body['value_used'] == '7500000' and body['net_value'] == '7500000'
    assert body['reminders'] == [{'kind':'asset_value_stale','due':'2026-09-30',
        'dates':['2026-09-30'],'message':body['message']}]
    db = _db(client)
    from app.models.notifications import Notification
    assert db.scalar(select(Notification.id)) is None
    db.close()


def test_r8_reminder_settings_only_write_existing_family_preferences(client, family):
    from app.services.notifications.kinds import KIND_SEED
    from app.models.notifications import NotificationKind
    headers, _ = family
    db = _db(client)
    for kind in KIND_SEED:
        if kind.key in ('asset_value_stale','rent_renewal','loan_balance_stale','sgb_maturity') and db.get(NotificationKind, kind.key) is None:
            db.add(NotificationKind(**vars(kind)))
    db.commit()
    db.close()
    url = '/assets/reminder-settings'
    before = client.get(url, headers=headers)
    assert before.status_code == 200 and before.json()['family_weekly_cap'] == 1
    response = client.put(url, headers=headers, json={'kinds':[{'kind':'asset_value_stale','in_app':False,'email':False}]})
    assert response.status_code == 200
    pref = next(k for k in response.json()['kinds'] if k['kind'] == 'asset_value_stale')
    assert pref['in_app'] is False and pref['email'] is False
    assert client.put(url, headers=headers, json={'family_weekly_cap':2}).status_code == 422


@pytest.mark.parametrize('method,url,body', [
    ('get','/assets/reminder-settings',None), ('put','/assets/reminder-settings',{'kinds':[]}),
    ('get','/real-estate/properties/duplicates?pin=411001&type=flat&price=1',None),
    ('get','/real-estate/properties/00000000-0000-0000-0000-000000000001/ready-reckoner',None),
    ('post','/real-estate/properties/00000000-0000-0000-0000-000000000001/ready-reckoner',{'rate':'10','unit':'sqm'}),
    ('post','/real-estate/properties/00000000-0000-0000-0000-000000000001/ready-reckoner/use',{'value':'10','on':str(ON)}),
    ('get','/real-estate/properties/00000000-0000-0000-0000-000000000001/reminders',None),
    ('patch','/real-estate/properties/00000000-0000-0000-0000-000000000001/loan/00000000-0000-0000-0000-000000000002',{'rate':'1'}),
    ('delete','/real-estate/properties/00000000-0000-0000-0000-000000000001/loan/00000000-0000-0000-0000-000000000002',None),
])
def test_r8_routes_require_auth_and_consent(client, method, url, body):
    kwargs = {'json':body} if body is not None else {}
    assert getattr(client, method)(url, **kwargs).status_code == 401
    headers, _ = _signed_up_and_consented(client, '+919300009484')
    assert getattr(client, method)(url, headers=headers, **kwargs).status_code == 403


def test_r8_rr_with_rate_but_without_area_still_fills_reference(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    url = f'/real-estate/properties/{aid}/ready-reckoner'
    for rate in ('80000', '81000'):
        response = client.post(url, headers=headers, json={'rate':rate,'unit':'sqm'})
        assert response.status_code == 200 and response.json()['rate'] == rate
    rr = client.get(url, headers=headers).json()
    assert rr['rate'] == '81000' and rr['value'] is None
    prop = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert prop['ready_reckoner']['rr_source'] == 'typed'
    assert prop['ready_reckoner']['value'] is None
    assert len(prop['valuations']) == 1


def test_r8_balance_observation_on_same_day_is_not_replaced(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    lid = r8_loan(client, headers, aid)
    url = f'/real-estate/properties/{aid}/loan/{lid}'
    assert client.patch(url, headers=headers, json={'emi':'110','outstanding':'400',
        'as_on':'2026-08-01'}).status_code == 422
    db = _db(client)
    assert db.get(AssetLiability, UUID(lid)).emi == Decimal(100)
    rows = db.scalars(select(LiabilityBalance).where(LiabilityBalance.liability_id == UUID(lid))).all()
    assert len(rows) == 1 and rows[0].outstanding == Decimal(500)
    db.close()


def test_total_invested_counts_stamp_duty_once_and_capital_items_once(client, family):
    headers, _ = family
    response = add(client, headers, stamp_duty='450000',
        capital_items=[{'amount':'100000','flow_date':'2021-07-01'}])
    assert response.status_code == 201
    aid = response.json()['property']['id']
    db = _db(client)
    asset = db.get(Asset, UUID(aid))
    from app.services.real_estate import cost
    assert cost.total_invested(db, asset, ON) == Decimal('8050000')
    db.close()


def test_capital_items_limits(client, family):
    headers, _ = family
    item = {'amount':'1','flow_date':'2021-07-01'}
    assert add(client, headers, capital_items=[item] * 51).status_code == 422
    assert add(client, headers, capital_items=[{'amount':'1','flow_date':'2021-05-01'}]).status_code == 422
    assert add(client, headers, capital_items=[{'amount':'1','flow_date':'2027-01-01'}]).status_code == 422


def test_loan_edit_rejects_outstanding_above_amount_and_late_first_emi(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    lid = r8_loan(client, headers, aid)
    url = f'/real-estate/properties/{aid}/loan/{lid}'
    assert client.patch(url, headers=headers, json={'outstanding':'1300','as_on':'2026-08-02'}).status_code == 422
    assert client.patch(url, headers=headers, json={'first_emi_date':'2026-09-01'}).status_code == 422


def test_rr_use_same_value_same_day_is_idempotent(client, family):
    headers, _ = family
    aid = add(client, headers).json()['property']['id']
    url = f'/real-estate/properties/{aid}/ready-reckoner/use'
    for _ in range(2):
        assert client.post(url, headers=headers, json={'value':'9000000','on':str(ON)}).status_code == 200
    body = client.get(f'/real-estate/properties/{aid}', headers=headers).json()
    assert [v['source'] for v in body['valuations']].count('ready_reckoner') == 1


def test_difference_pct_zero_current_value_is_null():
    from app.services.real_estate import rr_card
    assert rr_card.difference_pct(Decimal(0), Decimal(100)) is None
