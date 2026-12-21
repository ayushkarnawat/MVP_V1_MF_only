from copy import deepcopy
from datetime import date, datetime, timezone
from decimal import Decimal as D
from uuid import UUID

import pytest
from sqlalchemy import event, select

from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2
from app.services.analytics.scorer_v2 import pipeline, persist
from app.services.analytics.scorer_v2.qa_hold import decide_status
from app.services.explore.score_math import rank_scores
from tests.services.analytics.scorer_v2.test_persist import db, previous, result, stored, MONTH, BEFORE
from tests.services.analytics.scorer_v2.test_pipeline_provisional import add_provisional


def test_01_peer_rule_rechecked_after_two_nav_gaps(sample):
    group, bundle, _ = sample
    group.full = group.full[:7]
    group.flag = 'small_peer_group'
    for ref in group.full[-2:]:
        bundle.nav[ref.scheme_id][-2] = None
    rows = pipeline.score_group(*sample)
    assert len(rows) == 7
    assert all(r.score is None and r.rank is None and r.not_scored_reason == 'small_group' for r in rows)


def test_01_gap_check_recomputes_low_confidence(sample):
    group, bundle, _ = sample
    bundle.nav[group.full[-1].scheme_id][-2] = None
    rows = pipeline.score_group(*sample)
    scored = [r for r in rows if r.score is not None]
    assert scored and all(r.peer_count == 9 and 'LOW_CONFIDENCE' in r.flags for r in scored)


def test_01_recheck_preserves_configured_minimum(sample):
    sample[0].peer_minimum = 8
    sample[0].full = sample[0].full[:7]
    assert all(r.score is None for r in pipeline.score_group(*sample))


def test_02_not_ranked_reason_survives(sample):
    group, _, _ = sample
    group.full = group.full[:5]
    group.flag = 'not_ranked'
    rows = pipeline.score_group(*sample)
    assert len(rows) == 5 and all(r.not_scored_reason == 'small_group' for r in rows)


@pytest.mark.parametrize('reason,change', [('small_group', None), ('deactivated', 'active'),
                                       ('out_of_scope', 'category'), ('plan_unknown', 'plan')])
def test_02_non_gap_unscored_never_gets_held_row(db, reason, change):
    previous(db)
    scheme = db.get(persist.Scheme, UUID(int=1))
    if change == 'active':
        scheme.is_active = False
    elif change == 'category':
        scheme.sebi_category = 'Hybrid Scheme - Aggressive Hybrid Fund'
    elif change == 'plan':
        scheme.plan_type = None
    db.flush()
    summary = persist.write_month(db, MONTH, [result(None, not_scored_reason=reason)])
    assert stored(db) is None and summary.held == 0
    assert summary.not_scored == {reason: 1}


def test_02_benchmark_alert_does_not_convert_small_group_to_gap_hold(db):
    previous(db)
    row = result(None, not_scored_reason='small_group')
    row.benchmark_gaps = [('Equity Scheme - Large Cap Fund', MONTH)]
    persist.write_month(db, MONTH, [row])
    assert stored(db) is None


def test_03_provisional_uses_own_risk_free_mean(sample, monkeypatch):
    ref = add_provisional(sample)
    bundle = sample[1]
    bundle.rf_annual_provisional = D('.12')
    rates = []
    original = pipeline.library.sortino
    def sortino(returns, rf):
        rates.append(rf[0])
        return original(returns, rf)
    monkeypatch.setattr(pipeline.library, 'sortino', sortino)
    pipeline.score_group(*sample)
    assert set(rates[:10]) == {D('.06')}
    assert set(rates[10:]) == {D('.12')}


def test_03_sortino_order_flips_between_window_rates(sample):
    from dataclasses import replace
    group, bundle, _ = sample
    first = add_provisional(sample)
    second = replace(first, scheme_id=UUID(int=98), amfi_code='100098')
    group.provisional.append(second)
    for ref, changes in ((first, (D('-.03'), D('.04'))), (second, (D('-.001'), D('.009')))):
        prices = [D(100)]
        for i in range(36):
            prices.append(prices[-1] * (1 + changes[i % 2]))
        bundle.nav[ref.scheme_id] = [None] * 48 + prices
        bundle.ter[ref.scheme_id] = D(1)
        bundle.pe_fund_3m[ref.scheme_id] = D(20)
    bundle.rf_annual_provisional = D('.02')
    low = {r.scheme_id: r for r in pipeline.score_group(*sample)}
    bundle.rf_annual_provisional = D('.12')
    high = {r.scheme_id: r for r in pipeline.score_group(*sample)}
    assert low[first.scheme_id].raw['sortino'] < low[second.scheme_id].raw['sortino']
    assert high[first.scheme_id].raw['sortino'] > high[second.scheme_id].raw['sortino']


@pytest.mark.parametrize('change,reason', [('active', 'out_of_scope'), ('category', 'out_of_scope'),
                                       ('plan', 'plan_unknown'), ('peers', 'small_group')])
def test_02_reader_hides_previous_score_for_ineligible_fund(db_session, change, reason):
    from app.models.reference import Scheme, ExploreFundMetrics
    from tests.services.explore.test_score_card import NOW, current_metrics, payload, record, scheme, setting
    setting(db_session, 'explore.score_visible', True)
    candidates = [scheme(db_session, i) for i in range(1, 7)]
    for candidate in candidates:
        current_metrics(db_session, candidate)
    record(db_session, candidates[0].id)
    if change == 'active':
        candidates[0].is_active = False
    elif change == 'category':
        candidates[0].sebi_category = 'Hybrid Scheme - Aggressive Hybrid Fund'
    elif change == 'plan':
        candidates[0].plan_type = None
    else:
        db_session.get(ExploreFundMetrics, candidates[-1].id).is_live = False
    db_session.flush()
    card = payload(db_session, candidates[0].id)
    assert card['state'] == 'not_scored' and card['reason'] == reason
    assert card['score'] is None and card['rank'] is None


def test_04_old_full_history_gap_never_becomes_provisional(sample):
    ref = sample[0].full[-1]
    sample[1].nav[ref.scheme_id][10] = None
    row = next(r for r in pipeline.score_group(*sample) if r.scheme_id == ref.scheme_id)
    assert row.score is None and row.tier == 'FULL'


def test_05_ranks_use_full_precision_scores():
    # QA fixes C1-5 (16 Dec 2026): ranks use the full-precision score, so 72.41 and 72.38 are different ranks.
    assert rank_scores({'a': D('72.41'), 'b': D('72.38'), 'c': D('70')}) == {'a': 1, 'b': 2, 'c': 3}
    assert rank_scores({'a': D('72.41'), 'b': D('72.41'), 'c': D('70')}) == {'a': 1, 'b': 1, 'c': 3}


@pytest.mark.parametrize('new,status', [('75.04', 'PUBLISHED'), ('75.05', 'HELD'), ('44.96', 'PUBLISHED')])
def test_05_hold_uses_half_up_displayed_move(new, status):
    assert decide_status(D('60'), D(new))[0] == status


def test_06_gap_has_gap_reason(sample):
    ref = sample[0].full[-1]
    sample[1].nav[ref.scheme_id][-2] = None
    row = next(r for r in pipeline.score_group(*sample) if r.scheme_id == ref.scheme_id)
    assert row.not_scored_reason == 'data_gap'


def test_07_missing_risk_free_aborts_before_metrics(sample, monkeypatch):
    sample[1].rf_annual = None
    monkeypatch.setattr(pipeline, '_run', lambda *a: pytest.fail('metrics ran without risk-free input'))
    with pytest.raises(ValueError, match='risk.free'):
        pipeline.score_group(*sample)


def test_07_missing_provisional_rate_never_uses_full_rate(sample, monkeypatch):
    add_provisional(sample)
    sample[1].rf_annual_provisional = None
    monkeypatch.setattr(pipeline, '_run', lambda *a: pytest.fail('metrics ran without provisional rate'))
    with pytest.raises(ValueError, match='risk.free'):
        pipeline.score_group(*sample)


def test_08_unknown_plan_counted_once(db):
    row = result(None, not_scored_reason='not_scored.plan_unknown')
    summary = persist.write_month(db, MONTH, [row, deepcopy(row)])
    assert summary.not_scored == {'not_scored.plan_unknown': 1}


def test_09_benchmark_gap_reaches_write_summary(sample, db):
    group, bundle, _ = sample
    bundle.bench[-2] = None
    rows = pipeline.score_group(*sample)
    summary = persist.write_month(db, MONTH, rows, dry_run=True)
    assert (group.category_key, bundle.month_ends[-2]) in summary.gaps


def test_10_previous_query_groups_latest_published_row(db):
    previous(db)
    persist.write_month(db, date(2026, 9, 30), [result('58')])
    db.commit()
    queries = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith('SELECT') and 'fund_score_v2' in statement:
            queries.append(statement)
    event.listen(db.bind, 'before_cursor_execute', capture)
    try:
        persist.write_month(db, MONTH, [result('75')])
    finally:
        event.remove(db.bind, 'before_cursor_execute', capture)
    assert any('GROUP BY' in query and 'max(' in query.lower() for query in queries)


@pytest.mark.parametrize('computed', [True, False])
def test_10_stale_held_replaced_or_deleted(db, computed):
    previous(db)
    persist.write_month(db, MONTH, [result('80')])
    assert stored(db).status == 'HELD'
    rows = [result('70')] if computed else [result(None, not_scored_reason='small_group')]
    summary = persist.write_month(db, MONTH, rows)
    if computed:
        assert stored(db).status == 'PUBLISHED' and stored(db).score == 70
    else:
        assert stored(db) is None and summary.held == 0
