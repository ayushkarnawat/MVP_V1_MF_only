"""Throw-away QA probes (read-only against app code). Copy into backend/tests/api/ of a gre-rc5 worktree and run:
   python -m pytest tests/api/test_qa_gold_re.py -s -q   (all data invented)."""
import asyncio, csv
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, func

from app.api import gold as api
from app.api import real_estate as re_api
from app.models.assets import Asset, PropertyDetail
from app.models.app_settings import AppSetting
from app.models.folio import Folio
from app.models.metals import MetalRate, MetalRateAnchor
from app.models.real_estate_ref import StampDutyRule, PinDirectory
from app.models.reference import Scheme, NavHistory
from app.models.user import HouseholdMember
from app.services.auth.session import get_asset_user, get_data_user
from app.services.gold.holdings_reader import EtfDerivedProvider
from app.services.metals.provider import RateQuote
from app.services.settings import clear_settings_cache
from tests.api.test_head_change_consent import _signed_up_and_consented
from tests.api.test_head_change_routes import _db

ON = date(2026, 12, 14)
M = [UUID(int=901), UUID(int=902)]
PIN_CSV = Path(__file__).resolve().parents[3] / 'qa_synthetic_pin.csv'


@pytest.fixture
def fam(client, monkeypatch):
    headers, uid = _signed_up_and_consented(client, '+919300009777')
    client.app.dependency_overrides[get_asset_user] = get_data_user
    client.app.dependency_overrides[api.today_ist] = lambda: ON
    client.app.dependency_overrides[re_api.today_ist] = lambda: ON
    q = RateQuote(D('10883'), ON, 'etf_nav_derived', 'Gold price', False, 0)
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda self, metal, purity, on: replace(q, as_of=on))
    db = _db(client)
    db.add_all([HouseholdMember(id=m, user_id=UUID(uid), name=n, created_at=datetime.now(timezone.utc))
                for m, n in zip(M, ('Synth A', 'Synth B'))])
    db.commit(); db.close()
    yield headers, UUID(uid)
    for k in (get_asset_user, api.today_ist, re_api.today_ist):
        client.app.dependency_overrides.pop(k, None)


def gold_scheme(db, name, cat):
    s = Scheme(name=name, amc_name='Synthetic AMC', sebi_category=cat)
    db.add(s); db.flush(); return s.id


def fund_body(sid, **kw):
    return {'gold_type': 'fund', 'name': 'Synthetic Gold Fund', 'scheme_id': str(sid), 'acquired_on': '2026-01-01',
            'quantity': '10', 'amount_paid': '1000', 'cost_basis_kind': 'purchase', 'member_id': str(M[0]), **kw}


def test_gr06_both_orders(client, fam):
    h, _ = fam
    db = _db(client)
    s1 = gold_scheme(db, 'Synthetic Gold Fund', 'Other Scheme - FoF Domestic')
    s2 = gold_scheme(db, 'Synthetic Gold Fund Two', 'Other Scheme - FoF Domestic')
    for s in (s1, s2):
        db.add(NavHistory(scheme_id=s, date=ON, nav=D('100')))
    db.add(Folio(household_member_id=M[0], scheme_id=s1, folio_number='SYN1')); db.commit(); db.close()
    r = client.post('/gold/holdings', headers=h, json=fund_body(s1))
    print('A folio-first ->', r.status_code, r.json().get('detail'))
    assert r.status_code == 409 and r.json()['detail'] == 'This fund is already in your mutual fund holdings.'
    r = client.post('/gold/holdings', headers=h, json=fund_body(s2, name='Two'))
    print('B manual-first ->', r.status_code)
    db = _db(client); db.add(Folio(household_member_id=M[0], scheme_id=s2, folio_number='SYN2')); db.commit()
    n = db.scalar(select(func.count()).select_from(Asset).where(Asset.subtype == 'fund')); db.close()
    print('B then folio created later (as a CAS import would): no guard on that path; manual fund assets =', n)
    # ETF is demat so is never blocked
    s3 = None


def seed_rates(db, days=218, special=None):
    start = ON - timedelta(days=days - 1)
    for i in range(days):
        d = start + timedelta(days=i)
        base = D('10883') if d > date(2026, 11, 30) else D('14970')
        for p, f in (('24k', D('1')), ('22k', D('0.916')), ('18k', D('0.75')), ('14k', D('0.585'))):
            db.add(MetalRate(rate_date=d, metal='gold', purity_code=p, method='etf_nav_derived',
                             price_per_g=(base * f), inputs_count=3, spread_pct=D('0.5')))
    db.flush()


def test_gq1_gq2_gq3(client, fam):
    h, _ = fam
    db = _db(client)
    sid = gold_scheme(db, 'Synthetic Gold ETF', 'Exchange Traded Funds (ETFs) - Gold ETF')
    start = ON - timedelta(days=217)
    for i in range(218):
        d = start + timedelta(days=i)
        db.add(NavHistory(scheme_id=sid, date=d, nav=D('128') if d <= date(2026, 11, 30) else D('108')))
    seed_rates(db); db.commit(); db.close()
    r = client.post('/gold/holdings', headers=h, json={'gold_type': 'etf', 'name': 'Synthetic ETF', 'scheme_id': str(sid),
        'acquired_on': '2026-06-01', 'quantity': '100', 'amount_paid': '9000', 'cost_basis_kind': 'purchase', 'member_id': str(M[0])})
    assert r.status_code == 201, r.text
    # necklace known price, 15 Apr 2026 (purchase kind)
    r = client.post('/gold/holdings', headers=h, json={'gold_type': 'physical', 'name': 'Necklace', 'quantity': '24', 'purity_code': '22k',
        'amount_paid': '150000', 'acquired_on': '2026-04-15', 'member_id': str(M[0])}); assert r.status_code == 201, r.text
    # chain, estimated, year 2026 -> frontend sends 2026-01-01 precision year
    r = client.post('/gold/locker', headers=h, json={'pieces': [{'member_id': str(M[0]), 'name': 'Chain', 'gross_weight_g': '12',
        'purity_code': '22k', 'form': 'jewellery', 'acquired_on': '2026-01-01', 'acquired_on_precision': 'year',
        'cost_basis_kind': 'estimated_from_rate'}]}); print('chain', r.status_code, r.text[:300]); assert r.status_code == 201, r.text
    db = _db(client)
    avg = db.scalar(select(func.avg(MetalRate.price_per_g)).where(MetalRate.purity_code == '24k', MetalRate.rate_date >= date(2026, 1, 1)))
    print('GQ2 mean of stored 24k rows in 2026 (only', 218, 'days exist):', avg)
    fine = D('12') * D('0.916')
    print('GQ2 expected estimate = fine', fine, 'x avg x 1.12 =', fine * D(str(avg)) * D('1.12'))
    db.close()
    for h2 in client.get('/gold/dashboard', headers=h).json()['holdings']:
        print('GQ3', h2['name'], h2['gold_type'], 'acq', h2.get('acquired_on'), 'invested', h2.get('invested'), 'xirr', h2.get('xirr'), 'chip', h2.get('chip'))
    d = client.get('/gold/dashboard', headers=h).json()['tiles']; print('GQ3 family xirr tile', d['xirr'])
    b = client.get('/gold/benchmark', headers=h).json()
    print('GQ1 benchmark returns (218 days of rates):', b['returns'], ' this_month:', b['this_month'])
    print('GQ1 ETF NAV change 128->108 =', (D('108') / D('128') - 1) * 100, ' rate change 14970->10883 =', (D('10883') / D('14970') - 1) * 100)
    # sparse old rows: 1Y compares with the latest row on or before ON-1y, however old
    db = _db(client)
    db.query(MetalRate).filter(MetalRate.rate_date < date(2026, 12, 1)).delete()
    db.add(MetalRate(rate_date=date(2015, 12, 31), metal='gold', purity_code='24k', method='etf_nav_derived', price_per_g=D('2600'), inputs_count=1, spread_pct=D('0')))
    db.commit(); db.close()
    print('GQ1 with one 2015 row:', client.get('/gold/benchmark', headers=h).json()['returns'])


def test_gr07_g3_stale(client, fam, monkeypatch):
    from app.services.metals import rate_engine
    h, _ = fam
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda self, metal, purity, on: rate_engine.daily_rate(self.db, on, purity))
    db = _db(client)
    old = ON - timedelta(days=9)  # Sat 5 Dec; 7 business days before Mon 14 Dec
    db.add(MetalRate(rate_date=old, metal='gold', purity_code='24k', method='etf_nav_derived', price_per_g=D('10883'), inputs_count=3, spread_pct=D('0.5')))
    db.add(MetalRateAnchor(anchor_date=ON - timedelta(days=20), window_start=ON - timedelta(days=50), window_end=ON - timedelta(days=20),
        metal='gold', price_per_g_999=D('10800'), kind='rbi_statistics', source_url='https://example.invalid/syn'))
    db.commit()
    r = client.post('/gold/holdings', headers=h, json={'gold_type': 'physical', 'name': 'Coins', 'quantity': '10', 'purity_code': '24k',
        'amount_paid': '90000', 'acquired_on': '2026-01-01', 'member_id': str(M[0])})
    print('add physical while stale ->', r.status_code, r.text[:200])
    for limit in (None, 10, 1):
        if limit is not None:
            db.add(AppSetting(key='gold.stale_business_days', value=limit, effective_from=date(2020, 1, 1), approved_by='qa'))
            db.commit(); clear_settings_cache()
        q = rate_engine.daily_rate(db, ON, '24k')
        d = client.get('/gold/dashboard', headers=h).json()
        print(f'GR07 setting={limit}: quote as_of={q.as_of} stale_bd={q.stale_business_days} label_blocked={q.label_blocked} label={q.label!r}'
              f' | API status={d["status"]} price={d["price"] and (d["price"]["price_per_g"], d["price"]["as_of"], d["price"]["stale_business_days"], d["price"]["label_blocked"])}'
              f' tile_value={d["tiles"]["total_value"]} row_status={[x["status"] for x in d["holdings"]]}')
    db.close()


def test_gs1_gp1_gh_re(client, fam):
    import sys
    sys.path.insert(0, '.')
    from scripts.jobs.refresh_pin_directory_monthly import load_csv
    from app.services.real_estate.stamp_duty import load_seed
    from app.services.networth.aggregator import compute_networth
    h, uid = fam
    db = _db(client)
    print('GS1 stamp rules in db before seed:', db.scalar(select(func.count()).select_from(StampDutyRule)))
    if not db.scalar(select(func.count()).select_from(StampDutyRule)):
        load_seed(db); db.commit()
    print('GP1 PIN lookup before load:', client.get('/places/pin/110001', headers=h).json())
    n = load_csv(db, Path(__file__).resolve().parents[3] / 'Docs/orchestration/qa-synthetic-2026-12-15/gold-re/synthetic_pin_directory.csv') if False else 0
    db.close()
    csvp = Path(__import__('os').environ['SYNTH_PIN'])
    db = _db(client); n = load_csv(db, csvp); db.commit(); db.close()
    print('GP1 loaded rows:', n)
    for pin in ('110001', '411001'):
        print('GP1', pin, client.get(f'/places/pin/{pin}', headers=h).json())
    base = dict(state_code='MH', property_kind='residential', area_kind='urban', price='8000000')
    def sd(label, **kw):
        r = client.get('/real-estate/stamp-duty', headers=h, params={**base, **kw})
        body = r.json()
        print('GS1', label, r.status_code, body if r.status_code != 200 or body is None else {k: body[k] for k in ('base_value', 'stamp_duty', 'registration', 'total', 'effective_from')})
    sd('no buyer_kind (today=server clock)')
    sd('buyer male, on=2025-12-01', buyer_kind='male', on='2025-12-01')
    sd('buyer male, on=2026-12-10', buyer_kind='male', on='2026-12-10')
    sd('buyer male, no on', buyer_kind='male')
    sd('buyer female', buyer_kind='female', on='2026-12-14')
    sd('Delhi male', buyer_kind='male', on='2026-12-14', state_code='DL')
    # Delhi ready reckoner with no table loaded
    # properties
    def add(pin, price, name):
        return client.post('/real-estate/properties', headers=h, json={'type': 'flat', 'pin': pin, 'purchase_price': price,
            'purchase_month': '2025-12', 'name': name})
    r1 = add('110001', '10000000', 'Delhi house'); r2 = add('411001', '8000000', 'Pune flat')
    print('RE add', r1.status_code, r2.status_code, r1.text[:150])
    d = client.get('/real-estate/dashboard', headers=h).json()['tiles']
    print('GRE1 RE page tiles: current', d['current_value'], 'net', d['net_value'], 'loans', d['loans'], 'keys', sorted(d))
    db = _db(client)
    nw = asyncio.run(compute_networth(db, M, ON, user_id=uid, trusted_members=True))
    c = nw.classes['real_estate']
    print('GN7 networth RE gross', c.gross_value, 'net', c.net_value, 'share_of_tracked', c.share_of_tracked_wealth, 'tracked', nw.tracked_wealth)
    # what if the Pune flat is under construction and carries Rs 1 lakh stamp duty
    pid = UUID(r2.json()['property']['id'])
    db.get(PropertyDetail, pid).possession_status = 'under_construction'; db.commit()
    from app.models.assets import AssetCashFlow
    db.add(AssetCashFlow(asset_id=pid, flow_date=date(2025, 12, 1), kind='purchase_charge' if False else 'capital_item' if False else 'purchase', amount=D('100000'), source='manual')) if False else None
    nw = asyncio.run(compute_networth(db, M, ON, user_id=uid, trusted_members=True))
    print('GN7 under-construction variant RE gross', nw.classes['real_estate'].gross_value)
    db.close()
