from dataclasses import replace
from decimal import Decimal as D

import pytest

from app.services.tax.whatif_math import (
    LotSale, TaxRates, NoBreakEven, cost_for_tax, gains_after_set_off,
    tax_on_sale, round_rupee, reinvestable, grow, compare_at_horizon,
    difference_per_year, break_even, sensitivity_grid, projection,
)

LOTS = [
    LotSale(D(195000), D(410000), True, D(260000), 'equity'),
    LotSale(D(320000), D(460000), True, None, 'equity'),
    LotSale(D(100000), D(130000), False, None, 'equity', exit_load=D(1300)),
]
RATES = TaxRates(D('.20'), D('.125'), D(125000), None, D(0), D('.04'), D('.00001'), D('.00005'))
KEEP = [LotSale(D(680000), D(1000000), True, None, 'equity')]
SWITCH = [LotSale(D(971221), D(971221), True, None, 'equity')]


def compare(k=D('.11'), s=D('.13'), months=120):
    return compare_at_horizon(KEEP, SWITCH, k, s, months, RATES, RATES)


def test_cost_for_tax_grandfathering_cases():
    assert cost_for_tax(D(195000), D(260000), D(410000)) == D(260000)
    assert cost_for_tax(D(195000), D(260000), D(230000)) == D(230000)
    assert cost_for_tax(D(300000), D(260000), D(410000)) == D(300000)
    assert cost_for_tax(D(195000), None, D(195000)) == D(195000)


def test_pdf_example_tax_and_reinvestable():
    t = tax_on_sale(LOTS, RATES)
    assert (t.long_tax, t.short_tax, t.cess, t.total) == (D(20625), D(5740), D('1054.60'), D('27419.60'))
    r = reinvestable(D(1000000), D(1300), D(10), round_rupee(t.total), RATES.stamp)
    assert (r.stt, r.stamp_duty, r.reinvestable) == (D(10), D(49), D(971221))


def test_values_after_ten_years_and_year_ten_tax():
    r = compare()
    assert (round_rupee(r.keep_value), round_rupee(r.switch_value)) == (D(2839421), D(3296875))
    assert (round_rupee(r.keep_tax), round_rupee(r.switch_tax)) == (D(264475), D(286085))
    assert round_rupee(r.difference) == D(435844)
    assert round_rupee(difference_per_year(r.difference, r.keep_after_tax, 10) * 10000) == D(158)


def test_equal_returns_keep_wins_by_33234():
    assert round_rupee(compare(s=D('.11')).difference) == D(-33234)


def test_break_even_by_bisection_and_before_tax_contrast():
    assert (break_even(lambda s: compare(s=s).difference) * 100).quantize(D('.0001')) == D('11.1528')
    before_tax = (D(1000000) * D('1.11') ** 10 / D(971221)) ** (D(1) / 10) - 1
    assert (before_tax * 100).quantize(D('.01')) == D('11.32')


def test_grid_centre_and_corners_match_the_mockup():
    g = sensitivity_grid(lambda k, s: compare(k, s).difference, D('.11'), D('.13'))
    expected = [
        ['1.70', '3.77', '6.03', '8.47', '11.11'],
        ['-.27', '1.81', '4.06', '6.50', '9.14'],
        ['-2.41', '-.33', '1.92', '4.36', '7.00'],
        ['-4.73', '-2.65', '-.40', '2.04', '4.68'],
        ['-7.24', '-5.16', '-2.91', '-.47', '2.17'],
    ]
    assert [[(v / 100000).quantize(D('.01')) for v in row] for row in g] == [[D(v) for v in row] for row in expected]
    assert round_rupee(g[2][3]) == D(435844)


def test_projection_values_by_year():
    p = projection(lambda y: compare(months=12 * y).difference, 10)
    assert [(v / 100000).quantize(D('.001')) for v in p[:3]] == [D('.270'), D('.449'), D('.672')]
    assert (p[9] / 100000).quantize(D('.001')) == D('4.358')
    assert len(p) == 10


def test_set_off_rules():
    def lot(gain, long):
        return LotSale(D(0), D(gain), long, None, 'equity')
    s = gains_after_set_off([lot(-5, False), lot(8, False), lot(-3, True), lot(10, True)])
    assert (s.short_gain, s.long_gain) == (D(3), D(7))
    s = gains_after_set_off([lot(-9, False), lot(4, False), lot(10, True)])
    assert (s.short_gain, s.long_gain) == (D(0), D(5))
    s = gains_after_set_off([lot(-9, True), lot(4, False)])
    assert (s.short_gain, s.long_gain) == (D(4), D(0))


def test_exemption_once_per_side_and_never_negative():
    one = LotSale(D(0), D(100000), True, None, 'equity')
    assert tax_on_sale([one], RATES).long_tax == 0
    assert tax_on_sale([one, one], RATES).long_tax == D(9375)


def test_slab_fund_has_no_exemption_and_uses_the_slab():
    t = tax_on_sale([LotSale(D(0), D(200000), False, None, 'slab')], replace(RATES, slab=D('.30')))
    assert (t.slab_tax, t.long_tax, t.short_tax, t.total) == (D(60000), D(0), D(0), D(62400))


def test_surcharge_capped_at_fifteen_percent():
    t = tax_on_sale([LotSale(D(0), D(1125000), True, None, 'equity')], replace(RATES, surcharge=D('.15')))
    assert (t.long_tax, t.surcharge, t.cess) == (D(125000), D(18750), D(5750))


def test_break_even_raises_when_there_is_none():
    with pytest.raises(NoBreakEven):
        break_even(lambda s: D(1))


def test_short_term_switch_fund_when_horizon_under_twelve_months():
    r = compare(months=11)
    gain = grow(D(971221), D('.13'), D(11) / 12) - D(971221)
    assert r.switch_tax == gain * D('.20') * D('1.04')
    assert r.switch_tax == D('23948.67146899319734133605714')
