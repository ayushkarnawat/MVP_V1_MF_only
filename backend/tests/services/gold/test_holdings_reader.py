"""Resolver acceptance tests; Claude runs these with the API contract suite."""
from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from uuid import UUID, uuid4

from sqlalchemy import select

from app.models.assets import AssetCashFlow, AssetOwner, AssetValuation, GoldDetail
from app.models.reference import NavHistory
from app.services.gold import holdings_reader as reader
from tests.api.test_gold import ON, MEMBERS, QUOTE, family, seed_family
from tests.api.test_head_change_routes import _db


def test_load_holdings_resolves_quantity_nav_purity_and_member_share(client, family):
    seed_family(client, family[1])
    db = _db(client)
    try:
        rows = reader.load_holdings(db, family[1], MEMBERS, ON)
        assert len(rows) == 6
        etf = next(r for r in rows if r.gold_type == 'etf')
        assert etf.quantity == D('6000') and etf.nav == D('136.40')
        physical = next(r for r in rows if r.id == UUID(int=305))
        assert physical.quantity == D('60') and physical.purity_factor == D('0.916')
        assert len(reader.load_holdings(db, family[1], [MEMBERS[0]], ON)) == 3
        assert reader.load_holdings(db, uuid4(), MEMBERS, ON) == []
        assert reader.load_holdings(db, family[1], [uuid4()], ON) == []
    finally:
        db.close()


def test_resolver_sales_future_flows_override_and_fraction_do_not_mutate_storage(client, family):
    seed_family(client, family[1])
    db = _db(client)
    aid = UUID(int=301)
    owner = db.scalar(select(AssetOwner).where(AssetOwner.asset_id == aid))
    owner.share_pct = D('50')
    db.add(AssetOwner(asset_id=aid, household_member_id=MEMBERS[1], share_pct=D('50')))
    db.add_all([
        AssetCashFlow(asset_id=aid, flow_date=ON, kind='sale', quantity=D('4'), amount=D('62000'), source='manual'),
        AssetCashFlow(asset_id=aid, flow_date=date(2026,10,1), kind='purchase', quantity=D('5'), amount=D('1'), source='manual'),
        AssetValuation(asset_id=aid, as_of=ON, value=D('200000'), source='manual_override'),
    ])
    db.commit()
    result = next(r for r in reader.load_holdings(db, family[1], [MEMBERS[0]], ON) if r.id == aid)
    assert result.quantity == D('8') and result.override_value == D('100000')
    assert result.flows[0].amount == D('46390')
    assert all(f.flow_date <= ON for f in result.flows)
    db.flush()
    assert db.scalar(select(AssetCashFlow.amount).where(AssetCashFlow.asset_id == aid,
        AssetCashFlow.kind == 'purchase', AssetCashFlow.flow_date < ON)) == D('92780')
    db.close()


def test_resolver_missing_rate_or_nav_never_invents_price(client, family, monkeypatch):
    seed_family(client, family[1])
    db = _db(client)
    monkeypatch.setattr(reader.EtfDerivedProvider, 'rate', lambda *args: None)
    assert reader.load_holdings(db, family[1], MEMBERS, ON) == []
    monkeypatch.setattr(reader.EtfDerivedProvider, 'rate', lambda *args: QUOTE)
    db.query(NavHistory).delete()
    db.commit()
    assert len(reader.load_holdings(db, family[1], MEMBERS, ON)) == 4
    db.close()


def test_resolver_purity_uses_settings_and_nav_never_looks_forward(client, family, monkeypatch):
    seed_family(client, family[1])
    db = _db(client)
    calls = []
    def setting(db, key, default, *, on):
        calls.append((key,on))
        return D('0.900') if key == 'gold.purity_factor.22k' else default
    monkeypatch.setattr(reader,'get_setting',setting)
    rows = reader.load_holdings(db,family[1],MEMBERS,ON)
    assert next(r for r in rows if r.id == UUID(int=305)).purity_factor == D('0.900')
    assert ('gold.purity_factor.22k', ON) in calls
    assert all(r.gold_type not in {'etf','fund'} for r in reader.load_holdings(db,family[1],MEMBERS,date(2026,9,29)))
    db.close()
