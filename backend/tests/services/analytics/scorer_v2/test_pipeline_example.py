from decimal import Decimal
from uuid import UUID

from app.services.analytics.scorer_v2 import pipeline
from app.services.analytics.scorer_v2.universe import SchemeRef
from app.services.explore.score_config import COMPONENT_KEYS
from app.services.fund_page.schemas import plain
from tests.services.metrics.spec_9_4_fixture import ROWS


def test_example_9_4_group_gives_nippon_77_7_rank_2_and_dsp_84_2(sample, monkeypatch):
    # The printed fixture has percentiles, not historical NAVs. Inject at that boundary.
    group, bundle, _ = sample
    group.full = [SchemeRef(UUID(int=i + 1), str(100001 + i), 'DIRECT', 85) for i in range(25)]
    for ref in group.full:
        bundle.nav[ref.scheme_id] = bundle.bench[:]
    by_id = {ref.scheme_id: dict(zip(COMPONENT_KEYS, row.percentiles)) for ref, row in zip(group.full, ROWS)}
    monkeypatch.setattr(pipeline, '_components', lambda raw: by_id)
    rows = pipeline.score_group(*sample)
    assert (plain(rows[0].score, 1), rows[0].band, rows[0].rank) == ('84.2', 'Excellent', 1)
    assert (plain(rows[1].score, 1), rows[1].band, rows[1].rank) == ('77.7', 'Good', 2)
    assert [r.score for r in rows] == [r.exact_corrected for r in ROWS]
