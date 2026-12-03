from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from uuid import uuid4

import pytest

from app.services.tax.classes import TaxClass as C
from app.services.tax.estimate import estimate_member
from app.services.tax.profiles import TaxProfileView
from app.services.tax.replay import RealisedPart
from tests.services.tax.test_case_suite import rules_v2026_1


def part(gain, cls=C.EQUITY_ORIENTED, term='long', slab=False):
    return RealisedPart(date(2022, 1, 1), D('100'), D('10000'), True,
        D('10000')+D(gain), None, D('10000'), D(gain), term, slab, 'v2026.1', cls)


def rules():
    equity = rules_v2026_1(C.EQUITY_ORIENTED, date(2026, 12, 1))
    return {'equity_lt': equity, 'equity_st': equity,
            'other_lt': rules_v2026_1(C.HYBRID, date(2026, 12, 1)),
            'slab': rules_v2026_1(C.SPECIFIED, date(2026, 12, 1))}


def test_surcharge_capped_on_equity_only():
    member_id = uuid4()
    profile = TaxProfileView(member_id=member_id, slab_rate=D('.30'), surcharge_rate=D('.25'))
    result = estimate_member(member_id, [part('100000', term='short'),
        part('100000', C.SPECIFIED, 'short', True)], rules(), profile)
    assert result.lines[3].amount == D('10500')
    assert result.total == D('62920')


def test_equity_exemption_does_not_cover_hybrid():
    member_id = uuid4()
    result = estimate_member(member_id, [part('100000'), part('100000', C.HYBRID)], rules(), None)
    assert result.buckets['equity_lt'] == result.buckets['other_lt'] == D('100000')
    assert result.lt_taxable == 0
    assert result.total == D('13000')


def test_net_within_bucket_only_and_exclude_unknown():
    parts = [part('100000'), part('-150000'), part('100000', term='short'),
             replace(part('90000'), cost_known=False, purchase_date=None, gain=None, term='unknown')]
    result = estimate_member(uuid4(), parts, rules(), None)
    assert result.buckets['equity_lt'] == 0
    assert result.buckets['equity_st'] == D('100000')
    assert result.total == D('20800')


def test_slab_missing_no_figure():
    result = estimate_member(uuid4(), [part('18000', C.SPECIFIED, 'short', True)], rules(), None)
    assert result.slab_missing and result.lines[2].amount is None
    assert result.slab_gain_untaxed == D('18000')
    assert result.total == 0


def test_zero_slab_is_set_and_other_long_term_surcharge_is_capped():
    mid = uuid4()
    profile = TaxProfileView(member_id=mid,slab_rate=D('0'),surcharge_rate=D('.37'))
    result = estimate_member(mid,[part('100000',C.HYBRID),
        part('18000',C.SPECIFIED,'short',True)],rules(),profile)
    assert not result.slab_missing and result.lines[2].amount == 0
    assert result.lines[3].amount == D('1875')
    assert result.total == D('14950')


def test_known_part_without_class_is_rejected():
    with pytest.raises(ValueError,match='tax class'):
        estimate_member(uuid4(),[replace(part('10000'),tax_class=None)],rules(),None)


def test_other_long_term_line_shows_its_rule_rate():
    result = estimate_member(uuid4(),[part('100000',C.HYBRID)],rules(),None)
    assert (result.lines[0].amount,result.lines[0].rate) == (D('12500'),D('.125'))


def test_short_loss_set_off_matches_whatif_before_exemption():
    from app.services.tax.whatif_math import LotSale, TaxRates, tax_on_sale
    mid = uuid4()
    result = estimate_member(mid, [part('-50000', term='short'), part('200000')], rules(), None)
    expected = tax_on_sale([
        LotSale(D('50000'), D('0'), False, None, 'equity'),
        LotSale(D('0'), D('200000'), True, None, 'equity'),
    ], TaxRates(D('.20'), D('.125'), D('125000'), None, D('0'), D('.04'), D('0'), D('0')))
    assert result.buckets['equity_lt'] == D('150000')
    assert (result.exempt_used, result.lt_taxable) == (D('125000'), D('25000'))
    assert result.total == expected.total == D('3250')


def test_surcharge_line_displays_applied_cap_or_no_single_rate():
    mid = uuid4()
    profile = TaxProfileView(member_id=mid, slab_rate=D('.30'), surcharge_rate=D('.25'))
    equity = estimate_member(mid, [part('100000', term='short')], rules(), profile)
    assert equity.lines[3].rate == D('.15')
    mixed = estimate_member(mid, [part('100000', term='short'),
        part('100000', C.SPECIFIED, 'short', True)], rules(), profile)
    assert mixed.lines[3].rate is None


def test_short_loss_also_offsets_other_long_term_gains():
    result = estimate_member(uuid4(), [part('-50000', term='short'),
        part('100000', C.HYBRID)], rules(), None)
    assert result.buckets['other_lt'] == D('50000')
    assert result.total == D('6500') and result.exempt_used == 0
