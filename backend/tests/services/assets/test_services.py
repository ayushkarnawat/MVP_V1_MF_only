from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models.assets import Asset, AssetCashFlow, AssetLiability, AssetOwner, AssetValuation, LiabilityBalance
from app.services.assets import cash_flows, liabilities, lots, valuations, xirr_adapter

D = Decimal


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
        flow_date=bought, kind='purchase', amount=D('100'), source='manual'))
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
        captured.extend(flows)
        return D('0.1')
    monkeypatch.setattr(xirr_adapter, 'xirr', solve)
    assert xirr_adapter.family_xirr(db_session, [members[0].id, members[0].id]) == D('0.1')
    assert sorted(captured) == [(date(2020, 1, 1), D('-25')), (date(2022, 1, 1), D('30.25'))]
    assert xirr_adapter.family_xirr(db_session, []) is None


def test_add_balance_preserves_history(db_session, family):
    loan = AssetLiability(asset_id=family[2].id, kind='gold_loan')
    db_session.add(loan)
    db_session.flush()
    for outstanding in ['100', '80']:
        liabilities.add_balance(db_session, loan.id, liabilities.BalanceIn(
            as_on=date(2026, 1, 1), outstanding=D(outstanding), source='manual'))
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
    result = xirr_adapter.family_xirr(db_session, [members[0].id])
    assert result is not None and result.is_finite()


def test_purchase_xirr_available_at_365_days(db_session, family):
    user, members, _ = family
    bought = date(2020, 1, 1)
    add_holding(db_session, user.id, members[0].id, bought=bought, valued=bought+timedelta(days=365))
    assert abs(xirr_adapter.family_xirr(db_session, [members[0].id]) - D('0.21')) < D('0.000001')


def test_past_asset_uses_sale_without_terminal_value(db_session, family):
    user, members, _ = family
    asset = add_holding(db_session, user.id, members[0].id, status='past', value=D('999999'))
    cash_flows.add_flow(db_session, asset.id, cash_flows.FlowIn(
        flow_date=date(2022, 1, 1), kind='sale', amount=D('121')))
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
