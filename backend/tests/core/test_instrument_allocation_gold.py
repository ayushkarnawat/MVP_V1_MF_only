from dataclasses import replace
from decimal import Decimal

from app.models.enums import PlanType
from app.services.dashboard.instrument_allocation import compute_instrument_allocation
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.allocation import build_allocation


def _gold_allocation(manual='0', enabled_assets=()):
    allocation = build_allocation(total_value=Decimal('300') + Decimal(manual), mix=None,
        buckets={'equity': Decimal('200'), 'gold': Decimal('100') + Decimal(manual)}, members=None)
    allocation = replace(allocation, by_source={'gold': {
        'mf_folios': Decimal('100'), 'manual': Decimal(manual)}})
    holdings = [HoldingRow(
        scheme_id=key, scheme_name=name, amc_name='Test AMC',
        household_member_id='m1', household_member_name='Test investor',
        plan_type=PlanType.DIRECT, units_held='10', average_nav='10',
        current_nav='20', current_nav_date=None, amount_invested=invested,
        current_value=value, current_profit_total=None, realized_gain='0',
        unrealized_gain=None, today_gain=None, nav_unavailable=False,
    ) for key, name, value, invested in [('s1', 'Test fund', '200', '150'),
                                        ('s2', 'Test Gold Fund', '100', '80')]]
    return compute_instrument_allocation(holdings, DashboardXirrSummary(None, None),
        allocation=allocation, enabled_assets=enabled_assets)


def test_gold_funds_stay_live_when_gold_flag_off():
    gold = next(row for row in _gold_allocation() if row.label == 'Gold')
    assert gold.status == 'live'
    assert gold.current_value == Decimal('100')


def test_gold_gain_uses_matching_value_and_invested():
    gold = next(row for row in _gold_allocation('50', ('gold',)) if row.label == 'Gold')
    assert gold.current_value == Decimal('150')
    assert gold.invested == Decimal('80')
    assert gold.gain_loss == Decimal('20')


def test_buckets_add_to_total_with_flag_off():
    assert sum((row.current_value for row in _gold_allocation() if row.status == 'live'), Decimal('0')) == Decimal('300')
