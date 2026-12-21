from datetime import date
from decimal import Decimal

from app.models.reference import ExploreFundMetrics, FundScoreV2, Scheme
from app.services.explore import report_card as card_module
from app.services.explore.overview import overview
from app.services.explore.score_math import rank_scores
from tests.services.explore.test_score_card import (
    fund as score_fund, record, payload as score_payload, SID as SCORE_SID, MONTH,
)
from tests.services.explore.test_risk_section import (
    fund as risk_fund, SID as RISK_SID, CATEGORY, payload as risk_payload,
    metrics as risk_metrics, NOW as RISK_NOW, UID,
)
from tests.services.explore.test_report_card import fund as card_fund


def test_previous_skips_other_methodology(score_fund):
    record(score_fund, SCORE_SID, as_of=date(2026, 11, 15), score=Decimal("50"),
           methodology_version="1.9")
    result = score_payload(score_fund)
    assert result["previous"]["as_of"] == "2026-10-31"
    assert result["change"] == "1.2"


def test_previous_null_when_only_other_methodology(score_fund):
    score_fund.get(FundScoreV2, (SCORE_SID, date(2026, 10, 31))).methodology_version = "1.9"
    score_fund.flush()
    result = score_payload(score_fund)
    assert result["previous"] is None
    assert result["change"] is None


def test_rank_scores_none_is_unranked():
    assert rank_scores({"a": None, "b": Decimal("80"), "c": Decimal("90")}) == {
        "c": 1, "b": 2, "a": None}


def test_rank_scores_single_none_never_first():
    assert rank_scores({"a": None}) == {"a": None}


def test_rank_scores_all_none():
    assert rank_scores({"a": None, "b": None}) == {"a": None, "b": None}


def test_rank_scores_none_does_not_shift_ties():
    assert rank_scores({"a": Decimal("80"), "b": None, "c": Decimal("80"), "d": Decimal("70")}) == {
        "a": 1, "c": 1, "d": 3, "b": None}


def test_overview_resolves_once(card_fund, monkeypatch):
    calls = {"subject": 0, "pool": 0}
    original_subject, original_pool = card_module.resolve_subject, card_module.pool_for

    def subject(*args):
        calls["subject"] += 1
        return original_subject(*args)

    def pool(*args):
        calls["pool"] += 1
        return original_pool(*args)

    monkeypatch.setattr(card_module, "resolve_subject", subject)
    monkeypatch.setattr(card_module, "pool_for", pool)
    overview(card_fund, UID, RISK_SID, now=RISK_NOW)
    assert calls == {"subject": 1, "pool": 1}


def test_overview_sections_equal_standalone(card_fund):
    result = overview(card_fund, UID, RISK_SID, now=RISK_NOW).model_dump(mode="json")
    assert result["report_card"] == card_module.report_card(
        card_fund, RISK_SID, now=RISK_NOW).model_dump(mode="json")
    assert result["numbers_with_context"] == card_module.numbers_with_context(
        card_fund, RISK_SID, now=RISK_NOW).model_dump(mode="json")


def test_overview_unresolved_both_unavailable(card_fund, monkeypatch):
    card_fund.query(ExploreFundMetrics).delete()
    calls = []
    original = card_module.resolve_subject

    def subject(*args):
        calls.append(args[1])
        return original(*args)

    monkeypatch.setattr(card_module, "resolve_subject", subject)
    result = overview(card_fund, UID, RISK_SID, now=RISK_NOW)
    assert result.report_card == result.numbers_with_context == card_module.Unavailable()
    assert calls == [RISK_SID]


def test_null_benchmark_key_is_no_category_benchmark_even_if_page_category_maps(risk_fund):
    risk_fund.get(ExploreFundMetrics, RISK_SID).benchmark_key = None
    assert risk_fund.get(Scheme, RISK_SID).sebi_category == CATEGORY
    risk_fund.flush()
    result = risk_payload(risk_fund)
    assert result["benchmark"] == {"key": None, "reason": "no_category_benchmark"}
    items = risk_metrics(risk_fund)
    for key in ("down_capture", "alpha", "up_capture", "information_ratio", "r_squared"):
        assert items[key]["value"] is None
        assert items[key]["reason"] == "no_category_benchmark"
    assert items["sortino"]["value"] == "3.9826"
    assert result["valuation"]["benchmark"] == {
        "key": None, "pe": None, "month": None, "reason": "no_index_pe"}
