from datetime import date
from decimal import Decimal as D
import json
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, AssetOwner, AssetValuation, PropertyDetail
from app.models.app_settings import AppSetting
from app.models.price_index import PriceIndexSeries
from app.models.real_estate_ref import PinDirectory
from app.services.real_estate import appreciation, cost, duplicates, ownership, units, value_feed


@pytest.fixture
def db():
    engine = create_engine('sqlite://')
    for model in (Asset, AssetCashFlow, AssetOwner, AssetValuation, PropertyDetail,
                  AppSetting, PriceIndexSeries, PinDirectory):
        model.__table__.create(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def property_(db, *, mode='fixed', precision='exact', bought=date(2021, 6, 15),
              value=D('1000000'), valued=date(2025, 2, 15), source='self',
              member=None, pin='411001', type_='flat', group='residential'):
    asset = Asset(user_id=uuid4(), asset_class='real_estate', subtype=type_, name='Test property',
                  status='active', acquired_on=bought, acquired_on_precision='day',
                  cost_basis_kind='purchase', entry_precision=precision, source='manual')
    db.add(asset)
    db.flush()
    db.add_all([PropertyDetail(asset_id=asset.id, pin=pin, type=type_, group=group, value_mode=mode),
                AssetValuation(asset_id=asset.id, as_of=valued, value=value, source=source),
                AssetOwner(asset_id=asset.id, household_member_id=member or uuid4(), share_pct=D(100))])
    db.flush()
    return asset


def indices(db):
    db.add(PinDirectory(pin='411001', office_name='Test office', office_type='HO',
                        district='Pune', state_code='MH', index_geo_code='2'))
    for end, val in [(date(2025, 3, 31), '100'), (date(2025, 6, 30), '120'),
                     (date(2025, 9, 30), '140')]:
        db.add(PriceIndexSeries(index_code='NHB_BY2024_ASSESS', geo_code='2', geo_name='Pune',
               geo_level='city', period_end=end, vintage=date(2025, 1, 1), value=D(val),
               base_period='BY2024', source_url='https://example.test/index', raw_payload={}))
    db.flush()


def test_typed_value_used_when_newer_than_12_months(db):
    asset = property_(db)
    view = value_feed.current_value(db, asset, date(2025, 3, 1))
    assert view.value == D('1000000') and view.source_label == 'self'
    assert json.loads(view.model_dump_json())['value'] == '1000000.00'


def test_follow_index_applies_continuously_from_typed_date_not_a_12_month_jump(db):
    indices(db)
    asset = property_(db, mode='follow_index')
    assert value_feed.current_value(db, asset, date(2025, 2, 15)).value == D('1000000')
    assert value_feed.current_value(db, asset, date(2025, 5, 15)).value == D('1200000')
    view = value_feed.current_value(db, asset, date(2025, 5, 16))
    assert D('1200000') < view.value < D('1400000')
    assert view.source_label == 'NHB RESIDEX Pune · Jun 2025'
    assert view.as_of == date(2025, 5, 16)


def test_fixed_mode_keeps_user_value_however_old(db):
    indices(db)
    asset = property_(db)
    assert value_feed.current_value(db, asset, date(2035, 1, 1)).value == D('1000000')


@pytest.mark.parametrize('group,type_,pin,expected', [
    ('residential', 'flat', '411001', 'follow_index'),
    ('residential', 'house', '411001', 'follow_index'),
    ('commercial', 'shop', '411001', 'fixed'),
    ('residential', 'other', '411001', 'fixed'),
    ('residential', 'flat', '999999', 'fixed')])
def test_default_mode_follow_index_for_residential_in_covered_city_else_fixed(db, group, type_, pin, expected):
    indices(db)
    asset = property_(db, mode=None, group=group, type_=type_, pin=pin)
    assert value_feed.current_value(db, asset, date(2025, 5, 15)).mode == expected


def test_rough_property_created_fixed(db):
    indices(db)
    asset = property_(db, mode=None, precision='rough')
    detail = db.get(PropertyDetail, asset.id)
    assert value_feed.set_default_mode(db, asset, detail, date(2025, 5, 15)) == 'fixed'
    assert detail.value_mode == 'fixed'


def test_index_disabled_and_future_values_not_used(db):
    indices(db)
    asset = property_(db, mode='follow_index')
    db.add(AppSetting(key='re.index_estimate_enabled', value=False,
                      effective_from=date(2025, 1, 1), approved_by='test-reviewer'))
    db.add(AssetValuation(asset_id=asset.id, as_of=date(2026, 1, 1), value=D(999), source='broker'))
    db.flush()
    assert value_feed.current_value(db, asset, date(2025, 5, 15)).value == D('1000000')
    assert value_feed.current_value(db, asset, date(2020, 1, 1)).value is None


def test_worth_about_today_field_overrides_when_no_index_covers_date(db):
    asset = property_(db, bought=date(2000, 1, 1), valued=date(2000, 1, 1), source='purchase')
    assert value_feed.current_value(db, asset, date(2025, 5, 15)).needs_worth_about_today
    db.add(AssetValuation(asset_id=asset.id, as_of=date(2025, 5, 15), value=D('9000000'), source='self'))
    db.flush()
    view = value_feed.current_value(db, asset, date(2025, 5, 15))
    assert view.value == D('9000000') and not view.needs_worth_about_today


def test_revised_flag_reaches_value_view(db):
    indices(db)
    asset = property_(db, mode='follow_index')
    db.add(PriceIndexSeries(index_code='NHB_BY2024_ASSESS', geo_code='2', geo_name='Pune',
           geo_level='city', period_end=date(2025, 6, 30), vintage=date(2025, 5, 16), value=D(125),
           base_period='BY2024', source_url='https://example.test/index', raw_payload={}))
    db.flush()
    assert not value_feed.current_value(db, asset, date(2025, 5, 15)).revised
    assert value_feed.current_value(db, asset, date(2025, 5, 16)).revised


def test_total_invested_cost_includes_stamp_duty_and_renovation(db):
    asset = property_(db)
    for kind, amount in [('purchase', '7500000'), ('capital_cost', '500000'),
                          ('capital_cost', '300000'), ('income', '45000')]:
        db.add(AssetCashFlow(asset_id=asset.id, flow_date=date(2021, 6, 15), kind=kind,
                             amount=D(amount), source='manual'))
    db.add(AssetCashFlow(asset_id=asset.id, flow_date=date(2030, 1, 1), kind='capital_cost',
                         amount=D(1), source='manual'))
    db.flush()
    assert cost.total_invested(db, asset, date(2026, 9, 30)) == D('8300000')


def test_appreciation_and_cagr_match_pdf_section_04(db):
    fixture = json.loads((Path(__file__).resolve().parents[2] / 'fixtures/gre/re_family_x.json').read_text())
    baner = fixture['properties'][0]
    asset = property_(db, value=D(baner['expected_value']), valued=date(2026, 9, 30))
    for flow in baner['capital_flows']:
        db.add(AssetCashFlow(asset_id=asset.id, flow_date=date.fromisoformat(flow['date']),
                             kind=flow['kind'], amount=-D(flow['amount']), source='manual'))
    db.flush()
    result = appreciation.calculate(db, asset, date(2026, 9, 30))
    assert result.gain == D('5200000')
    assert abs(result.appreciation_pct - D('62.6506024096')) < D('0.000001')
    expected = ((D('13500000') / D('8300000')) ** (D(365) / D(1933)) - 1) * 100
    assert abs(result.cagr_pct - expected) < D('0.000001')


def test_appreciation_hidden_for_purchase_price_only_older_than_5_years(db):
    asset = property_(db, bought=date(2020, 5, 15), valued=date(2020, 5, 15), source='purchase')
    db.add(AssetCashFlow(asset_id=asset.id, flow_date=date(2020, 5, 15), kind='purchase',
                         amount=D('1000000'), source='manual'))
    db.flush()
    assert appreciation.calculate(db, asset, date(2025, 5, 15)) is not None
    assert appreciation.calculate(db, asset, date(2025, 5, 16)) is None
    asset.entry_precision = 'rough'
    assert appreciation.calculate(db, asset, date(2021, 1, 1)) is None


@pytest.mark.parametrize('unit', ['sqft', 'sqm', 'sqyd', 'acre', 'guntha'])
def test_area_unit_conversions_roundtrip(unit):
    assert abs(units.from_sqft(units.to_sqft(D('12.3456'), unit), unit) - D('12.3456')) < D('1e-20')


def test_area_conversion_factors_and_invalid_inputs():
    assert units.to_sqft(D(1), 'sqm') == D('10.764')
    assert units.to_sqft(D(1), 'sqyd') == D(9)
    assert units.to_sqft(D(1), 'acre') == D(43560)
    assert units.to_sqft(D(1), 'guntha') == D(1089)
    with pytest.raises((ValueError, TypeError)):
        units.to_sqft(1.5, 'sqft')
    with pytest.raises(ValueError):
        units.to_sqft(D('-1'), 'sqft')


def test_outside_co_owner_excluded_from_family_totals():
    holding = ownership.Ownership((AssetOwner(household_member_id=uuid4(), share_pct=D(50)),
                                   AssetOwner(external_label='Sibling', share_pct=D(50))))
    assert ownership.family_share(holding) == D('0.5')
    assert ownership.loan_share(holding, ownership.LoanOwnership()) == D('0.5')


def test_net_value_after_loan_by_share():
    holding = ownership.Ownership((AssetOwner(household_member_id=uuid4(), share_pct=D(50)),
                                   AssetOwner(external_label='Sibling', share_pct=D(50))))
    assert ownership.net_value(holding, D('13500000'), [(D('4500000'), ownership.LoanOwnership())]) == D('4500000')


def test_borrower_share_sole_borrower_with_outside_sibling():
    holding = ownership.Ownership((AssetOwner(household_member_id=uuid4(), share_pct=D(50)),
                                   AssetOwner(external_label='Sibling', share_pct=D(50))))
    loan = ownership.LoanOwnership(borrower_share_pct=D(100))
    assert ownership.loan_share(holding, loan) == D(1)
    assert ownership.net_value(holding, D('13500000'), [(D('4500000'), loan)]) == D('2250000')
    assert ownership.net_value(holding, D(100), [(D(200), loan)]) == D(-150)


def test_duplicate_same_pin_type_price_within_10_percent_across_two_members(db):
    first, second, outsider = uuid4(), uuid4(), uuid4()
    wanted = property_(db, member=second, value=D(110), source='purchase')
    same_member = property_(db, member=first, value=D(100), source='purchase')
    outside = property_(db, member=outsider, value=D(100), source='purchase')
    property_(db, member=second, value=D('110.01'), source='purchase')
    property_(db, member=second, value=D(100), pin='999999', source='purchase')
    property_(db, member=second, value=D(100), type_='shop', source='purchase')
    # A later valuation does not replace the purchase price for duplicate matching.
    db.add(AssetValuation(asset_id=wanted.id, as_of=date(2026, 1, 1), value=D(999), source='self'))
    db.flush()
    assert duplicates.find(db, [first, second], '411001', 'flat', D(100), adding_member_ids=[first]) == [wanted.id]
    assert set(duplicates.find(db, [first, second], '411001', 'flat', D(100))) == {wanted.id, same_member.id}
    assert duplicates.find(db, [first], '411001', 'flat', D(100)) == []


def test_recent_purchase_in_covered_city_does_not_need_today_value(db):
    indices(db)
    asset = property_(db, bought=date(2025, 2, 15), source='purchase')
    assert not value_feed.current_value(db, asset, date(2025, 5, 15)).needs_worth_about_today


@pytest.mark.parametrize('basis', ['gift_or_inheritance', 'unknown'])
def test_appreciation_excludes_ineligible_cost_basis(db, basis):
    asset = property_(db)
    asset.cost_basis_kind = basis
    assert appreciation.calculate(db, asset, date(2025, 5, 15)) is None


@pytest.mark.parametrize('share', [D('-1'), D('100.0001'), D('NaN'), 50])
def test_borrower_share_rejects_invalid_percentages(share):
    with pytest.raises(ValueError):
        ownership.LoanOwnership(borrower_share_pct=share)
