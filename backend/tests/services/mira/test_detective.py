from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from decimal import Decimal


@pytest.mark.parametrize('ruled_out,event_before,want', [(0, False, 30), (1, False, 50),
                                                     (2, True, 90), (4, True, 90), (4, False, 90)])
def test_never_100(ruled_out, event_before, want):
    from app.services.mira.detective.confidence import confidence
    keys = ['guess.fund', 'guess.market', 'guess.sector', 'guess.sector']
    guesses = [SimpleNamespace(text=k, verdict='x') for k in keys[:ruled_out]] + [SimpleNamespace(text='guess.sector', verdict='ok'), SimpleNamespace(text='guess.money', verdict='q')]
    assert confidence(guesses, event_before=event_before) == want


def test_event_after_the_move_is_not_a_cause():
    from app.services.mira.detective.checks import event_precedes_move
    move_on = date(2026, 12, 29)
    for stamp, expected in ((datetime(2026, 12, 28, 12, tzinfo=timezone.utc), True),
                            (datetime(2026, 12, 28, 22, tzinfo=timezone.utc), True),
                            (datetime(2026, 12, 29, 12, tzinfo=timezone.utc), False),
                            (datetime(2026, 12, 30, 12, tzinfo=timezone.utc), False)):
        assert event_precedes_move(SimpleNamespace(starts_at=stamp), move_on) is expected


@pytest.mark.parametrize('similar,want', [('-3.49', 'x'), ('-3.5', 'x'), ('-2.5', 'ok')])
def test_fund_gap_limit(similar, want):
    from app.services.mira.detective.checks import fund_verdict
    assert fund_verdict(Decimal('-3'), Decimal(similar)) == want


@pytest.mark.parametrize('market,want', [('-0.99', 'x'), ('-1', 'ok'), ('1', 'x')])
def test_market_fraction_limit(market, want):
    from app.services.mira.detective.checks import market_verdict
    assert market_verdict(Decimal('-3'), Decimal(market)) == want


@pytest.mark.parametrize('moved,weight,want', [('-1.49', '20', 'x'), ('-1.5', '20', 'ok'),
                                            ('-2', '19.99', 'x'), ('2', '20', 'x'), (None, '20', 'q')])
def test_sector_move_and_weight_limits(moved, weight, want):
    from app.services.mira.detective.checks import sector_verdict
    assert sector_verdict(Decimal('-3'), Decimal(moved) if moved else None, Decimal(weight)) == want


def test_foreign_previous_night_precedes_indian_price():
    from app.services.mira.detective.checks import event_precedes_move
    for hour, want in ((2, True), (5, False)):
        item = SimpleNamespace(starts_at=datetime(2026, 12, 29, hour, tzinfo=timezone.utc),
                               main_tags=({'foreign': True},))
        assert event_precedes_move(item, date(2026, 12, 29)) is want
