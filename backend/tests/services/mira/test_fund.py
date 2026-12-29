from datetime import date
from decimal import Decimal

import pytest

from app.models.reference import Scheme
from app.services.fund_page.manager import build_manager
from app.services.fund_page.composition import build_composition
from app.services.fund_page.returns import inception_returns
from app.services.fund_page.risk import compute_risk
from app.services.fund_page.schemas import Unavailable
from app.services.mira.templates.fund import TEXTS
from test_portfolio import family, sample_family, run, values


AGREEMENT = [('facts', 'category'), ('returns', 'return_pct'), ('risk', 'fall'),
             ('holds', 'stock_count'), ('manager', 'manager'), ('costs', 'expense'), pytest.param('changes', 'change_count', marks=pytest.mark.xfail(strict=True, reason='not built yet, run 2a2'))]


@pytest.mark.parametrize('key,headline', AGREEMENT)
def test_same_number_as_the_page(sample_family, key, headline):
    ctx = sample_family
    fund = ctx.db.query(Scheme).first()
    if key == 'changes':
        from app.services.events.generators import scheme_changes
        assert scheme_changes(ctx.db, date(2026, 1, 1)) == []
        result = run(ctx, 'fund.changes', fund=fund.id)
        assert not result.figures and result.missing
        return
    if key == 'facts':
        assert values(run(ctx, 'fund.facts', fund=fund.id))['category'] == fund.sebi_category
        return
    if key == 'costs':
        result = run(ctx, 'fund.costs', fund=fund.id)
        assert not result.figures and result.missing
        return
    service = {'returns': inception_returns, 'risk': compute_risk, 'holds': build_composition, 'manager': build_manager}[key]
    page = service(ctx.db, fund, ctx.today)
    assert isinstance(page, Unavailable)
    result = run(ctx, 'fund.' + key, fund=fund.id)
    assert not result.figures and result.missing


def test_short_history_fund_says_too_new_for_returns(sample_family):
    ctx = sample_family
    fund = ctx.db.query(Scheme).first()
    fund.amfi_code = 999001
    ctx.db.flush()
    result = run(ctx, 'fund.returns', fund=fund.id, period='3Y')
    assert not result.figures
    assert any('too new' in text for text in result.missing)


def test_returns_percentage_is_not_multiplied_twice(sample_family, monkeypatch):
    import app.services.mira.skills.fund as pack
    from app.services.fund_page.schemas import ReturnsResponse
    monkeypatch.setattr(pack, 'inception_returns', lambda *a: ReturnsResponse(mode='inception', columns=['1Y'],
        rows={'fund': {'1Y': '14.2'}, 'benchmark': {'1Y': '12.1'}}, benchmark_reason=None))
    result = run(sample_family, 'fund.returns', fund=sample_family.db.query(Scheme).first().id)
    assert values(result)['return_pct'] == Decimal('14.2')
    assert values(result)['benchmark_return_pct'] == Decimal('12.1')
    assert TEXTS['fund.returns.past']['en'][0] in result.missing


def test_ordinary_return_disclaimer_is_not_a_degraded_failure(sample_family, monkeypatch):
    import app.services.mira.skills.portfolio as shared
    import app.services.mira.skills.fund as pack
    from app.services.fund_page.schemas import ReturnsResponse
    recorded = []
    monkeypatch.setattr(shared, 'record_degraded', lambda *args: recorded.append(args))
    monkeypatch.setattr(pack, 'inception_returns', lambda *a: ReturnsResponse(mode='inception', columns=['1Y'],
        rows={'fund': {'1Y': '14.2'}, 'benchmark': {'1Y': '12.1'}}, benchmark_reason=None))
    run(sample_family, 'fund.returns', fund=sample_family.db.query(Scheme).first().id)
    assert not recorded


def test_missing_text_for_each_pack(sample_family):
    ctx = sample_family
    result = run(ctx, 'fund.manager', fund=ctx.db.query(Scheme).first().id)
    assert result.missing and not result.figures


@pytest.mark.parametrize('key,service,page,headline,want', [
    ('risk', 'compute_risk', {'max_drawdown': {'value': '-18.5'}, 'window_start': date(2023, 12, 29), 'window_end': date(2026, 12, 29)}, 'fall', Decimal('-18.5')),
    ('holds', 'build_composition', {'stock_count': 7, 'holdings_as_of': date(2026, 11, 30), 'top10': [{'name': 'Invented Company', 'weight': '9.2'}]}, 'stock_count', Decimal('7')),
    ('manager', 'build_manager', {'reference_period': date(2026, 11, 30), 'managers': [{'name': 'Invented Manager', 'managing_since': date(2024, 1, 1)}]}, 'manager', 'Invented Manager'),
])
def test_ready_page_values_are_preserved(sample_family, monkeypatch, key, service, page, headline, want):
    from types import SimpleNamespace
    import app.services.mira.skills.fund as pack
    def obj(value):
        if isinstance(value, dict):
            return SimpleNamespace(**{k: obj(v) for k, v in value.items()})
        return [obj(v) for v in value] if isinstance(value, list) else value
    monkeypatch.setattr(pack, service, lambda *a: obj(page))
    result = run(sample_family, 'fund.' + key, fund=sample_family.db.query(Scheme).first().id)
    assert values(result)[headline] == want
    if key == 'holds':
        assert result.rows['holdings'][0]['share'].value == Decimal('9.2')
