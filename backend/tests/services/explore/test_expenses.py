import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics, Scheme, SchemeTer

SID, RID, DI, UID = (UUID(int=n) for n in (91, 92, 93, 1))
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
GOLDEN = Path(__file__).parents[2] / "golden/explore/expenses.json"


@pytest.fixture
def fund(db_session):
    for sid, plan, option in ((SID, "direct", "growth"), (RID, "regular", "growth"), (DI, "direct", "idcw_payout")):
        db_session.add(Scheme(id=sid, name="Meadow Flexi Cap " + plan + " " + option,
                              amc_name="Meadow", sebi_category="Flexi Cap Fund",
                              plan_type=SchemePlanType(plan), family_key="meadow-flexi", option_kind=option))
    for n in range(101, 110):
        db_session.add(Scheme(id=UUID(int=n), name=f"Invented Fund {n}", amc_name="Meadow",
                              sebi_category="Flexi Cap Fund"))
    db_session.flush()
    for sid, values in ((SID, ("0.70", "0.68", "0.65", "0.63")), (RID, ("1.60", "1.58", "1.55", "1.54"))):
        for month, value in enumerate(values, 8):
            db_session.add(SchemeTer(scheme_id=sid, reference_period=date(2026, month, 1), ter_value=Decimal(value)))
    db_session.add(SchemeTer(scheme_id=SID, reference_period=date(2026, 12, 1), ter_value=None))
    for n, value in zip((101, 102, 91, 103, 104, 105, 93, 106, 107, 108),
                        ("0.55", "0.60", "0.63", "0.70", "0.78", "0.90", "9", "8", "7", "6")):
        db_session.add(ExploreFundMetrics(
            scheme_id=UUID(int=n), name=f"Invented Fund {n}", amc_name="Meadow", category_key="flexi_cap",
            plan_type="regular" if n == 108 else "direct", option_kind="idcw_payout" if n == 93 else "growth",
            is_live=n != 107, is_index_fund=n == 106, eligibility="ok", ter=Decimal(value),
            ter_gap_bps=Decimal("-3.50") if n == 91 else None, computed_at=NOW, formula_version="explore-v1"))
    db_session.flush()
    return db_session


def payload(db, sid=SID):
    from app.services.explore.expenses import expense_history
    return expense_history(db, sid, now=NOW).model_dump(mode="json")


def test_direct_and_regular_series(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text())


def test_category_median_present(fund):
    assert payload(fund)["category"] == {
        "plan": "direct", "pool_size": 6, "median": "0.6650", "gap_bps": "-3.50", "reason": None}


@pytest.mark.parametrize("ter,expected", [("0.50", "5118268"), ("1.00", "4784589"),
    ("0.63", "5029482"), ("0.665", "5005825"), ("1.54", "4447087")])
def test_long_run_effect_decimal(fund, ter, expected):
    # TER storage has two places, so test the precise category median for 0.665.
    if ter == "0.665":
        line = payload(fund)["long_run"]["lines"][1]
    else:
        fund.get(SchemeTer, (SID, date(2026, 11, 1))).ter_value = Decimal(ter)
        fund.flush()
        line = payload(fund)["long_run"]["lines"][0]
    assert line["end_value"] == expected
    assert isinstance(line["end_value"], str) and isinstance(line["ter"], str)
    long_run = payload(fund)["long_run"]
    assert long_run["principal"] == "1000000" and long_run["gross_return_pct"] == "12" and long_run["years"] == 15


def test_history_starts_aug_2026_label(fund):
    result = payload(fund)
    assert result["history_from"] == "2026-08-01" and result["history_months"] == 4


def test_latest_equals_fund_page_tile(fund):
    from app.services.fund_page.summary import _latest_ter_for_scheme
    from app.services.fund_page.schemas import plain
    assert payload(fund)["direct"]["latest"] == plain(_latest_ter_for_scheme(fund, SID)[0], 2)
    assert payload(fund, DI)["direct"] == payload(fund)["direct"]
    assert payload(fund, DI)["category"] == payload(fund)["category"]


def test_null_ter_marker_never_shown(fund):
    result = payload(fund)["direct"]
    assert result["latest_month"] == "2026-11-01"
    assert len(result["series"]) == 4 and all(row["ter"] is not None for row in result["series"])


def test_change_12m_with_thirteen_months(fund):
    for month in range(9):
        year, m = divmod(2025 * 12 + 10 + month, 12)
        fund.add(SchemeTer(scheme_id=SID, reference_period=date(year, m + 1, 1), ter_value=Decimal("0.72")))
    fund.flush()
    assert payload(fund)["change_12m"] == {"value": "-0.09", "reason": None}
    fund.query(SchemeTer).filter(SchemeTer.reference_period == date(2025, 11, 1)).delete()
    assert payload(fund)["change_12m"] == {"value": None, "reason": "history_under_12_months"}


def test_median_pool_excludes_idcw_index_and_not_live(fund):
    assert payload(fund)["category"]["pool_size"] == 6
    assert payload(fund)["category"]["median"] == "0.6650"
    fund.get(ExploreFundMetrics, UUID(int=105)).eligibility = "excluded"
    fund.flush()
    assert payload(fund)["category"]["pool_size"] == 5


def test_pool_under_minimum_hides_median(fund):
    fund.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id == UUID(int=105)).delete()
    assert payload(fund)["category"] == {
        "plan": "direct", "pool_size": 5, "median": None, "gap_bps": None, "reason": "pool_under_minimum"}
    assert len(payload(fund)["long_run"]["lines"]) == 2


def test_metrics_not_ready_reason(fund):
    fund.query(ExploreFundMetrics).delete()
    assert payload(fund)["category"] == {
        "plan": "direct", "pool_size": 0, "median": None, "gap_bps": None, "reason": "metrics_not_ready"}


def test_gap_matches_stored_ter_gap_bps(fund):
    assert payload(fund)["category"]["gap_bps"] == "-3.50"
    own = fund.get(ExploreFundMetrics, SID)
    own.ter_gap_bps = Decimal("-4.25")
    fund.flush()
    assert payload(fund)["category"]["gap_bps"] == "-4.25"
    own.ter_gap_bps = None
    fund.flush()
    assert payload(fund)["category"]["gap_bps"] == "-3.50"


def test_one_plan_missing_is_null_not_zero(fund):
    fund.query(SchemeTer).filter(SchemeTer.scheme_id == RID).delete()
    result = payload(fund)
    assert result["regular"] is None
    assert [line["key"] for line in result["long_run"]["lines"]] == ["this_fund", "category_median"]
    assert payload(fund, RID)["long_run"] is None
    assert payload(fund, RID)["long_run_reason"] == "plan_or_ter_unknown"


def test_no_ter_history_unavailable(fund):
    fund.query(SchemeTer).filter(SchemeTer.ter_value.isnot(None)).delete()
    assert payload(fund) == {"status": "unavailable", "reason": "no_ter_history"}


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        payload(db_session)
    assert error.value.status_code == 404 and error.value.detail == "Scheme not found."


def test_no_float_and_no_write(fund, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Expenses must not write")
    def check(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
    monkeypatch.setattr(fund, "commit", forbidden)
    monkeypatch.setattr(fund, "flush", forbidden)
    check(payload(fund))
    assert not fund.new and not fund.dirty and not fund.deleted


def test_family_fallback_most_rows_then_smallest_id(fund):
    fund.query(SchemeTer).filter(SchemeTer.scheme_id == SID).delete()
    for n in (110, 111):
        fund.add(Scheme(id=UUID(int=n), name=f"Meadow IDCW {n}", amc_name="Meadow",
                       sebi_category="Flexi Cap Fund", family_key="meadow-flexi",
                       plan_type=SchemePlanType.DIRECT, option_kind="idcw_reinvest"))
    fund.flush()
    for n, months in ((93, (10,)), (110, (9, 10)), (111, (9, 10))):
        for month in months:
            fund.add(SchemeTer(scheme_id=UUID(int=n), reference_period=date(2026, month, 1), ter_value=Decimal("0.80")))
    fund.flush()
    assert payload(fund)["direct"]["scheme_id"] == str(UUID(int=110))


def test_own_plan_precedes_growth_and_regular_uses_own_category(fund):
    fund.add(SchemeTer(scheme_id=DI, reference_period=date(2026, 11, 1), ter_value=Decimal("0.80")))
    fund.flush()
    assert payload(fund, DI)["direct"]["scheme_id"] == str(DI)
    regular = payload(fund, RID)
    assert regular["plan"] == "regular" and regular["category"]["reason"] == "metrics_not_ready"
    assert regular["long_run"]["lines"][-1]["plan"] == "direct"
