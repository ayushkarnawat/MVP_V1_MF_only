from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest

from app.api.gold import build_dashboard
from app.models.assets import Asset, AssetCashFlow, AssetOwner, GoldDetail
from app.models.folio import Folio
from app.models.reference import Scheme, NavHistory
from app.models.user import User, HouseholdMember
from app.services.metals.provider import EtfDerivedProvider, RateQuote

ON = date(2026, 12, 15)


@pytest.fixture
def family(db_session, monkeypatch):
    db = db_session
    user = User(phone_number='test-duplicate-gold', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Test investor', created_at=datetime.now(timezone.utc))
    scheme = Scheme(name='Test gold fund', amc_name='Test AMC', sebi_category='Gold fund')
    db.add_all([member, scheme])
    db.flush()
    db.add(NavHistory(scheme_id=scheme.id, date=ON, nav=D('100')))
    for kind, name in [('fund', 'Test gold fund'), ('physical', 'Test bar')]:
        asset = Asset(user_id=user.id, asset_class='gold', subtype=kind, name=name, status='active',
            acquired_on_precision='day', cost_basis_kind='unknown', entry_precision='exact', source='manual')
        db.add(asset)
        db.flush()
        db.add(AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=D('100')))
        db.add(GoldDetail(asset_id=asset.id, gold_type=kind, scheme_id=scheme.id if kind == 'fund' else None,
            form='bar' if kind == 'physical' else None, gross_weight_g=D('10') if kind == 'physical' else None,
            fine_weight_g=D('10') if kind == 'physical' else None))
        db.add(AssetCashFlow(asset_id=asset.id, flow_date=date(2020, 1, 1), kind='purchase',
                            amount=D('1000'), quantity=D('10'), source='manual', is_estimate=False))
    db.flush()
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda *args: RateQuote(D('40'), ON,
        'etf_nav_derived', 'Test', False, 0))
    return db, user, member, scheme


def _import_folio(family):
    db, _, member, scheme = family
    db.add(Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='TEST-FOLIO'))
    db.flush()


def test_notice_returned_when_excluded(family):
    db, user, _, _ = family
    _import_folio(family)
    result = build_dashboard(db, user.id, 'combined', ON).model_dump(mode='json')
    assert result['notices'] == ['duplicate_of_mf_folio']
    assert result['duplicate_holding_names'] == ['Test gold fund']


def test_no_notice_when_nothing_excluded(family):
    db, user, _, _ = family
    result = build_dashboard(db, user.id, 'combined', ON).model_dump(mode='json')
    assert result['notices'] == []
    assert result['duplicate_holding_names'] == []


def test_duplicate_excluded_from_gold_totals(family):
    db, user, _, _ = family
    assert build_dashboard(db, user.id, 'combined', ON).tiles.total_value == D('1400')
    _import_folio(family)
    result = build_dashboard(db, user.id, 'combined', ON)
    assert result.tiles.total_value == D('400')
    assert [r.name for r in result.holdings] == ['Test bar']
