from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.lists import StoredRow, _top_selection


def test_bare_elss_series_not_in_elss_top5():
    def row(category, value):
        return StoredRow(
            scheme_id=uuid4(), name="Example ELSS", amc_name="Example AMC",
            category_raw=category, category_key=category, option_kind="growth",
            ret_3y=Decimal(value), is_index_fund=False, eligibility="eligible",
            first_nav_date=date(2020, 1, 1), source_nav_date=date(2026, 12, 15),
            computed_at=datetime(2026, 12, 16, tzinfo=timezone.utc),
        )
    series = [row("ELSS", "30") for _ in range(5)]
    open_ended = row("Equity Scheme - ELSS", "20")
    top, _ = _top_selection([*series, open_ended], "ret_3y", 5)
    assert [item.scheme_id for item in top] == [open_ended.scheme_id]
    assert _top_selection(series, "ret_3y", 5)[0] == []
    assert canonical_category("ELSS") != canonical_category("Equity Scheme - ELSS- Tax Saver Fund")
