from decimal import Decimal as D

import pytest

from app.services.fund_page.insights import rules
from app.services.dashboard.portfolio_insights import _pct as portfolio_pct


@pytest.mark.parametrize('rule,inputs', [
    (rules.rule_top5_weight, rules.InsightInputs(top5_weight=D('100.5'))),
    (rules.rule_sector_concentration, rules.InsightInputs(sector_weights={'Banking': D('100.5')})),
    (rules.rule_overlap, rules.InsightInputs(overlap_pairs=[('Example Fund', D('100.5'))])),
    (rules.rule_market_cap_spread, rules.InsightInputs(cap_shares={'Large': D('100.5'), 'Mid': D(20), 'Small': D(20)})),
    (None, None),
])
def test_share_percent_never_above_100(rule, inputs):
    if rule is not None:
        fact = rule(inputs)
        assert fact is not None
        assert fact.evidence[0][1] == '100%'
        assert '100.5%' not in fact.text
    assert portfolio_pct(D('100.5'), D(100)) == D('100.0000')
    assert portfolio_pct(D('-0.5'), D(100)) == D('0.0000')
    assert portfolio_pct(D(1), D(0)) == D('0.0000')


def test_gain_percent_above_100_is_not_clamped():
    fact = rules.rule_long_term_vs_category(rules.InsightInputs(return_5y=D('125.5'), category_return_5y=D('110.25')))
    assert fact.evidence == [('Fund return', '125.5%'), ('Category return', '110.25%')]
    assert '125.5%' in fact.text
