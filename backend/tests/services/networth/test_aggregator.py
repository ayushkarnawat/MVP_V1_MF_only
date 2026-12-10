import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal as D
from uuid import uuid4
from unittest.mock import AsyncMock
from types import SimpleNamespace

import pytest

from app.models.assets import (Asset, AssetCashFlow, AssetLiability, AssetOwner,
    AssetValuation, GoldDetail, PropertyDetail)
from app.models.price_index import PriceIndexSeries
from app.models.real_estate_ref import PinDirectory
from app.models.user import HouseholdMember, User
from app.services.home.allocation import build_allocation
from app.services.metals.provider import RateQuote
from app.services.networth import aggregator

ON = date(2026, 12, 10)
REAL_LOOK_THROUGH = aggregator.mf_gold.look_through


@pytest.fixture
def family(db_session, monkeypatch):
    user = User(phone_number='+919000007501', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name='Test investor', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    monkeypatch.setattr('app.services.gold.holdings_reader.EtfDerivedProvider.rate',
        lambda *args: RateQuote(D('100'), ON, 'test', 'Test rate', False, 0))
    monkeypatch.setattr(aggregator.mf_gold, 'look_through', AsyncMock(return_value=D('0')))
    monkeypatch.setattr('app.services.home.allocation._load_mf_allocation', AsyncMock(return_value=
        build_allocation(total_value=D('0'), mix=None, buckets=None, members=None)))
    return user, member


def asset(db, member, *, kind='gold', value='200', precision='exact', source='manual', basis='purchase'):
    row = Asset(user_id=member.user_id, asset_class=kind, subtype='physical' if kind == 'gold' else 'flat',
        name='Test asset', status='active', acquired_on=date(2020, 1, 1),
        acquired_on_precision='day', cost_basis_kind=basis, entry_precision=precision, source=source)
    db.add(row)
    db.flush()
    db.add(AssetOwner(asset_id=row.id, household_member_id=member.id, share_pct=D('100')))
    db.add(AssetValuation(asset_id=row.id, as_of=ON, value=D(value), source='self'))
    if kind == 'gold':
        db.add(GoldDetail(asset_id=row.id, gold_type='physical', gross_weight_g=D(value) / 100))
    db.flush()
    return row


def compute(db, family, on=ON, ids=None):
    user, member = family
    return asyncio.run(aggregator.compute_networth(db, ids if ids is not None else [member.id],
        on, user_id=user.id))


def test_home_gold_equals_mf_look_through_plus_module_assets_not_mf_link(db_session, family, monkeypatch):
    monkeypatch.setattr('app.services.home.allocation._load_mf_allocation', AsyncMock(return_value=
        build_allocation(total_value=D('1000'), mix=None,
            buckets={'equity': D('700'), 'gold': D('300')}, members=None)))
    monkeypatch.setattr(aggregator.mf_gold, 'look_through', AsyncMock(return_value=D('300')))
    asset(db_session, family[1], value='200')
    asset(db_session, family[1], value='300', source='mf_link')
    result = compute(db_session, family)
    assert result.classes['gold'].gross_value == D('500')
    assert result.tracked_wealth == D('1200')
    from app.services.home.allocation import load_allocation
    home = asyncio.run(load_allocation(db_session, family[0].id, scope='member',
        household_member_ids=[family[1].id], members=[], on=ON))
    assert next(r for r in home.classes if r.key == 'gold').value == D('500')
    assert home.total_value == home.tracked_wealth == D('1200')


def test_by_source_reconciles_to_gold_page_with_gold_inside_other_funds_line(db_session, family, monkeypatch):
    monkeypatch.setattr('app.services.home.allocation._load_mf_allocation', AsyncMock(return_value=
        build_allocation(total_value=D('1000'), mix=None,
            buckets={'equity': D('700'), 'gold': D('300')}, members=None)))
    monkeypatch.setattr(aggregator.mf_gold, 'look_through', AsyncMock(return_value=D('300')))
    asset(db_session, family[1], value='200')
    result = compute(db_session, family)
    from app.api.gold import build_dashboard
    page = build_dashboard(db_session, family[0].id, 'combined', ON)
    assert result.by_source['gold']['manual'] == D(page.tiles.total_value)
    assert result.by_source['gold']['gold_inside_other_funds'] == D('300')
    assert result.by_source['gold']['manual'] == D('200')
    assert sum(result.by_source['gold'].values(), D('0')) == result.classes['gold'].net_value


def test_cas_held_gold_fund_appears_once(db_session, family, monkeypatch):
    monkeypatch.setattr('app.services.home.allocation._load_mf_allocation', AsyncMock(return_value=
        build_allocation(total_value=D('300'), mix=None, buckets={'gold': D('300')}, members=None)))
    monkeypatch.setattr(aggregator.mf_gold, 'look_through', AsyncMock(return_value=D('300')))
    asset(db_session, family[1], value='300', source='mf_link')
    assert compute(db_session, family).tracked_wealth == D('300')


def test_sum_of_classes_equals_tracked_wealth(db_session, family):
    asset(db_session, family[1])
    asset(db_session, family[1], kind='real_estate', value='1000')
    result = compute(db_session, family)
    assert result.tracked_wealth == D('1200')
    assert sum((c.net_value for c in result.classes.values()), D('0')) == result.tracked_wealth
    assert all(sum(result.by_source[k].values(), D('0')) == v.net_value for k,v in result.classes.items())
    assert sum(result.member_values.values(), D('0')) == result.tracked_wealth
    assert isinstance(result.model_dump(mode='json')['tracked_wealth'], str)


def test_rough_entry_in_total_not_in_returns(db_session, family):
    asset(db_session, family[1], value='200', precision='rough')
    asset(db_session, family[1], value='100', basis='gift_or_inheritance')
    asset(db_session, family[1], value='50', basis='estimated_from_rate')
    result = compute(db_session, family)
    assert result.tracked_wealth == D('350')
    assert result.performance_value == D('50')
    assert result.performance_excluded_value == D('300')


def test_share_tiles_read_of_tracked_wealth(db_session, family):
    from app.models.assets import LiabilityBalance
    asset(db_session, family[1], value='200')
    flat = asset(db_session, family[1], kind='real_estate', value='1000')
    loan = AssetLiability(asset_id=flat.id, kind='home_loan')
    db_session.add(loan)
    db_session.flush()
    db_session.add(LiabilityBalance(liability_id=loan.id, as_on=ON, outstanding=D('1100'), source='manual'))
    db_session.flush()
    result = compute(db_session, family)
    assert result.tracked_wealth == D('100')
    assert result.classes['gold'].share_of_tracked_wealth == D('2')
    assert result.classes['real_estate'].share_of_tracked_wealth == D('-1')
    assert all(c.allocation_share >= 0 for c in result.classes.values())
    assert sum((c.allocation_share for c in result.classes.values()), D('0')) == D('1')


def test_rough_footnote_includes_n_rough_entries(db_session, family):
    asset(db_session, family[1], precision='rough')
    asset(db_session, family[1], precision='rough', kind='real_estate')
    result = compute(db_session, family)
    assert result.rough_entry_count == 2
    assert 'includes 2 rough entries' in result.footnotes


def test_gold_uses_live_rate_not_stored_value_and_missing_rate_is_flagged(db_session, family, monkeypatch):
    row = asset(db_session, family[1], value='200')
    db_session.get(GoldDetail, row.id).gross_weight_g = D('3')
    db_session.flush()
    assert compute(db_session, family).classes['gold'].gross_value == D('300')
    monkeypatch.setattr('app.services.gold.holdings_reader.EtfDerivedProvider.rate', lambda *args: None)
    result = compute(db_session, family)
    assert result.tracked_wealth == D('0')
    assert result.footnotes == ['missing_valuations']


def test_networth_ignores_assets_and_members_of_another_user(db_session, family, monkeypatch):
    other = User(phone_number='+919000007502', created_at=datetime.now(timezone.utc))
    db_session.add(other)
    db_session.flush()
    stranger = HouseholdMember(user_id=other.id, name='Other investor', created_at=datetime.now(timezone.utc))
    db_session.add(stranger)
    db_session.flush()
    asset(db_session, family[1], value='200')
    foreign = asset(db_session, stranger, value='900')
    # A malformed owner link must not make another user's asset visible either.
    db_session.add(AssetOwner(asset_id=foreign.id, household_member_id=family[1].id, share_pct=D('10')))
    db_session.flush()
    result = compute(db_session, family, ids=[stranger.id, family[1].id, family[1].id])
    assert result.tracked_wealth == D('200')
    assert set(result.member_values) == {family[1].id}
    aggregator.mf_gold.look_through.assert_awaited_with(db_session, [family[1].id], ON)


@pytest.mark.parametrize('share', [D('100'), D('50')])
def test_networth_real_estate_total_equals_dashboard_total(db_session, family, share):
    from app.api.real_estate import build_dashboard, _loan_balance
    user, member = family
    day = date(2026, 5, 15)
    flat = asset(db_session, member, kind='real_estate', value='999')
    construction = asset(db_session, member, kind='real_estate', value='999')
    db_session.query(AssetOwner).filter_by(asset_id=flat.id).update({'share_pct': share})
    if share < 100:
        db_session.add(AssetOwner(asset_id=flat.id, external_label='Sibling', share_pct=100 - share))
    db_session.add_all([
        PropertyDetail(asset_id=flat.id, type='flat', group='residential', pin='411001', value_mode='follow_index'),
        PropertyDetail(asset_id=construction.id, type='flat', group='residential', value_mode='fixed', possession_status='under_construction'),
        AssetValuation(asset_id=flat.id, as_of=date(2026, 2, 15), value=D('1000'), source='self'),
        AssetCashFlow(asset_id=construction.id, flow_date=date(2026, 2, 15), kind='purchase', amount=D('400'), charges=D('20'), source='manual'),
        PinDirectory(pin='411001', office_name='Test office', office_type='HO', district='Pune', state_code='MH', index_geo_code='2'),
    ])
    for end, value in [(date(2026, 3, 31), '100'), (date(2026, 6, 30), '120')]:
        db_session.add(PriceIndexSeries(index_code='NHB_BY2024_ASSESS', geo_code='2', geo_name='Pune', geo_level='city', period_end=end,
            vintage=date(2026, 1, 1), value=D(value), base_period='BY2024', source_url='https://example.test/index', raw_payload={}))
    loan = AssetLiability(asset_id=flat.id, kind='home_loan', original_amount=D('1000'), emi=D('10'), rate_pct=D('0'),
        tenure_months=100, start_date=date(2026, 1, 15), borrower_share_pct=D('100'))
    db_session.add(loan)
    db_session.flush()
    result = compute(db_session, family, day)
    dashboard = build_dashboard(db_session, user.id, 'combined', day)
    assert result.classes['real_estate'].gross_value == D('1200') * share / 100 + D('420')
    assert result.classes['real_estate'].gross_value == D(dashboard.tiles.current_value)
    assert result.classes['real_estate'].liability_value == _loan_balance(db_session, loan, day)[0]
    assert result.classes['real_estate'].net_value == D(dashboard.tiles.net_value)


def test_existing_mf_goldens_unchanged():
    from app.services.home.allocation import StoredMix
    mix = StoredMix(equity=D('60'), debt=D('20'), gold=D('5'), others=D('15'), total_value=D('100'),
        covered_value=D('90'), nav_as_of=ON, computed_at=datetime.now(timezone.utc))
    result = build_allocation(total_value=D('100'), mix=mix, buckets=None, members=None)
    assert [r.value for r in result.classes if r.status == 'live'] == [D('60'), D('20'), D('5'), D('0'), D('15')]


def test_native_gold_without_disclosure_still_counts_once(db_session, family, monkeypatch):
    sid = uuid4()
    scope = SimpleNamespace(values={sid: D('300')}, selected={}, raw_rows=[], nav_dates={sid: ON},
        schemes={sid: SimpleNamespace(name='Test Gold Fund', sebi_category='FoF Domestic')})
    monkeypatch.setattr(aggregator, 'get_disclosure_scope', AsyncMock(return_value=scope))
    monkeypatch.setattr(aggregator.mf_gold, 'get_disclosure_scope', AsyncMock(return_value=scope))
    monkeypatch.setattr(aggregator.mf_gold, 'look_through', REAL_LOOK_THROUGH)
    monkeypatch.setattr('app.services.home.allocation._load_mf_allocation', AsyncMock(return_value=
        build_allocation(total_value=D('300'), mix=None, buckets={'gold': D('300')}, members=None)))
    asset(db_session, family[1], value='300', source='mf_link')
    result = compute(db_session, family)
    assert result.tracked_wealth == D('300')
    assert result.by_source['gold']['mf_folios'] == D('300')
    assert result.by_source['gold']['gold_inside_other_funds'] == D('0')


def test_read_merge_removes_invits_without_changing_stored_class_keys(db_session, family, monkeypatch):
    from app.models.enums import AssetType
    sid, batch = uuid4(), uuid4()
    scope = SimpleNamespace(values={sid: D('1000')}, selected={sid: SimpleNamespace(id=batch)},
        raw_rows=[SimpleNamespace(batch_id=batch, asset_type=AssetType.REIT_INVIT,
            instrument_name='Test Infrastructure Investment Trust', pct_to_nav=D('10')),
            SimpleNamespace(batch_id=batch, asset_type=AssetType.REIT_INVIT,
                instrument_name='Test REIT', pct_to_nav=D('20'))], schemes={})
    monkeypatch.setattr(aggregator, 'get_disclosure_scope', AsyncMock(return_value=scope))
    base = build_allocation(total_value=D('1000'), mix=None,
        buckets={'equity': D('700'), 'real_estate': D('300')}, members=None)
    monkeypatch.setattr('app.services.home.allocation._load_mf_allocation', AsyncMock(return_value=base))
    result = compute(db_session, family)
    assert result.classes['real_estate'].gross_value == D('200')
    assert result.classes['others'].gross_value == D('100')
    assert next(r for r in base.classes if r.key == 'real_estate').value == D('300')
