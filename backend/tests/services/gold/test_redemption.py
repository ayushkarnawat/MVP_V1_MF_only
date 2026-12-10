from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import select

from app.models.assets import AssetCashFlow
from app.models.metals import MetalRateAnchor, SgbSeries
from app.services.gold import redemption, sale


@pytest.fixture
def bond(db_session, gold):
    asset, detail, _ = gold
    series = SgbSeries(name='Test series', tranche_code='TEST-2020', isin='TEST00000001',
                       subscription_from=date(2019, 12, 20), subscription_to=date(2019, 12, 25),
                       issue_date=date(2020, 1, 1), issue_price=D('4000'), rate_pct=D('2.5'),
                       first_premature_date=date(2025, 1, 1), maturity_date=date(2028, 1, 1),
                       interest_dates=[], source_url='https://example.test/issue')
    db_session.add(series)
    db_session.flush()
    asset.subtype = detail.gold_type = 'sgb'
    detail.sgb_series_id = series.id
    for day, kind in [(date(2025, 1, 1), 'sgb_premature_redemption'),
                      (date(2028, 1, 1), 'sgb_final_redemption')]:
        db_session.add(MetalRateAnchor(anchor_date=day, window_start=day-timedelta(days=3),
                                       window_end=day-timedelta(days=1), metal='gold',
                                       price_per_g_999=D('8000'), kind=kind, sgb_series_id=series.id,
                                       source_url='https://example.test/redemption'))
    db_session.flush()
    return asset, series


def flows(db, asset):
    return list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id)))


def test_auto_redemption_asks_did_you_still_hold_it(db_session, bond):
    asset, series = bond
    day = date(2028, 1, 2)
    assert redemption.propose(db_session, asset.id, proposed_on=date(2025, 1, 2)) is None
    early = redemption.propose(db_session, asset.id, proposed_on=date(2025, 1, 2), premature=True)
    assert early.redemption_date == date(2025, 1, 1)
    proposal = redemption.propose(db_session, asset.id, proposed_on=day)
    assert (proposal.holding_id, proposal.series_id, proposal.amount) == (asset.id, series.id, D('80000'))
    assert proposal.default_confirmed_after == day + timedelta(days=30)
    assert not proposal.default_confirmed_on(day + timedelta(days=29))
    assert proposal.default_confirmed_on(day + timedelta(days=30))
    assert asset.status == 'active' and len(flows(db_session, asset)) == 1


def test_confirmed_redemption_writes_redemption_flow_source_rbi_notice_and_moves_to_past(db_session, bond):
    asset, _ = bond
    sale.sell(db_session, asset.id, quantity=D('2'), amount=D('15000'), on=date(2027, 1, 1))
    proposal = redemption.propose(db_session, asset.id, proposed_on=date(2028, 1, 2))
    flow = redemption.confirm(db_session, proposal, held=True, on=date(2028, 1, 3))
    assert (flow.kind, flow.source, flow.flow_date, flow.quantity, flow.amount) == (
        'redemption', 'rbi_notice', date(2028, 1, 1), D('8'), D('64000'))
    assert asset.status == 'past'
    with pytest.raises(ValueError):
        redemption.confirm(db_session, proposal, held=True, on=date(2028, 1, 4))
    assert len(flows(db_session, asset)) == 3


def test_denied_redemption_writes_nothing(db_session, bond):
    asset, _ = bond
    proposal = redemption.propose(db_session, asset.id, proposed_on=date(2028, 1, 2))
    assert redemption.confirm(db_session, proposal, held=False, on=date(2028, 1, 3)) is None
    assert asset.status == 'active' and len(flows(db_session, asset)) == 1


def test_fractional_redemption_proposal_and_confirmation_round_half_up(db_session, bond):
    asset, series = bond
    purchase = next(f for f in flows(db_session, asset) if f.kind == 'purchase')
    purchase.quantity = D('10.5')
    anchor = db_session.scalar(select(MetalRateAnchor).where(
        MetalRateAnchor.sgb_series_id == series.id,
        MetalRateAnchor.kind == 'sgb_final_redemption'))
    anchor.price_per_g_999 = D('7123.450')
    db_session.flush()
    proposal = redemption.propose(db_session, asset.id, proposed_on=date(2028, 1, 2))
    assert proposal.amount == D('74796.23')
    result = redemption.confirm(db_session, proposal, held=True, on=date(2028, 1, 3))
    assert result.amount == D('74796.23') and result.quantity == D('10.5')
    assert asset.status == 'past'
