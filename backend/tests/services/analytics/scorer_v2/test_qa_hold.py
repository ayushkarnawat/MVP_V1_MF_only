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


def test_hold_compares_the_two_scores_as_published_to_one_decimal():
    from decimal import Decimal as D
    from app.services.analytics.scorer_v2.qa_hold import decide_status
    # Displayed 50.0 -> 65.1 is a 15.1 move: held, although the unrounded difference (15.02) rounds to 15.0.
    assert decide_status(D('50.04'), D('65.06'))[0] == 'HELD'
    # Displayed 50.1 -> 65.1 is exactly 15.0: published.
    assert decide_status(D('50.14'), D('65.14'))[0] == 'PUBLISHED'
