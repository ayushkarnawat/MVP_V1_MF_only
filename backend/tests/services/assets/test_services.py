from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.models.app_settings import AppSetting
from app.services import settings
from app.models.assets import Asset, AssetCashFlow, AssetLiability, AssetOwner, AssetValuation, LiabilityBalance
from app.services.assets import cash_flows, liabilities, lots, owners, valuations, xirr_adapter

D = Decimal


@pytest.fixture(autouse=True)
def xirr_date(monkeypatch):
    monkeypatch.setattr(xirr_adapter, 'today_ist', lambda: date(2022, 1, 1))


def test_latest_valuation_wins_and_history_kept(db_session, family):
    asset = family[2]
    assert valuations.latest(db_session, asset.id) is None
    newer = valuations.append(db_session, asset.id, valuations.ValuationIn(
        as_of=date(2026, 1, 1), value=D('120'), source='self'))
    valuations.append(db_session, asset.id, valuations.ValuationIn(
        as_of=date(2025, 1, 1), value=D('90'), source='broker'))
    assert valuations.latest(db_session, asset.id).id == newer.id
    tied = valuations.append(db_session, asset.id, valuations.ValuationIn(
        as_of=date(2026, 1, 1), value=D('130'), source='self'))
    newer.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    tied.created_at = datetime(2026, 1, 2, tzinfo=timezone.utc)
    db_session.flush()
    assert valuations.latest(db_session, asset.id).id == tied.id
    assert db_session.query(AssetValuation).filter_by(asset_id=asset.id).count() == 3


def test_valuation_cannot_be_edited(db_session, family):
    original = valuations.append(db_session, family[2].id, valuations.ValuationIn(
        as_of=date(2026, 1, 1), value=D('120'), source='self'))
    with pytest.raises(ValidationError):
        valuations.ValuationIn(id=original.id, as_of=date(2026, 1, 1), value=D('150'), source='self')
    replacement = valuations.append(db_session, family[2].id, valuations.ValuationIn(
        as_of=date(2026, 1, 1), value=D('150'), source='self'))
    assert replacement.id != original.id
    db_session.expire(original)
    assert original.value == D('120')
    assert not hasattr(valuations, 'update')
    assert not hasattr(valuations, 'edit')


def test_fifo_sells_oldest_lot_first():
    oldest = lots.Lot(id=uuid4(), purchased_on=date(2020, 1, 1), quantity=D('10'))
    middle = lots.Lot(id=uuid4(), purchased_on=date(2021, 1, 1), quantity=D('20'))
    newest = lots.Lot(id=uuid4(), purchased_on=date(2022, 1, 1), quantity=D('30'))
    uses = lots.fifo_consume([newest, oldest, middle], D('25'))
    assert [(use.lot_id, use.quantity) for use in uses] == [(oldest.id, D('10')), (middle.id, D('15'))]
    assert [oldest.quantity, middle.quantity, newest.quantity] == [D('10'), D('20'), D('30')]


def test_fifo_over_sale_raises():
    with pytest.raises(ValueError):
        lots.fifo_consume([lots.Lot(id=uuid4(), purchased_on=date(2020, 1, 1), quantity=D('10'))], D('11'))


def test_adapter_signs():
    kinds = ['purchase', 'capital_cost', 'charge', 'exchange_in', 'sale', 'income', 'redemption', 'exchange_out']
    flows = [AssetCashFlow(flow_date=date(2020, 1, 1), kind=kind, amount=D('100')) for kind in kinds]
    result = xirr_adapter.to_cashflows(flows, (date(2026, 1, 1), D('200')))
    assert [amount for _, amount in result] == [D('-100')]*4 + [D('100')]*4 + [D('200')]


def test_exchange_uses_one_credit_amount_both_sides(db_session, family):
    credit = D('12345.67')
    flows = [cash_flows.add_flow(db_session, family[2].id, cash_flows.FlowIn(
        flow_date=date(2026, 1, 1), kind=kind, amount=credit, source='manual'))
        for kind in ['exchange_out', 'exchange_in']]
    assert flows[0].amount == flows[1].amount == credit
    assert sum((amount for _, amount in xirr_adapter.to_cashflows(flows, None)), D('0')) == 0


def add_holding(db, user_id, member_id, *, basis='purchase', precision='exact', share=D('100'),
                bought=date(2020, 1, 1), valued=date(2022, 1, 1), value=D('121'), status='active'):
    asset = Asset(user_id=user_id, asset_class='gold', subtype='physical', name='Test holding',
                  status=status, acquired_on=bought, acquired_on_precision='day', cost_basis_kind=basis,
                  entry_precision=precision, source='manual')
    db.add(asset)
    db.flush()
    db.add(AssetOwner(asset_id=asset.id, household_member_id=member_id, share_pct=share))
    if share < 100:
        db.add(AssetOwner(asset_id=asset.id, external_label='Sibling', share_pct=D('100')-share))
    cash_flows.add_flow(db, asset.id, cash_flows.FlowIn(
        flow_date=bought, kind='purchase', amount=D('100'), quantity=D('1'), source='manual'))
    valuations.append(db, asset.id, valuations.ValuationIn(as_of=valued, value=value, source='self'))
    return asset


def test_family_xirr_uses_only_cost_basis_purchase_or_estimated(db_session, family):
    user, members, _ = family
    ids = [m.id for m in members]
    add_holding(db_session, user.id, ids[0])
    add_holding(db_session, user.id, ids[1], basis='estimated_from_rate', value=D('200'))
    expected = xirr_adapter.family_xirr(db_session, ids)
    assert expected is not None and expected.is_finite()
    reference = xirr_adapter.xirr([(date(2020, 1, 1), D('-200')), (date(2022, 1, 1), D('321'))])
    assert abs(expected - reference) < D('0.0000000001')
    for basis, precision in [('purchase', 'rough'), ('gift_or_inheritance', 'exact'), ('unknown', 'exact')]:
        add_holding(db_session, user.id, ids[0], basis=basis, precision=precision, value=D('900000'))
    assert xirr_adapter.family_xirr(db_session, ids) == expected


def test_xirr_hidden_under_one_year_for_purchase(db_session, family):
    user, members, _ = family
    bought = date(2020, 1, 1)
    add_holding(db_session, user.id, members[0].id, bought=bought, valued=bought+timedelta(days=200))
    assert xirr_adapter.family_xirr(db_session, [members[0].id]) is None


def test_family_xirr_weights_selected_owners_and_calls_shared_solver(db_session, family, monkeypatch):
    user, members, _ = family
    add_holding(db_session, user.id, members[0].id, share=D('25'))
    add_holding(db_session, user.id, members[1].id, basis='estimated_from_rate',
                bought=date(2021, 1, 1), valued=date(2021, 7, 1), value=D('200'))
    captured = []
    def solve(flows):
        captured.append(list(flows))
        return D('0.1')
    monkeypatch.setattr(xirr_adapter, 'xirr', solve)
    assert xirr_adapter.family_xirr(db_session, [members[0].id, members[0].id]) == D('0.1')
    assert sorted(captured[-1]) == [(date(2020, 1, 1), D('-25')), (date(2022, 1, 1), D('30.25'))]
    assert xirr_adapter.family_xirr(db_session, []) is None


def test_add_balance_preserves_history(db_session, family):
    loan = AssetLiability(asset_id=family[2].id, kind='gold_loan')
    db_session.add(loan)
    db_session.flush()
    for day, outstanding in enumerate(['100', '80'], start=1):
        liabilities.add_balance(db_session, loan.id, liabilities.BalanceIn(
            as_on=date(2026, 1, day), outstanding=D(outstanding), source='manual'))
    assert sorted(row.outstanding for row in db_session.query(LiabilityBalance).all()) == [D('80'), D('100')]


@pytest.mark.parametrize('value', [-1, 'NaN', 'Infinity', 1.2])
def test_invalid_money_rejected(value):
    with pytest.raises(ValidationError):
        cash_flows.FlowIn(flow_date=date(2026, 1, 1), kind='purchase', amount=value, source='manual')
    with pytest.raises(ValidationError):
        valuations.ValuationIn(as_of=date(2026, 1, 1), value=value, source='self')
    with pytest.raises(ValidationError):
        liabilities.BalanceIn(as_on=date(2026, 1, 1), outstanding=value, source='manual')


def test_estimated_cost_xirr_available_under_one_year(db_session, family):
    user, members, _ = family
    add_holding(db_session, user.id, members[0].id, basis='estimated_from_rate',
                bought=date(2020, 1, 1), valued=date(2020, 7, 1))
    result = xirr_adapter.family_xirr(db_session, [members[0].id], on=date(2020, 7, 1))
    assert result is not None and result.is_finite()


def test_purchase_xirr_available_at_365_days(db_session, family):
    user, members, _ = family
    bought = date(2020, 1, 1)
    add_holding(db_session, user.id, members[0].id, bought=bought, valued=bought+timedelta(days=365))
    assert abs(xirr_adapter.family_xirr(db_session, [members[0].id], on=bought+timedelta(days=365)) - D('0.21')) < D('0.000001')


def test_past_asset_uses_sale_without_terminal_value(db_session, family):
    user, members, _ = family
    asset = add_holding(db_session, user.id, members[0].id, status='past', value=D('999999'))
    cash_flows.add_flow(db_session, asset.id, cash_flows.FlowIn(
        flow_date=date(2022, 1, 1), kind='sale', amount=D('121'), quantity=D('1')))
    result = xirr_adapter.family_xirr(db_session, [members[0].id])
    assert result is not None and D('0.09') < result < D('0.11')


def test_missing_or_stale_terminal_value_hides_family_xirr(db_session, family):
    user, members, _ = family
    asset = add_holding(db_session, user.id, members[0].id)
    cash_flows.add_flow(db_session, asset.id, cash_flows.FlowIn(
        flow_date=date(2022, 2, 1), kind='capital_cost', amount=D('10')))
    assert xirr_adapter.family_xirr(db_session, [members[0].id]) is None
    db_session.query(AssetValuation).filter_by(asset_id=asset.id).delete()
    assert xirr_adapter.family_xirr(db_session, [members[0].id]) is None


@pytest.mark.parametrize('quantity', [D('-1'), D('NaN'), D('Infinity'), 1.5])
def test_fifo_rejects_invalid_quantities(quantity):
    with pytest.raises(ValueError):
        lots.fifo_consume([], quantity)


def test_missing_parent_rejected(db_session):
    missing = uuid4()
    with pytest.raises(ValueError, match='Asset not found'):
        cash_flows.add_flow(db_session, missing, cash_flows.FlowIn(
            flow_date=date(2026, 1, 1), kind='purchase', amount=D('1')))
    with pytest.raises(ValueError, match='Asset not found'):
        valuations.append(db_session, missing, valuations.ValuationIn(
            as_of=date(2026, 1, 1), value=D('1'), source='self'))
    with pytest.raises(ValueError, match='Liability not found'):
        liabilities.add_balance(db_session, missing, liabilities.BalanceIn(
            as_on=date(2026, 1, 1), outstanding=D('1')))


@pytest.mark.parametrize('kind, expected', [
    ('purchase', '-103000'), ('capital_cost', '-103000'), ('charge', '-103000'),
    ('exchange_in', '-103000'), ('sale', '97000'), ('redemption', '97000'),
    ('income', '97000'), ('exchange_out', '97000')])
def test_adapter_includes_charges(kind, expected):
    flow = AssetCashFlow(flow_date=date(2020, 1, 1), kind=kind,
                         amount=D('100000'), charges=D('3000'))
    assert xirr_adapter.to_cashflows([flow], None) == [(flow.flow_date, D(expected))]


def test_purchase_charges_lower_xirr():
    flow = AssetCashFlow(flow_date=date(2020, 1, 1), kind='purchase', amount=D('100000'))
    terminal = (date(2022, 1, 1), D('121000'))
    plain = xirr_adapter.xirr(xirr_adapter.to_cashflows([flow], terminal))
    flow.charges = D('3000')
    charged = xirr_adapter.xirr(xirr_adapter.to_cashflows([flow], terminal))
    assert charged < plain


@pytest.mark.parametrize('reason', ['no_valuation', 'flow_after_valuation', 'purchase_span_under_365_days',
                                    'valuation_stale', 'past_without_exit', 'owner_shares_invalid'])
def test_family_excludes_only_ineligible_holding(db_session, family, reason):
    user, members, _ = family
    good = add_holding(db_session, user.id, members[0].id)
    bad = add_holding(db_session, user.id, members[0].id)
    on = date(2022, 1, 1)
    if reason == 'no_valuation':
        db_session.query(AssetValuation).filter_by(asset_id=bad.id).delete()
    elif reason == 'flow_after_valuation':
        on = date(2022, 2, 1)
        cash_flows.add_flow(db_session, bad.id, cash_flows.FlowIn(
            flow_date=on, kind='capital_cost', amount=D('10')))
    elif reason == 'purchase_span_under_365_days':
        db_session.query(AssetCashFlow).filter_by(asset_id=bad.id).update({'flow_date': date(2021, 7, 1)})
    elif reason == 'valuation_stale':
        db_session.query(AssetValuation).filter_by(asset_id=bad.id).update({'as_of': date(2020, 12, 31)})
    elif reason == 'past_without_exit':
        bad.status = 'past'
    else:
        db_session.query(AssetOwner).filter_by(asset_id=bad.id).update({'share_pct': D('90')})
    db_session.flush()
    result = xirr_adapter.family_xirr_details(db_session, [members[0].id], on=on)
    assert abs(result.value - D('0.1')) < D('0.001')  # 365 vs 366-day year in the fixture
    assert [(entry.asset_id, entry.reason) for entry in result.excluded] == [(bad.id, reason)]
    db_session.query(AssetOwner).filter_by(asset_id=good.id).delete()
    result = xirr_adapter.family_xirr_details(db_session, [members[0].id], on=on)
    assert result.value is None
    assert len(result.excluded) == 1


@pytest.mark.parametrize('on, available', [(date(2023, 1, 31), True), (date(2023, 2, 1), False)])
def test_valuation_staleness_month_boundary(db_session, family, monkeypatch, on, available):
    user, members, _ = family
    add_holding(db_session, user.id, members[0].id, valued=date(2022, 1, 31))
    calls = []
    def setting(db, key, default, *, on):
        calls.append((key, default, on))
        return 12
    monkeypatch.setattr(xirr_adapter, 'get_setting', setting)
    assert (xirr_adapter.family_xirr(db_session, [members[0].id], on=on) is not None) == available
    assert calls == [('assets.xirr_valuation_max_age_months', 12, on)]


def test_staleness_uses_setting_and_live_gold_terminal(db_session, family, monkeypatch):
    user, members, _ = family
    asset = add_holding(db_session, user.id, members[0].id)
    monkeypatch.setattr(xirr_adapter, 'get_setting', lambda *args, **kwargs: 1)
    on = date(2022, 3, 1)
    assert xirr_adapter.family_xirr(db_session, [members[0].id], on=on) is None
    result = xirr_adapter.family_xirr_details(db_session, [members[0].id], on=on,
                                           live_gold_values={asset.id: (on, D('125'))})
    assert result.value is not None and not result.excluded


def test_month_end_expiry_and_historical_valuation(db_session, family):
    user, members, _ = family
    asset = add_holding(db_session, user.id, members[0].id, valued=date(2020, 2, 29))
    valuations.append(db_session, asset.id, valuations.ValuationIn(
        as_of=date(2022, 1, 1), value=D('999'), source='self'))
    result = xirr_adapter.family_xirr_details(db_session, [members[0].id], on=date(2021, 2, 28))
    assert result.excluded[0].reason == 'purchase_span_under_365_days'
    result = xirr_adapter.family_xirr_details(db_session, [members[0].id], on=date(2021, 3, 1))
    assert result.excluded[0].reason == 'valuation_stale'


def test_future_valuation_rejected_using_ist(db_session, family, monkeypatch):
    monkeypatch.setattr(valuations, 'today_ist', lambda: date(2026, 1, 1))
    with pytest.raises(ValueError, match='Valuation date cannot be in the future'):
        valuations.append(db_session, family[2].id, valuations.ValuationIn(
            as_of=date(2026, 1, 2), value=D('1'), source='self'))
    assert valuations.append(db_session, family[2].id, valuations.ValuationIn(
        as_of=date(2026, 1, 1), value=D('1'), source='self'))


def test_latest_valuation_id_breaks_identical_timestamp_tie(db_session, family):
    rows = [AssetValuation(id=UUID(int=i), asset_id=family[2].id, as_of=date(2022, 1, 1),
                           value=D(i), source='self', created_at=datetime(2022, 1, 1, tzinfo=timezone.utc))
            for i in [2, 1]]
    db_session.add_all(rows)
    db_session.flush()
    assert valuations.latest(db_session, family[2].id).id == rows[0].id


def test_fifo_same_day_uses_id_and_rejects_zero_lot():
    rows = [lots.Lot(UUID(int=i), date(2020, 1, 1), D('1')) for i in [2, 1]]
    assert lots.fifo_consume(rows, D('1'))[0].lot_id == rows[1].id
    with pytest.raises(ValueError, match='Lot quantities must be positive'):
        lots.fifo_consume([lots.Lot(uuid4(), date(2020, 1, 1), D('0'))], D('0'))


@pytest.mark.parametrize('kind', ['purchase', 'sale'])
def test_gold_purchase_sale_require_quantity(db_session, family, kind):
    with pytest.raises(ValueError, match='Quantity is required'):
        cash_flows.add_flow(db_session, family[2].id, cash_flows.FlowIn(
            flow_date=date(2026, 1, 1), kind=kind, amount=D('1')))
    assert cash_flows.add_flow(db_session, family[2].id, cash_flows.FlowIn(
        flow_date=date(2026, 1, 1), kind=kind, amount=D('1'), quantity=D('1')))


def test_money_only_property_purchase_and_acquisition_date(db_session, family):
    asset = family[2]
    asset.asset_class = 'real_estate'
    asset.acquired_on = date(2020, 1, 1)
    db_session.flush()
    assert cash_flows.add_flow(db_session, asset.id, cash_flows.FlowIn(
        flow_date=asset.acquired_on, kind='purchase', amount=D('1')))
    with pytest.raises(ValueError, match='Cash-flow date cannot precede acquisition'):
        cash_flows.add_flow(db_session, asset.id, cash_flows.FlowIn(
            flow_date=date(2019, 12, 31), kind='income', amount=D('1')))


@pytest.mark.parametrize('kind', ['purchase', 'sale', 'income', 'capital_cost', 'charge',
                                  'redemption', 'exchange_in', 'exchange_out', 'bonus'])
def test_zero_amount_and_bonus_remain_rejected(kind):
    with pytest.raises(ValidationError):
        cash_flows.FlowIn(flow_date=date(2020, 1, 1), kind=kind, amount=D('0'))


def test_owner_writer_rejects_inexact_sum_without_replacing(db_session, family):
    asset = family[2]
    valid = owners.OwnerShare(family[1][0].id, None, D('100'))
    owners.set_owners(db_session, asset.id, [valid])
    with pytest.raises(owners.ShareSumError, match='total 100'):
        owners.set_owners(db_session, asset.id, [owners.OwnerShare(valid.member_id, None, D('99.9999'))])
    assert db_session.query(AssetOwner).filter_by(asset_id=asset.id).one().share_pct == D('100')


def test_latest_balance_cutoff_and_duplicate_rejection(db_session, family):
    loan = AssetLiability(asset_id=family[2].id, kind='gold_loan')
    db_session.add(loan)
    db_session.flush()
    assert liabilities.latest_balance(db_session, loan.id) is None
    first = liabilities.add_balance(db_session, loan.id, liabilities.BalanceIn(
        as_on=date(2020, 1, 1), outstanding=D('100')))
    last = liabilities.add_balance(db_session, loan.id, liabilities.BalanceIn(
        as_on=date(2021, 1, 1), outstanding=D('80')))
    assert liabilities.latest_balance(db_session, loan.id).id == last.id
    assert liabilities.latest_balance(db_session, loan.id, on=date(2020, 1, 1)).id == first.id
    assert liabilities.latest_balance(db_session, loan.id, on=date(2019, 1, 1)) is None
    with pytest.raises(ValueError, match='A balance already exists for this liability and date'):
        liabilities.add_balance(db_session, loan.id, liabilities.BalanceIn(
            as_on=date(2021, 1, 1), outstanding=D('70')))
    assert db_session.query(LiabilityBalance).filter_by(liability_id=loan.id).count() == 2


def test_persisted_xirr_valuation_age_setting(db_session, family):
    key = 'assets.xirr_valuation_max_age_months'
    assert settings.KNOWN_SETTING_KEYS[key] == (12, 'months')
    user, members, _ = family
    add_holding(db_session, user.id, members[0].id)
    on = date(2022, 3, 1)
    settings.clear_settings_cache()
    try:
        assert xirr_adapter.family_xirr(db_session, [members[0].id], on=on) is not None
        db_session.add(AppSetting(key=key, value=1, effective_from=date(2022, 1, 1),
                                  approved_by='test reviewer'))
        db_session.flush()
        settings.clear_settings_cache()
        result = xirr_adapter.family_xirr_details(db_session, [members[0].id], on=on)
        assert result.value is None and result.excluded[0].reason == 'valuation_stale'
    finally:
        settings.clear_settings_cache()


def test_unsolvable_holding_excluded_before_family_solver(db_session, family, monkeypatch):
    user, members, _ = family
    add_holding(db_session, user.id, members[0].id)
    bad = add_holding(db_session, user.id, members[0].id, value=D('222'))
    real_solver = xirr_adapter.xirr
    def solve(flows):
        return None if any(amount == D('222') for _, amount in flows) else real_solver(flows)
    monkeypatch.setattr(xirr_adapter, 'xirr', solve)
    result = xirr_adapter.family_xirr_details(db_session, [members[0].id])
    assert abs(result.value - D('0.1')) < D('0.001')  # 365 vs 366-day year in the fixture
    assert [(entry.asset_id, entry.reason) for entry in result.excluded] == [(bad.id, 'xirr_unavailable')]


def test_latest_balance_legacy_same_date_uses_id(db_session, family):
    loan = AssetLiability(asset_id=family[2].id, kind='gold_loan')
    db_session.add(loan)
    db_session.flush()
    rows = [LiabilityBalance(id=UUID(int=i), liability_id=loan.id, as_on=date(2020, 1, 1),
                             outstanding=D(i), source='manual') for i in [2, 1]]
    db_session.add_all(rows)
    db_session.flush()
    assert liabilities.latest_balance(db_session, loan.id).id == rows[0].id


@pytest.mark.parametrize('charges', [D('-1'), D('NaN'), D('Infinity'), 1.5])
def test_adapter_rejects_invalid_stored_charges(charges):
    flow = AssetCashFlow(flow_date=date(2020, 1, 1), kind='purchase', amount=D('100'), charges=charges)
    with pytest.raises(ValueError, match='Charges must be finite non-negative Decimals'):
        xirr_adapter.to_cashflows([flow], None)
