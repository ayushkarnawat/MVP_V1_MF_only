from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import uuid4

from app.models.assets import AssetCashFlow
from app.services.analytics.xirr import xirr
from app.services.gold.fine_grams import GoldHolding
from app.services.gold.same_money import compare, this_month
from app.services.metals.provider import RateQuote

D = Decimal


def test_same_money_in_gold_excludes_estimated_gift_rough_unknown():
    start, end = date(2020, 1, 1), date(2022, 1, 1)
    quote = RateQuote(D('200'), end, 'etf_nav_derived', 'Gold price', False, 0)
    flow = AssetCashFlow(flow_date=start, amount=D('1000'), charges=D('10'), kind='purchase', source='manual', is_estimate=False)
    h = GoldHolding(uuid4(), 'physical', D('10'), quote, acquired_on=start, flows=(flow,))
    excluded = [replace(h, cost_basis_kind=k) for k in ('estimated_from_rate', 'gift_or_inheritance', 'unknown')]
    excluded += [replace(h, entry_precision='rough')]
    result = compare([h, *excluded], on=end, current_rate=D('200'), rate_on=lambda day: D('100'))
    assert result.invested == D('1010') and result.value == D('2020')
    assert result.xirr == xirr([(start, D('-1010')), (end, D('2020'))])
    assert result.excluded_count == 4
    assert compare(excluded, on=end, current_rate=D('200'), rate_on=lambda day: D('100')).xirr is None


def test_this_month_line():
    result = this_month(opening_value=D('3900000'), closing_value=D('3962400'),
                        net_contributions=D('0'), opening_rate=D('10000'), closing_rate=D('10160'))
    assert result.gain == D('62400') and result.rate_change_pct == D('1.6')
    assert this_month(opening_value=D('3900000'), closing_value=D('4062400'),
        net_contributions=D('100000'), opening_rate=D('10000'), closing_rate=D('10160')).gain == D('62400')
