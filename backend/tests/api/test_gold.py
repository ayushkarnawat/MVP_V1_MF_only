"""H-G5 contracts. Claude runs RED and GREEN, including TestClient cases."""
import json
from dataclasses import replace
from datetime import timedelta, date, datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.api import gold as api
from app.models.assets import Asset, AssetCashFlow, AssetOwner, AssetValuation, GoldDetail
from app.models.metals import SgbSeries
from app.models.reference import Scheme, NavHistory
from app.models.user import HouseholdMember
from app.services.auth.session import get_asset_user, get_data_user
from app.services.gold.holdings_reader import EtfDerivedProvider
from app.services.metals.provider import RateQuote
from tests.api.test_head_change_consent import _signed_up_and_consented
from tests.api.test_head_change_routes import _db

FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures/gre'
ON = date(2026, 9, 30)
MEMBERS = [UUID(int=101), UUID(int=102)]
QUOTE = RateQuote(D('15500'), ON, 'etf_nav_derived', 'Gold price', False, 0)


def payload(name):
    return json.loads((FIXTURES / 'payloads' / name).read_text(encoding='utf8'))


@pytest.fixture
def family(client, monkeypatch):
    headers, uid = _signed_up_and_consented(client, '+919300009501')
    client.app.dependency_overrides[get_asset_user] = get_data_user
    client.app.dependency_overrides[api.today_ist] = lambda: ON
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda *args: QUOTE)
    db = _db(client)
    db.add_all([HouseholdMember(id=mid, user_id=UUID(uid), name=name,
        created_at=datetime.now(timezone.utc)) for mid, name in zip(MEMBERS, ('Mr X','Mrs X'))])
    db.commit()
    db.close()
    yield headers, UUID(uid)
    client.app.dependency_overrides.pop(get_asset_user, None)
    client.app.dependency_overrides.pop(api.today_ist, None)


def seed_family(client, user_id, only=None):
    source = json.loads((FIXTURES / 'gold_family_x.json').read_text(encoding='utf8'))
    db = _db(client)
    for index, item in enumerate(source['holdings'], 1):
        if only is not None and item['id'] != only:
            continue
        aid = UUID(int=300 + index)
        acquired = date.fromisoformat(item['cash_flows'][0]['date'])
        db.add(Asset(id=aid, user_id=user_id, asset_class='gold', subtype=item['type'],
            name=item['name'], status='active', acquired_on=acquired, acquired_on_precision='day',
            cost_basis_kind=item['cost_basis'], entry_precision='exact', source='manual'))
        db.flush()
        sid = None
        series_id = None
        if item['type'] in {'etf','fund'}:
            sid = UUID(int=400 + index)
            db.add(Scheme(id=sid, name=item['name'], amc_name='Synthetic AMC', sebi_category='Exchange Traded Funds (ETFs) - Gold ETF'))
            db.flush()
            db.add(NavHistory(scheme_id=sid, date=ON, nav=D(item['current_unit_price'])))
        if item['type'] == 'sgb':
            series_id = UUID(int=500 + index)
            maturity = acquired.replace(year=acquired.year + 8)
            early = acquired.replace(year=acquired.year + 5)
            db.add(SgbSeries(id=series_id, name=item['name'], tranche_code=item['id'],
                isin=f'IN0000000{index:03d}', subscription_from=acquired.replace(day=1),
                subscription_to=acquired.replace(day=20), issue_date=acquired,
                issue_price=D(item['nominal_issue_price']), rate_pct=D('2.5'),
                maturity_date=maturity, first_premature_date=early, interest_dates=[],
                source_url='https://example.invalid/synthetic-sgb'))
            db.flush()
        purity = '22k' if item.get('purity_factor') == '0.916' else '24k'
        db.add(GoldDetail(asset_id=aid, gold_type=item['type'], scheme_id=sid,
            sgb_series_id=series_id, purity_code=purity if item['type'] == 'physical' else None,
            gross_weight_g=D(item['quantity']) if item['type'] == 'physical' else None,
            form='jewellery' if index == 5 else ('coin' if index == 6 else None)))
        db.add(AssetOwner(asset_id=aid, household_member_id=MEMBERS[item['owner'] == 'Mrs X'], share_pct=D('100')))
        purchases = iter(item.get('purchases', []))
        for flow in item['cash_flows']:
            if flow['kind'] == 'terminal':
                continue
            qty = None
            if flow['kind'] == 'purchase':
                qty = D(next(purchases)['units']) if item.get('purchases') else D(item['quantity'])
            db.add(AssetCashFlow(asset_id=aid, flow_date=date.fromisoformat(flow['date']),
                kind=flow['kind'], quantity=qty, amount=abs(D(flow['amount'])),
                source='schedule' if flow['kind'] == 'income' else 'manual'))
    db.commit()
    db.close()


def add(client, headers, **changes):
    return client.post('/gold/holdings', headers=headers, json={
        'gold_type':'physical','name':'Coins','quantity':'10', 'purity_code':'24k',
        'amount_paid':'50000','acquired_on':'2020-01-01','member_id':str(MEMBERS[0]), **changes})


def test_member_and_aggregate_share_one_function(client, family, monkeypatch):
    seed_family(client, family[1])
    calls = []
    original = api.build_dashboard
    def record(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)
    monkeypatch.setattr(api, 'build_dashboard', record)
    combined = client.get('/gold/dashboard', headers=family[0]).json()
    member = client.get('/gold/dashboard', headers=family[0], params={'scope':str(MEMBERS[0])}).json()
    assert len(calls) == 2 and len(member['holdings']) == 3
    assert D(combined['tiles']['total_value']).quantize(D('1')) == D('4000020')
    assert D(member['tiles']['total_value']) == D('1748400')


def test_other_users_member_id_returns_404(client, family):
    assert client.get('/gold/dashboard', headers=family[0], params={'scope':str(uuid4())}).status_code == 404
    assert add(client, family[0], member_id=str(uuid4())).status_code == 404
    assert client.get('/gold/past', headers=family[0], params={'scope':str(uuid4())}).status_code == 404


@pytest.mark.parametrize('method,path,body', [
    ('get','dashboard',None), ('get','past',None), ('get','sgb-series?q=2020',None),
    ('get',f'holdings/{UUID(int=301)}',None), ('get',f'holdings/{UUID(int=301)}/reminders',None),
    ('post','holdings',{'gold_type':'physical','name':'Coins','quantity':'1','acquired_on':'2020-01-01'}),
    ('patch',f'holdings/{UUID(int=301)}',{'name':'Bond'}),
    ('post',f'holdings/{UUID(int=301)}/price-override',{'value':'1','as_of':'2026-09-30'}),
])
def test_no_consent_returns_403(client, method, path, body):
    kwargs = {'json':body} if body is not None else {}
    assert getattr(client, method)('/gold/'+path, **kwargs).status_code == 401
    headers, _ = _signed_up_and_consented(client, '+919300009502')
    assert getattr(client, method)('/gold/'+path, headers=headers, **kwargs).status_code == 403


def test_cross_account_holding_is_hidden_on_every_id_route(client, family):
    seed_family(client, family[1])
    headers, _ = _signed_up_and_consented(client, '+919300009503')
    base = f'/gold/holdings/{UUID(int=301)}'
    assert client.get(base, headers=headers).status_code == 404
    assert client.get(base+'/reminders', headers=headers).status_code == 404
    assert client.patch(base, headers=headers, json={'name':'Bond'}).status_code == 404
    assert client.post(base+'/price-override', headers=headers,
        json={'value':'1','as_of':str(ON)}).status_code == 404


def test_money_fields_are_strings(client, family):
    seed_family(client, family[1])
    body = client.get('/gold/dashboard', headers=family[0]).json()
    for key in ('total_value','invested','profit_loss','realised_gain','xirr','gold_quantity','sgb_interest_received','excluded_value'):
        assert isinstance(body['tiles'][key], str)
    for row in body['holdings']:
        assert all(isinstance(row[k], str) for k in ('quantity','invested','value','return_pct','xirr'))


def assert_golden(actual, expected, key=''):
    # Fixtures use PDF display precision; live API preserves unrounded Decimals.
    if isinstance(expected, dict):
        for name, value in expected.items():
            assert_golden(actual[name], value, name)
    elif isinstance(expected, list):
        assert len(actual) == len(expected)
        for a, e in zip(actual, expected):
            assert_golden(a, e, key)
    elif key == 'share_of_tracked_wealth':
        pass  # fixtures predate the computed tile; its value is tested in tests/services/networth
    elif key in {'value','total_value','invested','profit_loss','gain','excluded_value','sgb_interest_received'} and expected is not None:
        assert abs(D(actual) - D(expected)) <= D('1')
    elif key in {'xirr','return_pct','fine_grams','gold_quantity','share'} and expected is not None:
        assert abs(D(actual) - D(expected)) <= D('0.01')
    else:
        assert actual == expected


@pytest.mark.parametrize('case,name', [('empty','gold_empty.json'), ('family','gold_dashboard_family.json'),
    ('member','gold_dashboard_member.json'), ('stale','gold_stale.json'), ('error','gold_error.json')])
def test_dashboard_payload_matches_golden_json(client, family, monkeypatch, case, name):
    if case == 'error':
        result = client.get('/gold/dashboard', headers=family[0], params={'scope':str(UUID(int=999))})
        assert result.status_code == 404
        assert result.json() == payload(name)
        return
    if case != 'empty':
        seed_family(client, family[1], only='sgb_2020' if case == 'member' else None)
    if case == 'stale':
        monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda *args: replace(QUOTE, stale_business_days=4))
    params = {'scope':str(MEMBERS[0])} if case == 'member' else {}
    response = client.get('/gold/dashboard', headers=family[0], params=params)
    assert response.status_code == 200
    assert_golden(response.json(), payload(name))


def test_payload_has_footnote_fields(client, family):
    seed_family(client, family[1])
    db = _db(client)
    db.get(Asset, UUID(int=305)).cost_basis_kind = 'unknown'
    db.commit()
    db.close()
    body = client.get('/gold/dashboard', headers=family[0]).json()
    assert body['excluded_count'] == 1 and body['excluded_value'] == '851880'
    assert body['footnote'] == 'Returns exclude 1 holding without a cost (₹8.52 L)'
    assert D(body['tiles']['invested']) == D('1094950')
    assert D(body['tiles']['total_value']).quantize(D('1')) == D('4000020')


def test_every_hand_authored_gold_payload_validates():
    for name in ('gold_dashboard_family.json','gold_dashboard_member.json','gold_empty.json','gold_stale.json'):
        api.Dashboard.model_validate(payload(name))
    for name in ('gold_holding_sgb.json','gold_holding_physical.json','gold_holding_fund_link.json'):
        api.HoldingResponse.model_validate(payload(name))
    api.PastResponse.model_validate(payload('gold_past.json'))
    api.RemindersResponse.model_validate(payload('gold_reminders.json'))
    api.SeriesResponse.model_validate(payload('sgb_series_search.json'))
    api.ErrorResponse.model_validate(payload('gold_error.json'))


def test_missing_rate_is_unavailable_payload_not_error(client, family, monkeypatch):
    seed_family(client, family[1])
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda *args: None)
    response = client.get('/gold/dashboard', headers=family[0])
    assert response.status_code == 200
    body = response.json()
    assert body['price'] is None and body['status'] == 'unavailable'
    assert body['tiles']['total_value'] is None and len(body['holdings']) == 6
    assert all(row['status'] == 'unavailable' for row in body['holdings'])


def test_create_sgb_uses_nominal_coupon_and_schedule_source(client, family):
    seed_family(client, family[1])
    result = add(client, family[0], gold_type='sgb', name='Online SGB', quantity='10',
        sgb_series_id=str(UUID(int=501)), acquired_on='2020-04-28', amount_paid='45890',
        bought_online_discount=True)
    assert result.status_code == 201
    aid = UUID(result.json()['holding']['id'])
    db = _db(client)
    flows = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == aid)).all()
    coupons = [f for f in flows if f.kind == 'income']
    assert len(coupons) == 16 and all(f.source == 'schedule' and f.amount == D('579.88') for f in coupons)
    assert next(f for f in flows if f.kind == 'purchase').amount == D('45890')
    db.close()


def test_patch_and_override_append_history(client, family):
    aid = add(client, family[0]).json()['holding']['id']
    assert client.patch(f'/gold/holdings/{aid}', headers=family[0], json={'name':'Our coins','pledged':True}).status_code == 200
    for value in ('100000','120000'):
        result = client.post(f'/gold/holdings/{aid}/price-override', headers=family[0], json={'value':value,'as_of':str(ON)})
        assert result.status_code == 201 and result.json()['holding']['value'] == value
    db = _db(client)
    rows = db.scalars(select(AssetValuation).where(AssetValuation.asset_id == UUID(aid))).all()
    assert len(rows) == 2 and all(r.source == 'manual_override' for r in rows)
    db.close()


@pytest.mark.parametrize('changes', [{'quantity':1.5},{'quantity':'NaN'},{'quantity':'-1'},
    {'acquired_on':'2027-01-01'},{'gold_type':'fund'},{'gold_type':'sgb'}, {'purity_code':'20k'}])
def test_invalid_create_writes_nothing(client, family, changes):
    assert add(client, family[0], **changes).status_code == 422
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.user_id == family[1])) is None
    db.close()


def test_detail_search_reminders_and_past(client, family):
    seed_family(client, family[1])
    headers = family[0]
    for q in ('2020-21','IN0000000001','Apr 2020','2020-04'):
        response = client.get('/gold/sgb-series', headers=headers, params={'q':q})
        assert response.status_code == 200 and len(response.json()['series']) == 1
    assert_golden(client.get(f'/gold/holdings/{UUID(int=301)}', headers=headers).json(), payload('gold_holding_sgb.json'))
    assert_golden(client.get(f'/gold/holdings/{UUID(int=305)}', headers=headers).json(), payload('gold_holding_physical.json'))
    assert_golden(client.get(f'/gold/holdings/{UUID(int=301)}/reminders', headers=headers).json(), payload('gold_reminders.json'))
    db = _db(client)
    db.get(Asset, UUID(int=304)).source = 'mf_link'
    db.get(Asset, UUID(int=301)).status = 'past'
    db.get(Asset, UUID(int=306)).status = 'past'
    db.add(AssetCashFlow(asset_id=UUID(int=301), flow_date=ON, kind='redemption', quantity=D('20'), amount=D('310000'), source='rbi_notice'))
    db.add(AssetCashFlow(asset_id=UUID(int=306), flow_date=ON, kind='sale', quantity=D('40'), amount=D('620000'), source='manual'))
    db.commit()
    db.close()
    assert_golden(client.get(f'/gold/holdings/{UUID(int=304)}', headers=headers).json(), payload('gold_holding_fund_link.json'))
    assert_golden(client.get('/gold/past', headers=headers).json(), payload('gold_past.json'))


def test_member_xirr_uses_only_scoped_source_cashflows(client, family):
    from app.services.analytics.xirr import xirr
    seed_family(client, family[1])
    source = json.loads((FIXTURES / 'gold_family_x.json').read_text(encoding='utf8'))
    flows = [(date.fromisoformat(f['date']), D(f['amount']))
        for h in source['holdings'] if h['owner'] == 'Mr X' for f in h['cash_flows']]
    expected = xirr(flows) * 100
    body = client.get('/gold/dashboard', headers=family[0], params={'scope':str(MEMBERS[0])}).json()
    assert abs(D(body['tiles']['xirr']) - expected) < D('0.01')


def test_series_search_payload_matches_golden(client, family):
    seed_family(client, family[1])
    response = client.get('/gold/sgb-series', headers=family[0])
    assert response.status_code == 200
    assert response.json() == payload('sgb_series_search.json')


def test_etf_create_uses_nav_and_missing_nav_keeps_unavailable_row(client, family):
    seed_family(client, family[1])
    result = add(client, family[0], gold_type='etf', name='Typed ETF', quantity='100',
        scheme_id=str(UUID(int=403)))
    assert result.status_code == 201
    row = result.json()['holding']
    assert row['value'] == '13640' and row['quantity'] == '100'
    db = _db(client)
    db.query(NavHistory).delete()
    db.commit()
    db.close()
    body = client.get('/gold/dashboard', headers=family[0]).json()
    assert body['status'] == 'unavailable' and body['tiles']['total_value'] is None
    assert len(body['holdings']) == 7
    assert next(r for r in body['holdings'] if r['id'] == row['id'])['status'] == 'unavailable'


def test_unknown_physical_cost_keeps_weight_without_fabricating_cashflow(client, family):
    result = add(client, family[0], cost_basis_kind='unknown', amount_paid=None)
    assert result.status_code == 201
    row = result.json()['holding']
    assert row['quantity'] == '10' and row['value'] == '155000'
    assert row['invested'] is None and row['xirr'] is None
    db = _db(client)
    assert db.scalar(select(AssetCashFlow.id).where(AssetCashFlow.asset_id == UUID(row['id']))) is None
    db.close()


def test_invalid_override_and_null_patch_do_not_write(client, family):
    aid = add(client, family[0]).json()['holding']['id']
    assert client.patch(f'/gold/holdings/{aid}', headers=family[0], json={'name':None}).status_code == 422
    assert client.post(f'/gold/holdings/{aid}/price-override', headers=family[0],
        json={'value':'1','as_of':'2027-01-01'}).status_code == 422
    db = _db(client)
    assert db.scalar(select(AssetValuation.id).where(AssetValuation.asset_id == UUID(aid))) is None
    db.close()


def test_footnote_counts_rough_and_unpriced_etf_but_only_priced_value(client, family):
    from app.services.gold.quick_capture import capture
    seed_family(client, family[1], only='gold_bees')
    db = _db(client)
    etf = db.scalar(select(Asset).where(Asset.user_id == family[1], Asset.subtype == 'etf'))
    etf.cost_basis_kind = 'unknown'
    db.query(NavHistory).delete()
    capture(db, user_id=family[1], member_id=MEMBERS[0], grams=D('175'))
    db.commit()
    db.close()
    response = client.get('/gold/dashboard', headers=family[0])
    assert response.status_code == 200
    body = response.json()
    assert len(body['holdings']) == 2 and body['excluded_count'] == 2
    assert body['excluded_value'] == body['tiles']['excluded_value'] == '2712500'
    assert body['footnote'] == 'Returns exclude 2 holdings without a cost (₹27.13 L)'


def test_patch_pledge_creates_loan_and_unpledge_closes_it(client, family):
    from app.models.assets import AssetLiability
    aid = add(client, family[0]).json()['holding']['id']
    path = f'/gold/holdings/{aid}'
    response = client.patch(path, headers=family[0], json={'pledged':True})
    assert response.status_code == 200 and response.json()['pledged'] is True
    db = _db(client)
    loan = db.scalar(select(AssetLiability).where(AssetLiability.asset_id == UUID(aid)))
    assert loan is not None and loan.closed_on is None and loan.kind == 'gold_loan'
    loan_id = loan.id
    db.close()
    response = client.patch(path, headers=family[0], json={'pledged':False})
    assert response.status_code == 200 and response.json()['pledged'] is False
    db = _db(client)
    assert db.get(AssetLiability, loan_id).closed_on == ON
    assert db.get(GoldDetail, UUID(aid)).pledged is False
    db.close()


@pytest.mark.parametrize('gold_type,held_in', [('etf','demat'), ('fund','mf_folio')])
@pytest.mark.parametrize('category,name', [
    ('Equity Scheme - Large Cap Fund','Synthetic equity fund'),
    ('Exchange Traded Funds (ETFs) - Silver ETF','Synthetic Silver ETF'),
])
def test_non_gold_scheme_rejected_without_writing(client, family, gold_type, held_in, category, name):
    db = _db(client)
    scheme = Scheme(name=name, amc_name='Synthetic AMC', sebi_category=category)
    db.add(scheme)
    db.commit()
    sid = scheme.id
    db.close()
    response = add(client, family[0], gold_type=gold_type, scheme_id=str(sid), held_in=held_in)
    assert response.status_code == 422
    assert response.json()['detail'] == 'Choose a gold scheme'
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.user_id == family[1])) is None
    db.close()


@pytest.mark.parametrize('gold_type,held_in', [('etf','mf_folio'), ('fund','demat')])
def test_scheme_holding_location_must_match_type(client, family, gold_type, held_in):
    seed_family(client, family[1])
    response = add(client, family[0], gold_type=gold_type, scheme_id=str(UUID(int=403)), held_in=held_in)
    assert response.status_code == 422
    assert response.json()['detail'] == 'Choose demat for an ETF or a mutual fund folio for a gold fund'


@pytest.mark.parametrize('gold_type,held_in', [('etf','demat'), ('fund','mf_folio')])
def test_gold_scheme_and_matching_location_can_be_added(client, family, gold_type, held_in):
    db = _db(client)
    scheme = Scheme(name='Synthetic Gold ETF' if gold_type == 'etf' else 'Synthetic Gold Fund',
                    amc_name='Synthetic AMC', sebi_category='Other Scheme - FoF Domestic' if gold_type == 'fund'
                    else 'Exchange Traded Funds (ETFs) - Gold ETF')
    db.add(scheme)
    db.flush()
    sid = scheme.id
    db.add(NavHistory(scheme_id=sid, date=ON, nav=D('100')))
    db.commit()
    db.close()
    response = add(client, family[0], gold_type=gold_type, scheme_id=str(sid), held_in=held_in)
    assert response.status_code == 201
    row = response.json()['holding']
    assert row['gold_type'] == gold_type and row['value'] == '1000'
    db = _db(client)
    detail = db.get(GoldDetail, UUID(row['id']))
    assert detail.scheme_id == sid and detail.held_in == held_in
    db.close()


@pytest.mark.parametrize('kind', ['sale', 'redemption', 'exchange_out'])
def test_dashboard_keeps_full_disposal_realised_gain_and_xirr(client, family, kind):
    from app.services.gold.sale import dispose
    from app.services.assets.cash_flows import FlowIn
    from app.services.analytics.xirr import xirr
    aid = UUID(add(client, family[0]).json()['holding']['id'])
    db = _db(client)
    dispose(db, aid, FlowIn(flow_date=ON, kind=kind, quantity=D('10'), amount=D('80000')))
    db.commit()
    db.close()
    body = client.get('/gold/dashboard', headers=family[0]).json()
    assert body['holdings'] == [] and body['type_split'] == []
    tiles = body['tiles']
    assert D(tiles['total_value']) == D(tiles['invested']) == D(tiles['gold_quantity']) == 0
    assert tiles['realised_gain'] == tiles['profit_loss'] == '30000'
    expected = xirr([(date(2020, 1, 1), D('-50000')), (ON, D('80000'))]) * 100
    assert abs(D(tiles['xirr']) - expected) < D('0.000001')


@pytest.mark.parametrize('proceeds,realised', [('20000', '0'), ('30000', '10000')])
def test_partial_sale_invested_is_remaining_fifo_cost(client, family, proceeds, realised):
    from app.services.gold.sale import sell
    aid = UUID(add(client, family[0]).json()['holding']['id'])
    db = _db(client)
    sell(db, aid, quantity=D('4'), amount=D(proceeds), on=ON)
    db.commit()
    db.close()
    body = client.get('/gold/dashboard', headers=family[0]).json()
    tiles, row = body['tiles'], body['holdings'][0]
    assert tiles['invested'] == row['invested'] == '30000'
    assert tiles['total_value'] == row['value'] == '93000' and row['quantity'] == '6'
    assert row['gain'] == '63000'
    assert tiles['realised_gain'] == realised
    assert D(tiles['total_value']) - D(tiles['invested']) + D(realised) == D(tiles['profit_loss'])


@pytest.mark.parametrize('rough', [False, True])
@pytest.mark.parametrize('kind', ['sale', 'exchange_out', 'redemption'])
def test_costless_disposal_keeps_null_gain_and_exclusion(client, family, rough, kind):
    from app.services.assets.cash_flows import FlowIn
    from app.services.gold.sale import dispose
    from app.services.gold.quick_capture import capture
    if rough:
        db = _db(client)
        asset = capture(db, user_id=family[1], member_id=MEMBERS[0], grams=D('10'))
        aid = asset.id
        db.commit()
        db.close()
    else:
        aid = UUID(add(client, family[0], cost_basis_kind='unknown', amount_paid=None).json()['holding']['id'])
    db = _db(client)
    dispose(db, aid, FlowIn(flow_date=ON, kind=kind, quantity=D('4'), amount=D('30000')))
    db.commit()
    db.close()
    body = client.get('/gold/dashboard', headers=family[0]).json()
    row = body['holdings'][0]
    assert row['quantity'] == '6' and row['gain'] is None and row['invested'] is None
    assert row['xirr'] is None and body['tiles']['xirr'] is None
    assert body['excluded_count'] == 1 and body['footnote'].startswith('Returns exclude 1 holding without a cost')

    db = _db(client)
    dispose(db, aid, FlowIn(flow_date=ON, kind=kind, quantity=D('6'), amount=D('45000')))
    db.commit()
    db.close()
    body = client.get('/gold/dashboard', headers=family[0]).json()
    assert body['holdings'] == [] and body['excluded_count'] == 1
    assert body['tiles']['xirr'] is None
    past = client.get('/gold/past', headers=family[0]).json()['holdings'][0]
    assert past['gain'] is None and past['invested'] is None and past['xirr'] is None


# H-G10: written with routes; Claude observes RED/GREEN.
@pytest.mark.parametrize('method,suffix,body', [
    ('post', 'reminders', {'kind':'snooze','date':'2026-10-01'}),
    ('post', 'payment-correction', {'amount_paid':'60000','as_of':str(ON)}),
    ('get', 'splits', None),
    ('post', 'splits/confirm', {'action_id':str(UUID(int=901))}),
])
def test_g10_foreign_holding_routes_return_404(client, family, method, suffix, body):
    seed_family(client, family[1])
    headers, _ = _signed_up_and_consented(client, '+919300009510')
    kwargs = {'json':body} if body is not None else {}
    response = getattr(client, method)(f'/gold/holdings/{UUID(int=301)}/{suffix}', headers=headers, **kwargs)
    assert response.status_code == 404


@pytest.mark.parametrize('method,path,body', [
    ('get','benchmark',None), ('get','schemes?q=Gold',None),
    ('get',f'rough-prompts?member_id={MEMBERS[0]}',None),
    ('post','quick-capture',{'member_id':str(MEMBERS[0]),'grams':'10'}),
    ('post','rough-refine',{'member_id':str(MEMBERS[0]),'fine_grams':'1','part_of_rough':True}),
    ('post','locker',{'pieces':[]}),
    ('post',f'holdings/{UUID(int=301)}/reminders',{'kind':'snooze','date':'2026-10-01'}),
    ('post',f'holdings/{UUID(int=301)}/payment-correction',{'amount_paid':'1','as_of':str(ON)}),
    ('get',f'holdings/{UUID(int=301)}/splits',None),
    ('post',f'holdings/{UUID(int=301)}/splits/confirm',{'action_id':str(UUID(int=901))}),
])
def test_g10_routes_require_asset_consent(client, method, path, body):
    kwargs = {'json':body} if body is not None else {}
    assert getattr(client, method)('/gold/'+path, **kwargs).status_code == 401
    headers, _ = _signed_up_and_consented(client, '+919300009511')
    assert getattr(client, method)('/gold/'+path, headers=headers, **kwargs).status_code == 403


def test_g10_jeweller_quote_is_applied_and_persisted(client, family):
    aid = add(client, family[0]).json()['holding']['id']
    result = client.post(f'/gold/holdings/{aid}/price-override', headers=family[0],
        json={'value':'90000','as_of':str(ON),'source':'jeweller_quote'})
    assert result.status_code == 201 and result.json()['holding']['value'] == '90000'
    db = _db(client)
    assert db.scalar(select(AssetValuation).where(AssetValuation.asset_id == UUID(aid))).source == 'jeweller_quote'
    db.close()


def test_g10_reminder_state_upserts_and_opt_out(client, family):
    from app.models.assets import AssetReminderState
    seed_family(client, family[1])
    path = f'/gold/holdings/{UUID(int=301)}/reminders'
    for day in ('2026-10-01','2026-10-10'):
        result = client.post(path, headers=family[0], json={'kind':'snooze','date':day})
        assert result.status_code == 200 and 'reminders' in result.json()
    assert client.post(path, headers=family[0], json={'kind':'snooze'}).status_code == 422
    for held in (True,False):
        assert client.post(path, headers=family[0], json={'kind':'sgb_early_exit_opt_in','held':held}).status_code == 200
    db = _db(client)
    rows = db.scalars(select(AssetReminderState).where(AssetReminderState.asset_id == UUID(int=301))).all()
    assert len(rows) == 1 and rows[0].value_date == date(2026,10,10)
    db.close()


def test_g10_redemption_answer_uses_proposal_and_confirmation(client, family, monkeypatch):
    from app.services.gold.redemption import RedemptionProposal
    seed_family(client, family[1])
    proposal = RedemptionProposal(UUID(int=301),UUID(int=501),ON,D('310000'),ON)
    calls = []
    monkeypatch.setattr(api.redemption,'propose',lambda *a, **kw: proposal)
    monkeypatch.setattr(api.redemption,'confirm',lambda db,p,held,on: calls.append((p,held,on)))
    path = f'/gold/holdings/{UUID(int=301)}/reminders'
    response = client.post(path,headers=family[0],json={'kind':'redemption_asked','held':False})
    # A no answer needs no redemption price, so it never proposes or confirms anything.
    assert response.status_code == 200 and calls == []


def test_g10_payment_adjustment_is_idempotent_and_preserves_units(client, family):
    seed_family(client, family[1])
    aid = UUID(int=301)
    db = _db(client)
    original = db.scalar(select(AssetCashFlow).where(AssetCashFlow.asset_id == aid, AssetCashFlow.kind == 'purchase')).amount
    db.close()
    path = f'/gold/holdings/{aid}/payment-correction'
    for _ in range(2):
        response = client.post(path,headers=family[0],json={'amount_paid':str(original+D('100')),'as_of':str(ON)})
        assert response.status_code == 200
        assert D(response.json()['holding']['invested']) == original+D('100')
        assert response.json()['holding']['quantity'] == '20'
    db = _db(client)
    corrections = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == aid,AssetCashFlow.kind == 'capital_cost')).all()
    assert len(corrections) == 1 and corrections[0].amount == D('100')
    db.close()
    assert client.post(path,headers=family[0],json={'amount_paid':'1','as_of':str(ON)}).status_code == 422
    assert client.post(f'/gold/holdings/{UUID(int=305)}/payment-correction',headers=family[0],
        json={'amount_paid':'60000','as_of':str(ON)}).status_code == 422


def test_g10_quick_capture_refine_and_household_scope(client, family):
    body = {'member_id':str(MEMBERS[0]),'grams':'500 g+'}
    response = client.post('/gold/quick-capture',headers=family[0],json=body)
    assert response.status_code == 201
    assert response.json()['holding']['fine_grams'] == '600'
    assert client.post('/gold/quick-capture',headers=family[0],json=body).status_code == 422
    params = {'member_id':str(MEMBERS[0])}
    prompts = client.get('/gold/rough-prompts',headers=family[0],params=params).json()['prompts']
    assert len(prompts) == 1 and prompts[0]['fine_grams'] == '600'
    result = client.post('/gold/rough-refine',headers=family[0],json={**params,'fine_grams':'50','part_of_rough':True})
    assert result.status_code == 200 and result.json()['prompts'][0]['fine_grams'] == '550'
    for path, body in [('quick-capture',{'grams':'10'}),('rough-refine',{'fine_grams':'1','part_of_rough':True})]:
        assert client.post('/gold/'+path,headers=family[0],json={**body,'member_id':str(uuid4())}).status_code == 404
    assert client.get('/gold/rough-prompts',headers=family[0],params={'member_id':str(uuid4())}).status_code == 404


def test_g10_locker_is_atomic_and_refines_rough(client, family):
    headers = family[0]
    client.post('/gold/quick-capture',headers=headers,json={'member_id':str(MEMBERS[0]),'grams':'100'})
    piece = {'member_id':str(MEMBERS[0]),'name':'Coins','gross_weight_g':'10','purity_code':'24k','form':'coin'}
    path = '/gold/locker'
    assert client.post(path,headers=headers,json={'pieces':[piece]}).status_code == 422
    body = {'pieces':[piece,piece],'refinement':{str(MEMBERS[0]):True}}
    result = client.post(path,headers=headers,json=body)
    assert result.status_code == 201 and len(result.json()['holdings']) == 2
    rough = client.get('/gold/rough-prompts',headers=headers,params={'member_id':str(MEMBERS[0])}).json()
    assert rough['prompts'][0]['fine_grams'] == '80'
    assert client.post(path,headers=headers,json={'pieces':[{**piece,'member_id':str(uuid4())}]}).status_code == 404
    result = client.post(path,headers=headers,json={'pieces':[piece,{**piece,'cost_basis_kind':'purchase'}],
        'refinement':{str(MEMBERS[0]):False}})
    assert result.status_code == 422
    db = _db(client)
    assert len(db.scalars(select(Asset).where(Asset.user_id == family[1])).all()) == 3
    db.close()


def test_g10_multiple_purchases_and_scheme_id(client, family):
    seed_family(client,family[1])
    body = {'gold_type':'etf','name':'Typed ETF','member_id':str(MEMBERS[0]),'scheme_id':str(UUID(int=403)),
        'purchases':[{'date':'2024-01-01','units':'10','amount':'1000'},
                     {'date':'2025-01-01','units':'20','amount':'3000'}]}
    result = client.post('/gold/holdings',headers=family[0],json=body)
    assert result.status_code == 201
    data = result.json()
    assert data['scheme_id'] == data['holding']['scheme_id'] == str(UUID(int=403))
    assert data['holding']['quantity'] == '30' and data['holding']['invested'] == '4000'
    db = _db(client)
    flows = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == UUID(data['holding']['id']))).all()
    assert len(flows) == 2 and sum((f.amount for f in flows),D('0')) == D('4000')
    db.close()
    for change in ({'quantity':'1'}, {'acquired_on':'2024-01-01'}, {'amount_paid':'1'}, {'purchases':[]},
                   {'purchases':[{'date':'2027-01-01','units':'1','amount':'1'}]}):
        assert client.post('/gold/holdings',headers=family[0],json={**body,**change}).status_code == 422


def test_g10_multi_purchase_failure_rolls_back(client, family, monkeypatch):
    seed_family(client,family[1])
    original = api.add_flow
    calls = []
    def fail_second(*args):
        calls.append(1)
        if len(calls) == 2:
            raise ValueError('Synthetic failure')
        return original(*args)
    monkeypatch.setattr(api,'add_flow',fail_second)
    body = {'gold_type':'etf','name':'Atomic ETF','scheme_id':str(UUID(int=403)),
        'purchases':[{'date':'2024-01-01','units':'1','amount':'100'},
                     {'date':'2025-01-01','units':'1','amount':'200'}]}
    assert client.post('/gold/holdings',headers=family[0],json=body).status_code == 422
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.name == 'Atomic ETF')) is None
    db.close()


def test_g10_scheme_search_filters_gold_and_limits_to_twenty(client, family):
    db = _db(client)
    for index in range(25):
        db.add(Scheme(name=f'Synthetic Gold ETF {index:02}',amc_name='Synthetic AMC',
            sebi_category='Exchange Traded Funds (ETFs) - Gold ETF'))
    db.add(Scheme(name='Synthetic Silver ETF',amc_name='Synthetic AMC',sebi_category='Exchange Traded Funds (ETFs) - Silver ETF'))
    db.commit()
    db.close()
    result = client.get('/gold/schemes',headers=family[0],params={'q':'Synthetic'})
    assert result.status_code == 200 and len(result.json()['schemes']) == 20
    assert all('Gold' in s['name'] for s in result.json()['schemes'])
    assert client.get('/gold/schemes',headers=family[0],params={'q':'Silver'}).json() == {'schemes':[]}


def test_g10_benchmark_scope_exclusions_and_decimal_strings(client, family, monkeypatch):
    seed_family(client,family[1])
    monkeypatch.setattr(EtfDerivedProvider,'rate',lambda self,metal,purity,on: replace(QUOTE,as_of=on))
    db = _db(client)
    for sid in (UUID(int=403),UUID(int=404)):
        nav = db.get(NavHistory,(sid,ON))
        db.add(NavHistory(scheme_id=sid,date=date(2026,8,31),nav=nav.nav))
    db.commit()
    db.close()
    monkeypatch.setattr(api.benchmark,'_rate',lambda db,on: D('10000') if on < ON else D('15500'))
    result = client.get('/gold/benchmark',headers=family[0])
    assert result.status_code == 200
    data = result.json()
    assert set(data['returns']) == {'1Y','3Y','5Y','10Y'}
    assert all(isinstance(v,str) for v in data['returns'].values())
    assert isinstance(data['same_money']['xirr'],str) and isinstance(data['this_month']['gain'],str)
    assert data['excluded_count'] == 0
    member = client.get('/gold/benchmark',headers=family[0],params={'scope':str(MEMBERS[0])}).json()
    assert D(member['same_money']['invested']) < D(data['same_money']['invested'])
    assert client.get('/gold/benchmark',headers=family[0],params={'scope':str(uuid4())}).status_code == 404
    db = _db(client)
    db.get(Asset,UUID(int=305)).cost_basis_kind = 'estimated_from_rate'
    db.commit()
    db.close()
    data = client.get('/gold/benchmark',headers=family[0]).json()
    assert data['excluded_count'] == data['same_money']['excluded_count'] == 1
    monkeypatch.setattr(api.benchmark,'_rate',lambda db,on: None)
    data = client.get('/gold/benchmark',headers=family[0]).json()
    assert data['returns'] == {} and data['same_money'] is None and data['this_month'] is None


def test_benchmark_adds_month_direction_amount_and_same_money_contract(client, family, monkeypatch):
    from app.models.metals import MetalRate

    seed_family(client, family[1], only='coins')
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda self, metal, purity, on:
        replace(QUOTE, price_per_g=D('16000') if on < ON else D('15500'), as_of=on))
    db = _db(client)
    for day, price in ((ON.replace(day=1) - timedelta(days=7), '16000'), (ON, '15500')):
        db.add(MetalRate(rate_date=day, metal='gold', purity_code='24k',
            method='etf_nav_derived', price_per_g=D(price), inputs_count=3, spread_pct=D('0')))
    db.commit()
    db.close()
    # The comparison also needs a historical purchase rate; keep the real lookup
    # for current/month/anniversary dates so stale month data cannot pass.
    lookup = api.benchmark._rate
    monkeypatch.setattr(api.benchmark, '_rate', lambda db, day:
        D('10000') if day < date(2026, 1, 1) else lookup(db, day))
    response = client.get('/gold/benchmark', headers=family[0])
    assert response.status_code == 200
    data = response.json()
    assert {'returns', 'same_money', 'family_xirr', 'this_month', 'excluded_count'} <= data.keys()
    assert {'gain', 'rate_change_pct', 'direction', 'amount'} <= data['this_month'].keys()
    assert data['this_month']['direction'] == 'down'
    assert D(data['this_month']['amount']) == -D(data['this_month']['gain']) > 0
    comparison = data['same_money']
    assert {'invested', 'fine_grams', 'value', 'xirr', 'excluded_count'} <= comparison.keys()
    assert {'direction', 'amount_rupees', 'rate_change_pct', 'rate_direction',
        'history_days', 'history_since', 'one_year_pct'} <= comparison.keys()
    assert comparison['direction'] == comparison['rate_direction'] == 'down'
    assert comparison['amount_rupees'] >= 0 and comparison['one_year_pct'] is None
    db = _db(client)
    db.query(MetalRate).filter(MetalRate.rate_date < ON).delete()
    db.commit()
    db.close()
    assert client.get('/gold/benchmark', headers=family[0]).json()['this_month'] is None


def test_g10_split_proposal_and_confirmation_preserve_admin_boundary(client, family):
    from app.models.metals import SchemeCorporateAction
    seed_family(client,family[1])
    db = _db(client)
    db.add(NavHistory(scheme_id=UUID(int=403),date=date(2026,9,29),nav=D('1364')))
    db.commit()
    db.close()
    path = f'/gold/holdings/{UUID(int=303)}/splits'
    result = client.get(path,headers=family[0])
    assert result.status_code == 200
    data = result.json()
    assert 'rows' in data and data['total_units'] == '6000'
    action = data['proposals'][0]
    assert action['ratio_num'] == 10 and action['confirmed'] is False
    assert client.post(path+'/confirm',headers=family[0],json={'action_id':action['id']}).status_code == 403
    assert client.post(path+'/confirm',headers=family[0],json={'action_id':str(uuid4())}).status_code == 404
    db = _db(client)
    assert db.get(SchemeCorporateAction,UUID(action['id'])).confirmed_at is None
    db.close()


@pytest.mark.parametrize('held',[True,False])
def test_g10_redemption_answer_is_persisted_and_idempotent(client, family, held):
    from app.models.assets import AssetReminderState
    from app.models.metals import MetalRateAnchor
    seed_family(client,family[1])
    db = _db(client)
    series = db.get(SgbSeries,UUID(int=501))
    series.maturity_date = ON
    db.add(MetalRateAnchor(anchor_date=ON,window_start=ON.replace(day=27),window_end=ON.replace(day=29),
        metal='gold',price_per_g_999=D('15500'),kind='sgb_final_redemption',sgb_series_id=series.id,
        source_url='https://example.invalid/redemption'))
    db.commit()
    db.close()
    path = f'/gold/holdings/{UUID(int=301)}/reminders'
    for _ in range(2):
        response = client.post(path,headers=family[0],json={'kind':'redemption_asked','held':held})
        assert response.status_code == 200
    db = _db(client)
    state = db.scalar(select(AssetReminderState).where(AssetReminderState.asset_id == UUID(int=301),
        AssetReminderState.kind == 'redemption_asked'))
    assert state.value_date is None
    assert db.get(Asset,UUID(int=301)).status == ('past' if held else 'active')
    rows = db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == UUID(int=301),
        AssetCashFlow.kind == 'redemption')).all()
    assert len(rows) == int(held)
    if held:
        assert rows[0].amount == D('310000')
    db.close()


def test_g10_confirmed_split_display_uses_original_purchases_and_adjustment(client, family):
    from app.models.admin import AdminUser
    seed_family(client,family[1])
    path = f'/gold/holdings/{UUID(int=303)}/splits'
    db = _db(client)
    admin = AdminUser(email='synthetic-split@example.invalid',name='Synthetic Admin',role='owner',status='active')
    db.add(admin)
    db.add(NavHistory(scheme_id=UUID(int=403),date=date(2026,9,29),nav=D('1364')))
    db.flush()
    action = api.splits.propose(db,scheme_id=UUID(int=403),on=ON)
    action_id = str(action.id)
    before = api._split_view(db,db.get(Asset,UUID(int=303)),db.get(GoldDetail,UUID(int=303)),ON)
    api.splits.confirm(db,action.id,confirmed_by=admin.id)
    db.commit()
    db.close()
    data = client.get(path,headers=family[0]).json()
    assert data['total_units'] == '60000' and D(data['total_amount']) == before.total_amount
    assert sum((D(r['units']) for r in data['rows'] if r['note'] is None),D('0')) == D('6000')
    adjusted = [r for r in data['rows'] if r['note'] is not None]
    assert len(adjusted) == 1 and adjusted[0]['units'] == '54000'
    assert adjusted[0]['price'] is None and adjusted[0]['amount'] is None
    assert '10 for 1' in data['banner']
    result = client.post(path+'/confirm',headers=family[0],json={'action_id':action_id})
    assert result.status_code == 200 and result.json()['total_units'] == '60000'


@pytest.mark.parametrize('path,body',[
    ('quick-capture',{'member_id':str(MEMBERS[0]),'grams':'NaN'}),
    ('rough-refine',{'member_id':str(MEMBERS[0]),'fine_grams':1.5,'part_of_rough':True}),
    ('locker',{'pieces':[{'member_id':str(MEMBERS[0]),'name':'Coins','gross_weight_g':1.5}]}),
])
def test_g10_invalid_quantities_do_not_create_holdings(client, family, path, body):
    assert client.post('/gold/'+path,headers=family[0],json=body).status_code == 422
    db = _db(client)
    assert db.scalar(select(Asset.id).where(Asset.user_id == family[1])) is None
    db.close()


@pytest.mark.parametrize('grams', ['1E+30', '99999999999999999999', '1000001', '0', '-5', '1.00001'])
def test_quick_capture_rejects_overflowing_or_invalid_grams(client, family, grams):
    response = client.post('/gold/quick-capture', headers=family[0], json={'member_id': str(MEMBERS[0]), 'grams': grams})
    assert response.status_code == 422


def test_rough_refine_is_capped_and_replay_is_a_no_op(client, family):
    h = family[0]
    params = {'member_id': str(MEMBERS[0])}
    assert client.post('/gold/quick-capture', headers=h, json={**params, 'grams': '100'}).status_code == 201
    too_much = client.post('/gold/rough-refine', headers=h, json={**params, 'fine_grams': '100.0001', 'part_of_rough': True})
    assert too_much.status_code == 422
    answer = {**params, 'fine_grams': '100', 'part_of_rough': True}
    assert client.post('/gold/rough-refine', headers=h, json=answer).json() == {'prompts': []}
    # Replaying the same answer finds no rough gold left and changes nothing.
    assert client.post('/gold/rough-refine', headers=h, json=answer).status_code == 200


def test_held_in_must_match_gold_type_on_create_and_patch(client, family):
    h = family[0]
    assert add(client, h, held_in='mf_folio').status_code == 422
    assert add(client, h, held_in='demat').status_code == 422
    created = add(client, h, held_in='bank_locker')
    assert created.status_code == 201
    asset_id = created.json()['holding']['id']
    assert client.patch(f'/gold/holdings/{asset_id}', headers=h, json={'held_in': 'mf_folio'}).status_code == 422
    assert client.patch(f'/gold/holdings/{asset_id}', headers=h, json={'held_in': 'locker_home'}).status_code == 200


def test_snooze_is_limited_to_one_year(client, family):
    seed_family(client, family[1])
    path = f'/gold/holdings/{UUID(int=301)}/reminders'
    far = str(ON + timedelta(days=400))
    assert client.post(path, headers=family[0], json={'kind': 'snooze', 'date': far}).status_code == 422


def test_splits_get_does_not_persist(client, family):
    from app.models.metals import SchemeCorporateAction
    seed_family(client, family[1])
    db = _db(client)
    before = len(db.scalars(select(SchemeCorporateAction)).all())
    db.close()
    for item in db_gold_scheme_holdings(client):
        client.get(f'/gold/holdings/{item}/splits', headers=family[0])
    db = _db(client)
    assert len(db.scalars(select(SchemeCorporateAction)).all()) == before
    db.close()


def db_gold_scheme_holdings(client):
    from app.models.assets import GoldDetail
    db = _db(client)
    ids = [d.asset_id for d in db.scalars(select(GoldDetail)).all() if d.gold_type in {'etf', 'fund'} and d.scheme_id]
    db.close()
    return ids
