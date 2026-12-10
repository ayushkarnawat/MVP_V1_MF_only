from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.admin import AdminUser
from app.models.assets import Asset, AssetCashFlow, GoldDetail
from app.models.metals import SchemeCorporateAction
from app.models.reference import NavHistory, Scheme
from app.services.assets.cash_flows import FlowIn, add_flow
from app.services.gold.splits import confirm, propose

D = Decimal
ON = date(2026, 2, 6)


def setup_split(g6b_family, source='manual'):
    db, user, _ = g6b_family
    scheme = Scheme(name='Test gold ETF', amc_name='Test AMC', sebi_category='Gold ETF')
    db.add(scheme)
    db.flush()
    asset = Asset(user_id=user, asset_class='gold', subtype='etf', name='Test units', status='active',
        acquired_on=date(2020, 1, 1), acquired_on_precision='day', cost_basis_kind='purchase',
        entry_precision='exact', source=source)
    db.add(asset)
    db.flush()
    db.add(GoldDetail(asset_id=asset.id, gold_type='etf', scheme_id=scheme.id))
    row = add_flow(db, asset.id, FlowIn(flow_date=date(2020, 1, 1), kind='purchase', quantity=D('10'),
        unit_price=D('1000'), amount=D('10000'), source='manual' if source=='manual' else 'import'))
    db.add_all([NavHistory(scheme_id=scheme.id, date=date(2026, 2, 5), nav=D('1000')),
                NavHistory(scheme_id=scheme.id, date=ON, nav=D('100'))])
    db.flush()
    admin = AdminUser(email='split-admin@example.invalid', name='Test Admin', role='owner', status='active')
    db.add(admin)
    db.flush()
    return db, admin.id, scheme, asset, row


def test_split_proposed_at_3x_break_not_applied_until_confirmed(g6b_family):
    db, _, scheme, _, row = setup_split(g6b_family)
    db.get(NavHistory, (scheme.id, date(2026, 2, 5))).nav = D('900')
    db.get(NavHistory, (scheme.id, ON)).nav = D('300')
    db.flush()
    action = propose(db, scheme_id=scheme.id, on=ON)
    assert isinstance(action, SchemeCorporateAction) and action.confirmed_at is None
    assert (action.ratio_num, action.ratio_den) == (3, 1)
    assert row.quantity == D('10') and row.amount == D('10000')
    assert propose(db, scheme_id=scheme.id, on=ON).id == action.id
    db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 2, 7), nav=D('301')))
    db.flush()
    assert propose(db, scheme_id=scheme.id, on=date(2026, 2, 7)) is None


def test_confirmed_split_rescales_only_manually_typed_units_and_adds_visible_row(g6b_family):
    db, user, scheme, asset, row = setup_split(g6b_family)
    action = propose(db, scheme_id=scheme.id, on=ON)
    confirm(db, action.id, confirmed_by=user)
    assert row.quantity == D('100') and row.unit_price == D('100') and row.amount == D('10000')
    rows = list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id)))
    assert any(r.item_label == 'Units adjusted for 10:1 split on 6 Feb' and r.amount == 0 for r in rows)
    confirm(db, action.id, confirmed_by=user)
    assert row.quantity == D('100') and len(list(db.scalars(select(AssetCashFlow)))) == 2


@pytest.mark.parametrize('source', ['import', 'mf_link', 'manual'])
def test_statement_imported_units_untouched_by_split(g6b_family, source):
    db, user, scheme, _, row = setup_split(g6b_family, source=source)
    row.source = 'import'
    db.flush()
    confirm(db, propose(db, scheme_id=scheme.id, on=ON).id, confirmed_by=user)
    assert row.quantity == D('10') and row.unit_price == D('1000')
    assert len(list(db.scalars(select(AssetCashFlow)))) == 1


def test_confirmed_split_rescales_estimate_purchase_on_manual_etf(g6b_family):
    db, admin, scheme, asset, row = setup_split(g6b_family)
    asset.cost_basis_kind = 'estimated_from_rate'
    row.source, row.is_estimate = 'estimate', True
    db.flush()
    action = propose(db, scheme_id=scheme.id, on=ON)
    confirm(db, action.id, confirmed_by=admin)
    assert row.quantity == D('100') and row.unit_price == D('100')
    assert row.amount == D('10000') and row.source == 'estimate' and row.is_estimate
    confirm(db, action.id, confirmed_by=admin)
    assert row.quantity == D('100')
    assert len(list(db.scalars(select(AssetCashFlow)))) == 2
