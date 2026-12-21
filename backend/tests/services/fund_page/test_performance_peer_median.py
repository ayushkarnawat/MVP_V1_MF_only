import asyncio
import json
from datetime import timedelta

import pytest

from app.models.app_settings import AppSetting
from app.services.fund_page.performance import period_series
from tests.services.analytics.test_peer_median import CORPORATE, START, fund
from tests.services.fund_page.factories import make_session

END = START + timedelta(days=2)


def response(db, count, *, category=CORPORATE):
    schemes = [fund(db, str(i), ["100", "102", "104.04"], category=category) for i in range(count)]
    return asyncio.run(period_series(db, schemes[0], "1M", END))


def test_debt_response_has_peer_median_with_label_count_and_state():
    with make_session() as db:
        result = response(db, 10)
        peer = result.peer_median
        assert peer.label == "Peer median · Corporate Bond, Direct, 10 funds"
        assert (peer.fund_count, peer.state, peer.hidden_reason) == (10, "ok", None)
        assert [(p.date, p.pct) for p in peer.points] == [
            (START, "0.0000"), (START+timedelta(days=1), "2.0000"), (END, "4.0400")]
        assert result.benchmark is None
        assert result.period_returns.fund == "4.0400"


@pytest.mark.parametrize("count", [6, 9])
def test_small_group_flag_for_six_to_nine(count):
    with make_session() as db:
        peer = response(db, count).peer_median
        assert (peer.state, peer.fund_count, peer.hidden_reason) == ("small", count, None)
        assert peer.points


def test_equity_response_unchanged():
    with make_session() as db:
        result = response(db, 1, category="Equity Scheme - Flexi Cap Fund")
        assert result.peer_median is None
        assert [p.pct for p in result.fund] == ["0.0000", "2.0000", "4.0400"]
        assert result.period_returns.fund == "4.0400"


def test_hidden_reason_below_minimum():
    with make_session() as db:
        peer = response(db, 5).peer_median
        assert peer is not None
        assert (peer.state, peer.fund_count, peer.points, peer.hidden_reason) == (
            "hidden", 5, [], "below_minimum")
        assert peer.label == "Peer median · Corporate Bond, Direct, 5 funds"


def test_dated_minimum_is_read_as_of_requested_day():
    with make_session() as db:
        db.add(AppSetting(key="debt.peer_min_funds", value=7,
                          effective_from=START, approved_by="reviewer"))
        db.add(AppSetting(key="debt.peer_min_funds", value=1,
                          effective_from=END+timedelta(days=1), approved_by="reviewer"))
        db.flush()
        assert response(db, 6).peer_median.state == "hidden"


def test_approved_override_enables_debt_peer_response_as_of_requested_day():
    with make_session() as db:
        scheme = fund(db, "override", ["100", "102", "104.04"], category="Equity Scheme - Flexi Cap Fund")
        db.add(AppSetting(key=f"classifier.override.{scheme.id}", effective_from=END,
                          approved_by="reviewer", value=json.dumps({
                              "asset_class": "debt", "debt_type": "medium_long",
                              "tax_class": "specified", "reason": "Reviewed",
                          })))
        db.flush()
        result = asyncio.run(period_series(db, scheme, "1M", END))
        assert result.peer_median is not None
        assert result.peer_median.fund_count == 1
        assert asyncio.run(period_series(db, scheme, "1M", END-timedelta(days=1))).peer_median is None
