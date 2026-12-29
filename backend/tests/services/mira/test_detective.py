from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest


@pytest.mark.parametrize('ruled_out,event_before,want', [(0, False, 30), (1, False, 50),
                                                     (2, True, 90), (4, True, 90), (4, False, 90)])
def test_never_100(ruled_out, event_before, want):
    from app.services.mira.detective.confidence import confidence
    guesses = [SimpleNamespace(verdict='x')] * ruled_out + [SimpleNamespace(verdict='ok'), SimpleNamespace(verdict='q')]
    assert confidence(guesses, event_before=event_before) == want


def test_event_after_the_move_is_not_a_cause():
    from app.services.mira.detective.checks import event_precedes_move
    move_on = date(2026, 12, 29)
    for stamp, expected in ((datetime(2026, 12, 28, 12, tzinfo=timezone.utc), True),
                            (datetime(2026, 12, 28, 22, tzinfo=timezone.utc), False),
                            (datetime(2026, 12, 29, 12, tzinfo=timezone.utc), False),
                            (datetime(2026, 12, 30, 12, tzinfo=timezone.utc), False)):
        assert event_precedes_move(SimpleNamespace(starts_at=stamp), move_on) is expected
