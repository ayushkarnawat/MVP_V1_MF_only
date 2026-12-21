from datetime import date

import pytest

from app.services.fund_page.composition import build_composition
from app.services.fund_page.schemas import CompositionResponse
from tests.services.fund_page.test_debt_composition import db, scheme, metric


def test_profile_metrics_survive_missing_file(db):
    fund = scheme(db)
    metric(db, fund, "portfolio_ytm", "file_footer", "6", date(2026, 10, 31))
    metric(db, fund, "portfolio_ytm", "file_footer", "9", date(2026, 11, 30))
    result = build_composition(db, fund, date(2026, 10, 31))
    assert result.debt_profile is not None
    body = result.model_dump(mode="json")
    assert body["debt_profile"]["ytm"] == "6.0000"
    assert body["debt_profile"]["as_of"]["ytm"] == "2026-10-31"
    assert result.holdings_as_of is None and not result.top10 and not result.bond_top10
    assert [note.card for note in result.state_notes if note.reason == "no_file_for_type"] == ["holdings"]


@pytest.mark.parametrize("change", [
    {"kind": "equity"}, {"kind": "hybrid"}, {"stock_count": 1}, {"state_notes": []},
])
def test_missing_file_validator_keeps_other_rules(db, change):
    result = build_composition(db, scheme(db), date(2026, 10, 31))
    with pytest.raises(ValueError):
        CompositionResponse.model_validate(result.model_dump() | change)
