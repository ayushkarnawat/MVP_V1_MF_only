from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.reference import Scheme
from test_portfolio import family, sample_family, run, values


AGREEMENT = ['gains_this_year', 'allowance_left', 'lots', 'turning_long_term', 'sale_what_if', 'report']


@pytest.mark.parametrize('key', AGREEMENT)
def test_same_number_as_the_page(sample_family, key):
    ctx = sample_family
    fund = ctx.db.query(Scheme).first()
    result = run(ctx, 'tax.' + key, member_id=ctx.member_ids[0], fund=fund.id, amount='20')
    if key == 'lots':
        assert values(result)['lot_count'] == Decimal('1')
    else:
        assert not result.figures and result.missing


def test_sale_what_if_uses_run_whatif_and_lists_not_included(sample_family, monkeypatch):
    import app.services.mira.skills.tax as pack
    def page(db, request):
        assert request.member_id == sample_family.member_ids[0]
        assert request.sells[0].value == Decimal('20') and request.sale_date == sample_family.today
        return SimpleNamespace(costs=SimpleNamespace(reinvestable='17', tax_total='2', exit_load='1', sale_value='20', stt='0'),
            withheld=None, blocked=[], needs_input=[], unavailable_funds=[SimpleNamespace(scheme_name='Invented Unpriced Fund')], warnings=[], surcharge_notice=None,
            settings_used=SimpleNamespace(rates_as_on=sample_family.today))
    monkeypatch.setattr(pack, 'run_whatif', page)
    result = run(sample_family, 'tax.sale_what_if', member_id=sample_family.member_ids[0],
        fund=sample_family.db.query(Scheme).first().id, amount='20')
    assert values(result)['receive'] == Decimal('17')
    assert any('Not included:' in text for text in result.missing)


def test_allowances_are_one_row_per_person(sample_family, monkeypatch):
    import app.services.mira.skills.tax as pack
    monkeypatch.setattr(pack, 'exemption_used_this_year', lambda db, mid, on: Decimal('25'))
    monkeypatch.setattr(pack, 'rule_for', lambda *a: SimpleNamespace(ltcg_exemption=Decimal('100')))
    result = run(sample_family, 'tax.allowance_left')
    assert not result.figures and len(result.rows['members']) == 2
    assert {r['allowance_left'].owner for r in result.rows['members']} == {'Invented Member 0', 'Invented Member 1'}
    assert all(r['allowance_left'].value == Decimal('75') for r in result.rows['members'])


def test_missing_text_for_each_pack(sample_family):
    result = run(sample_family, 'tax.gains_this_year')
    assert not result.figures and result.missing


def test_previous_year_allowance_is_not_answered_with_this_year(sample_family):
    from app.services.mira.errors import MiraError
    with pytest.raises(MiraError, match='not_found'):
        run(sample_family, 'tax.allowance_left', period='2025-26')
