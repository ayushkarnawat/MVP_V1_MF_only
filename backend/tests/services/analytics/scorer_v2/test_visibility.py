from datetime import date

from app.services.analytics.scorer_v2.visibility import score_visible
from app.models.reference import FundScoreV2
from tests.services.explore.test_score_card import MONTH, NOW, record, scheme, setting


def test_hidden_until_flag_on_and_a_published_month_exists(db_session):
    db = db_session
    s = scheme(db, 700)
    record(db, s.id)
    assert not score_visible(db, NOW.date())
    setting(db, "explore.score_visible", True)
    assert score_visible(db, NOW.date())
    setting(db, "explore.score_visible", False)
    assert not score_visible(db, NOW.date())


def test_flag_on_but_no_published_month_is_hidden(db_session):
    db = db_session
    setting(db, "explore.score_visible", True)
    assert not score_visible(db, NOW.date())
    s = scheme(db, 700)
    record(db, s.id, status="DRAFT")
    record(db, s.id, as_of=date(2026, 10, 31), status="HELD")
    record(db, s.id, as_of=date(2027, 1, 31))
    assert not score_visible(db, NOW.date())
    db.get(FundScoreV2, (s.id, MONTH)).status = "PUBLISHED"
    db.flush()
    assert score_visible(db, NOW.date())


def test_explore_lists_hide_scores_and_sort_before_publication(db_session):
    import pytest
    from fastapi import HTTPException
    from app.services.explore import lists, screener
    from tests.services.explore.test_x2_list_gaps import add, NOW as LIST_NOW, USER
    db = db_session
    add(db, 1, flags=["provisional"])
    setting(db, "explore.score_visible", True)
    row = lists.category_funds(db, USER, "flexi_cap", now=LIST_NOW).rows[0]
    assert row.score is None and "provisional" not in row.data_flags
    for read in (
        lambda: lists.category_funds(db, USER, "flexi_cap", now=LIST_NOW, sort="score"),
        lambda: screener.screen(db, USER, screener.ScreenFilters(sort="score"), now=LIST_NOW),
    ):
        with pytest.raises(HTTPException) as error:
            read()
        assert error.value.status_code == 422
