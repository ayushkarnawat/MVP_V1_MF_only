from decimal import Decimal

import pytest

from app.services.analytics.scorer_v2.qa_hold import decide_status


@pytest.mark.parametrize('previous,new,status,reason', [
    (None, '80', 'PUBLISHED', None),
    ('60', '75', 'PUBLISHED', None),
    ('60', '45', 'PUBLISHED', None),
    ('60', '75.1', 'HELD', 'moved +15.1 points'),
    ('60', '44.9', 'HELD', 'moved -15.1 points'),
    ('60', None, 'HELD', 'data_gap'),
])
def test_decide_status(previous, new, status, reason):
    assert decide_status(Decimal(previous) if previous else None, Decimal(new) if new else None) == (status, reason)
