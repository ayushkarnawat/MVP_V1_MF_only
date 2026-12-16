from app.models.reference import FundScoreV2
from app.services.admin.scorer_v2_admin import held_scores
from tests.services.admin.test_scorer_v2_admin import MONTH, NOW, SID, db


def test_pe_missing_month(db):
    row = db.get(FundScoreV2, (SID, MONTH))
    row.held_reason = "pe_missing_month:2026-10"
    db.flush()
    assert held_scores(db, NOW.date()).rows[0].incomplete_reason == "pe_missing_month:2026-10"


def test_equity_coverage_below_60(db):
    row = db.get(FundScoreV2, (SID, MONTH))
    row.held_reason = "data_gap"
    row.flags = ["EQUITY_COVERAGE_BELOW_60", "DATA_INCOMPLETE:pe"]
    db.flush()
    assert held_scores(db, NOW.date()).rows[0].incomplete_reason == "equity_coverage_below_60"


def test_ter_missing(db):
    row = db.get(FundScoreV2, (SID, MONTH))
    row.flags = ["DATA_INCOMPLETE:ter"]
    db.flush()
    assert held_scores(db, NOW.date()).rows[0].incomplete_reason == "ter_missing"


def test_no_specific_condition(db):
    row = db.get(FundScoreV2, (SID, MONTH))
    row.held_reason = "data_gap"
    row.flags = ["DATA_INCOMPLETE:pe"]
    db.flush()
    assert held_scores(db, NOW.date()).rows[0].incomplete_reason is None
