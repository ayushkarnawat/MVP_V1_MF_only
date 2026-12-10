import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.assets import Asset, AssetLiability, AssetOwner, AssetValuation, LiabilityBalance, GoldDetail
from app.models.user import HouseholdMember, User
from app.services.assets import owners
from app.services.networth.aggregator import compute_networth
from app.services.networth.classify import class_of

from app.services.metals.provider import RateQuote

D = Decimal
ON = date(2026, 12, 10)


def networth(db, user_id, ids, on):
    return asyncio.run(compute_networth(db, ids, on, user_id=user_id))


@pytest.fixture(autouse=True)
def gold_rate(monkeypatch):
    monkeypatch.setattr('app.services.gold.holdings_reader.EtfDerivedProvider.rate',
        lambda self, metal, purity, on: RateQuote(D('1'), on, 'test', 'Test rate', False, 0))


@pytest.fixture
def members(db_session):
    user = User(phone_number='+919000009105', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    rows = [HouseholdMember(user_id=user.id, name=name, created_at=datetime.now(timezone.utc))
            for name in ['Test member one', 'Test member two']]
    db_session.add_all(rows)
    db_session.flush()
    return rows


def holding(db, member, asset_class='gold', value='100', *, share='100', source='manual',
            precision='exact', status='active'):
    asset = Asset(user_id=member.user_id, asset_class=asset_class, subtype='physical' if asset_class == 'gold' else 'flat',
                  name='Test holding', status=status, acquired_on=date(2020, 1, 1),
                  acquired_on_precision='day', cost_basis_kind='unknown', entry_precision=precision, source=source)
    db.add(asset)
    db.flush()
    db.add(AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=D(share)))
    if D(share) < 100:
        db.add(AssetOwner(asset_id=asset.id, external_label='Outside owner', share_pct=D('100') - D(share)))
    if value is not None:
        db.add(AssetValuation(asset_id=asset.id, as_of=ON, value=D(value), source='self'))
    if asset_class == 'gold' and value is not None:
        db.add(GoldDetail(asset_id=asset.id, gold_type='physical', gross_weight_g=D(value)))
    db.flush()
    return asset


def loan(db, asset, amount, *, closed_on=None, start_date=None):
    row = AssetLiability(asset_id=asset.id, kind='home_loan', closed_on=closed_on, start_date=start_date)
    db.add(row)
    db.flush()
    if amount is not None:
        db.add(LiabilityBalance(liability_id=row.id, as_on=ON, outstanding=D(amount), source='manual'))
    db.flush()
    return row


def test_sum_of_classes_equals_tracked_wealth(db_session, members):
    holding(db_session, members[0], value='123.45')
    property_asset = holding(db_session, members[1], 'real_estate', '1000')
    loan(db_session, property_asset, '250')
    result = networth(db_session, members[0].user_id, [m.id for m in members], ON)
    assert result.tracked_wealth == D('873.45')
    assert sum((c.net_value for c in result.classes.values()), D('0')) == result.tracked_wealth
    assert result.classes['gold'].gross_value == D('123.45')
    for key, total in result.classes.items():
        assert sum(result.by_source[key].values(), D('0')) == total.net_value
    assert result.by_source == {'gold': {'manual': D('123.45')}, 'real_estate': {'manual': D('750')}}
    wire = result.model_dump(mode='json')
    assert isinstance(wire['tracked_wealth'], str)
    assert D(wire['tracked_wealth']) == result.tracked_wealth
    assert isinstance(wire['classes']['gold']['gross_value'], str)
    assert isinstance(result.classes['gold'].allocation_share, Decimal)


def test_negative_net_property_never_breaks_donut(db_session, members):
    holding(db_session, members[0], value='100')
    asset = holding(db_session, members[0], 'real_estate', '100')
    loan(db_session, asset, '500')
    result = networth(db_session, members[0].user_id, [members[0].id], ON)
    assert result.tracked_wealth == D('-300')
    assert result.classes['real_estate'].net_value == D('-400')
    assert [c.allocation_share for c in result.classes.values()] == [D('0.5'), D('0.5')]
    assert sum((c.allocation_share for c in result.classes.values()), D('0')) == D('1')


def test_loan_netted_not_shown_again_as_liability(db_session, members):
    asset = holding(db_session, members[0], 'real_estate', '1000')
    loan(db_session, asset, '200')
    loan(db_session, asset, '50')
    result = networth(db_session, members[0].user_id, [members[0].id], ON)
    assert set(result.classes) == {'gold', 'real_estate'}
    assert result.classes['real_estate'].liability_value == D('250')
    assert result.classes['real_estate'].gross_value == D('1000')
    assert result.tracked_wealth == D('750')


def test_outside_co_owner_share_excluded(db_session, members):
    asset = holding(db_session, members[0], 'real_estate', '1000', share='25')
    db_session.query(AssetOwner).filter_by(asset_id=asset.id, household_member_id=None).update({'share_pct': D('50')})
    db_session.add(AssetOwner(asset_id=asset.id, household_member_id=members[1].id, share_pct=D('25')))
    loan(db_session, asset, '200')
    one = networth(db_session, members[0].user_id, [members[0].id, members[0].id], ON)
    assert one.classes['real_estate'].gross_value == D('250')
    assert one.classes['real_estate'].liability_value == D('50')
    assert one.tracked_wealth == D('200')
    family = networth(db_session, members[0].user_id, [m.id for m in members], ON)
    assert family.tracked_wealth == D('400')
    assert family.classes['real_estate'].gross_value == D('500')


def test_selected_share_reader(db_session, members):
    asset = holding(db_session, members[0], share='37.1234')
    assert owners.selected_share(db_session, asset.id, [members[0].id] * 2) == D('37.1234')
    assert owners.selected_share(db_session, asset.id, [members[1].id]) == D('0')
    assert owners.selected_share(db_session, asset.id, []) == D('0')
    assert owners.family_share(db_session, asset.id) == D('37.1234')


def test_rough_entries_count_and_sources_reconcile(db_session, members):
    holding(db_session, members[0], value='100', precision='rough', source='quick_capture')
    holding(db_session, members[0], value='50')
    result = networth(db_session, members[0].user_id, [members[0].id], ON)
    assert result.tracked_wealth == D('150')
    assert result.by_source['gold'] == {'quick_capture': D('100'), 'manual': D('50')}
    assert result.footnotes == ['includes 1 rough entry', 'rough_entries']
    assert result.rough_entry_count == 1


def test_scope_excludes_past_future_unselected_and_mf_link(db_session, members):
    holding(db_session, members[0], value='10')
    holding(db_session, members[0], value='999', status='past')
    holding(db_session, members[0], value='999', source='mf_link')
    holding(db_session, members[1], value='999')
    future = holding(db_session, members[0], value='999')
    future.acquired_on = date(2027, 1, 1)
    db_session.flush()
    assert networth(db_session, members[0].user_id, [members[0].id], ON).tracked_wealth == D('10')


def test_latest_values_and_balances_are_as_of_requested_date(db_session, members):
    asset = holding(db_session, members[0], 'real_estate', '1000')
    debt = loan(db_session, asset, '200')
    for day, value, balance in [(date(2026, 1, 1), '800', '300'), (date(2027, 1, 1), '9999', '1')]:
        db_session.add(AssetValuation(asset_id=asset.id, as_of=day, value=D(value), source='self'))
        db_session.add(LiabilityBalance(liability_id=debt.id, as_on=day, outstanding=D(balance), source='manual'))
    db_session.flush()
    assert networth(db_session, members[0].user_id, [members[0].id], date(2026, 6, 1)).tracked_wealth == D('500')
    assert networth(db_session, members[0].user_id, [members[0].id], ON).tracked_wealth == D('800')


def test_closed_and_future_loans_are_excluded(db_session, members):
    asset = holding(db_session, members[0], 'real_estate', '1000')
    loan(db_session, asset, '500', closed_on=ON)
    loan(db_session, asset, '500', start_date=date(2027, 1, 1))
    loan(db_session, asset, '100', closed_on=date(2027, 1, 1))
    assert networth(db_session, members[0].user_id, [members[0].id], ON).tracked_wealth == D('900')


def test_missing_observations_have_footnote_codes(db_session, members):
    holding(db_session, members[0], value=None)
    asset = holding(db_session, members[0], 'real_estate', '100')
    loan(db_session, asset, None)
    result = networth(db_session, members[0].user_id, [members[0].id], ON)
    assert result.tracked_wealth == D('100')
    assert result.footnotes == ['missing_loan_balances', 'missing_valuations']


@pytest.mark.parametrize('scope', ['empty', 'unknown', 'zero'])
def test_zero_gross_never_divides_by_zero(db_session, members, scope):
    holding(db_session, members[0], value='0')
    ids = [] if scope == 'empty' else [uuid4()] if scope == 'unknown' else [members[0].id]
    result = networth(db_session, members[0].user_id, ids, ON)
    assert result.tracked_wealth == D('0')
    assert all(c.allocation_share == D('0') for c in result.classes.values())
    assert result.footnotes == []


@pytest.mark.parametrize('key', ['gold', 'real_estate'])
def test_class_of_uses_asset_class(key):
    assert class_of(Asset(asset_class=key)) == key
