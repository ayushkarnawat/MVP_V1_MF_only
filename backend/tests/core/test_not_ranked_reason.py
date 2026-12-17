from dataclasses import replace
from datetime import date
from uuid import UUID

from app.models.reference import ExploreFundMetrics, FundScoreV2
from app.services.analytics.scorer_v2.pipeline import score_group
from tests.services.analytics.scorer_v2.conftest import sample
from tests.services.analytics.scorer_v2.test_held_funds import portfolio, payload
from tests.services.explore.test_score_card import MONTH


def row(db, number):
    return next(item for item in payload(db)['rows'] if item['scheme_id'] == str(UUID(int=number)))


def test_reason_provisional_when_tier_provisional(portfolio):
    result = row(portfolio, 2)
    assert result['rank'] is None
    assert result['not_ranked_reason'] == 'provisional'


def test_reason_small_group_when_group_not_ranked(portfolio):
    portfolio.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id.in_([UUID(int=6), UUID(int=7)])).delete()
    result = row(portfolio, 1)
    assert result['rank'] is None
    assert result['not_ranked_reason'] == 'small_group'


def test_reason_null_when_rank_present(portfolio, sample):
    group, bundle, as_of = sample
    original = group.full[-1]
    for number in range(11, 24):
        identity = UUID(int=number)
        group.full.append(replace(original, scheme_id=identity, amfi_code=str(100000 + number)))
        bundle.nav[identity] = bundle.nav[original.scheme_id][:]
        bundle.pe_fund_3m[identity] = bundle.pe_fund_3m[original.scheme_id]
        bundle.ter[identity] = bundle.ter[original.scheme_id]
    bundle.ter[group.full[0].scheme_id] = None
    scored = score_group(group, bundle, as_of)[0]
    assert scored.tier == 'FULL' and scored.score is not None
    assert 'DATA_INCOMPLETE:ter' in scored.flags
    assert scored.rank is not None
    assert scored.peer_count == 23
    result = row(portfolio, 1)
    assert result['rank'] == 3
    assert result['not_ranked_reason'] is None


def test_reason_data_gap_when_published_rank_missing(portfolio):
    portfolio.get(FundScoreV2, (UUID(int=1), MONTH)).rank = None
    result = row(portfolio, 1)
    assert result['rank'] is None
    assert result['not_ranked_reason'] == 'data_gap'


def test_reason_data_gap_when_live_nav_date_lags_pool(portfolio):
    portfolio.get(ExploreFundMetrics, UUID(int=1)).nav_date = date(2026, 12, 3)
    assert portfolio.get(FundScoreV2, (UUID(int=1), MONTH)).rank == 3
    result = row(portfolio, 1)
    assert result['score'] is not None and result['rank'] is None
    assert result['not_ranked_reason'] == 'data_gap'
