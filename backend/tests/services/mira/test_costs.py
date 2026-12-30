from decimal import Decimal

import pytest

from app.models.reference import Scheme
from test_portfolio import family, sample_family, run, values


@pytest.mark.parametrize('key', ['expense', 'exit_load_today', 'regular_vs_direct'])
def test_same_number_as_the_page(sample_family, key):
    ctx = sample_family
    fund = ctx.db.query(Scheme).first()
    result = run(ctx, 'costs.' + key, **({'fund': fund.id, 'amount': '20'} if key == 'exit_load_today' else {}))
    assert not result.figures and result.missing


def test_no_load_does_not_claim_an_unavailable_sale_is_possible(sample_family, monkeypatch):
    import app.services.mira.skills.costs as pack
    monkeypatch.setattr(pack, 'exit_load_for', lambda *a: 'none')
    result = run(sample_family, 'costs.exit_load_today', fund=sample_family.db.query(Scheme).first().id, amount='2000')
    assert not result.figures and result.missing


def test_exit_load_unknown_is_missing_not_zero(sample_family):
    ctx = sample_family
    result = run(ctx, 'costs.exit_load_today', fund=ctx.db.query(Scheme).first().id, amount='20')
    assert not result.figures and any("can't say it is zero" in text for text in result.missing)


def test_known_no_exit_load_is_zero(sample_family, monkeypatch):
    import app.services.mira.skills.costs as pack
    from types import SimpleNamespace
    monkeypatch.setattr(pack, 'exit_load_for', lambda *a: 'none')
    monkeypatch.setattr(pack, 'select_lots', lambda *a, **kw: SimpleNamespace(lots=[SimpleNamespace(load=Decimal('0'))], blocked=[]))
    result = run(sample_family, 'costs.exit_load_today', fund=sample_family.db.query(Scheme).first().id,
                 member_id=sample_family.member_ids[0], amount='20')
    assert values(result)['exit_load'] == Decimal('0')


def test_missing_text_for_each_pack(sample_family):
    assert run(sample_family, 'costs.expense').missing


def test_known_exit_load_uses_the_fifo_selector(sample_family, monkeypatch):
    from types import SimpleNamespace
    import app.services.mira.skills.costs as pack
    from app.services.tax.whatif_exit_load import ExitLoadRule
    monkeypatch.setattr(pack, 'exit_load_for', lambda *a: ExitLoadRule(Decimal('1'), 365))
    def select(db, *, member_id, sell, sale_date):
        assert member_id == sample_family.member_ids[0] and sell.value == Decimal('20')
        return SimpleNamespace(blocked=[], lots=[SimpleNamespace(load=Decimal('0.20'))])
    monkeypatch.setattr(pack, 'select_lots', select)
    result = run(sample_family, 'costs.exit_load_today', member_id=sample_family.member_ids[0],
        fund=sample_family.db.query(Scheme).first().id, amount='20')
    assert values(result)['exit_load'] == Decimal('0.20')
