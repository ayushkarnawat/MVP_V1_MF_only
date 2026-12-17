import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.models.enums import ImportStatus, PlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.analytics.scorer_v2.held_funds import ScopeRef, held_fund_scores
from tests.services.explore.test_score_card import NOW, current_metrics, record, scheme, setting

GOLDEN = Path(__file__).resolve().parents[3] / "golden/scorer_v2"
USER = UUID(int=900)
MEMBER = UUID(int=901)
OTHER = UUID(int=902)


@pytest.fixture
def portfolio(db_session):
    db = db_session
    db.add(User(id=USER, phone_number="synthetic-sv2", created_at=NOW))
    db.flush()
    db.add_all([HouseholdMember(id=mid, user_id=USER, name=name, created_at=NOW)
                for mid, name in [(MEMBER, "Asha Example"), (OTHER, "Bela Example")]])
    db.flush()
    db.add(Import(id=UUID(int=903), household_member_id=MEMBER,
                  status=ImportStatus.CONFIRMED, uploaded_at=NOW))
    db.flush()
    for i in range(1, 10):
        s = scheme(db, i, name=f"Example Fund {i}",
                   sebi_category="Debt Scheme - Liquid Fund" if i > 7 else "Equity Scheme - Large Cap Fund")
        if i <= 7:
            current_metrics(db, s)
            record(db, s.id, score=Decimal(90 - i * 5),
                   tier="PROVISIONAL" if i == 2 else "FULL",
                   peer_count=8 if i == 3 else 25,
                   flags=["DATA_INCOMPLETE:pe"] if i == 4 else [],
                   band="Excellent" if i <= 2 else "Good" if i <= 5 else "Average")
        if i == 1:
            record(db, s.id, as_of=date(2026, 10, 31), score=Decimal("83.849"))
            record(db, s.id, as_of=date(2026, 9, 30), score=Decimal("70"))
        f = Folio(id=UUID(int=100 + i), household_member_id=MEMBER if i < 6 else OTHER,
                  scheme_id=s.id, folio_number=f"SYN-{i}", plan_type=PlanType.REGULAR)
        db.add(f)
        db.flush()
        db.add(Transaction(id=UUID(int=200+i), folio_id=f.id, import_id=UUID(int=903),
                           type=TransactionType.PURCHASE, date=date(2026, 10, 1),
                           units=Decimal("10"), amount=Decimal("100"), nav=Decimal("10")))
    db.flush()
    setting(db, "explore.score_visible", True)
    setting(db, "explore.rank_visible.fund_page", True)
    return db


def payload(db, member_id=None):
    return held_fund_scores(db, ScopeRef(USER, member_id), NOW.date()).model_dump(mode="json")


def test_fund_scores_counts_7_of_9_with_2_not_scored(portfolio):
    result = payload(portfolio)
    assert result["counts"] == dict(scored=7, total=9, not_scored=2)
    assert {r["state"] for r in result["rows"]} == {
        "ready", "provisional", "small_peer_group", "data_incomplete", "not_scored"}
    assert all(r["text_key"] == "not_scored.out_of_scope" for r in result["rows"][-2:])
    GOLDEN.mkdir(parents=True, exist_ok=True)
    (GOLDEN / "fund_scores.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    setting(portfolio, "explore.score_visible", False)
    hidden = payload(portfolio)
    assert hidden == dict(status="unavailable", reason="score_off")
    (GOLDEN / "fund_scores_hidden.json").write_text(json.dumps(hidden, indent=2) + "\n", encoding="utf-8", newline="\n")


def test_fund_scores_sorted_by_score_desc_unscored_last(portfolio):
    from app.models.reference import FundScoreV2
    from tests.services.explore.test_score_card import MONTH
    portfolio.get(FundScoreV2, (UUID(int=2), MONTH)).score = Decimal("85")
    portfolio.flush()
    rows = payload(portfolio)["rows"]
    assert [r["fund_name"] for r in rows] == [f"Example Fund {i}" for i in range(1, 10)]


def test_no_portfolio_level_number_in_payload(portfolio):
    result = payload(portfolio)
    assert set(result) == {"status", "counts", "rows"}
    assert set(result["counts"]) == {"scored", "total", "not_scored"}
    assert set(result["rows"][0]) == {"scheme_id", "fund_name", "member", "state", "band", "score",
        "rank", "not_ranked_reason", "peer_count", "change", "flags", "text_key", "idcw_growth_twin"}


def test_idcw_holding_uses_growth_twin_and_flag(portfolio):
    from app.models.reference import Scheme
    s = portfolio.get(Scheme, UUID(int=1))
    s.option_kind, s.family_key = "idcw_payout", "twin"
    twin = scheme(portfolio, 30, family_key="twin")
    record(portfolio, twin.id, score=Decimal("92"))
    portfolio.flush()
    row = payload(portfolio)["rows"][0]
    assert (row["scheme_id"], row["score"], row["idcw_growth_twin"]) == (str(s.id), "92.0", True)


def test_unknown_plan_holding_state_not_scored_plan_unknown(portfolio):
    from app.models.reference import Scheme
    portfolio.get(Scheme, UUID(int=1)).plan_type = None
    portfolio.flush()
    row = next(r for r in payload(portfolio)["rows"] if r["scheme_id"] == str(UUID(int=1)))
    assert (row["state"], row["text_key"], row["score"]) == ("not_scored", "not_scored.plan_unknown", None)


def test_member_scoping_matches_holdings_view(portfolio):
    assert len(payload(portfolio, MEMBER)["rows"]) == 5
    assert {r["member"] for r in payload(portfolio, MEMBER)["rows"]} == {"Asha Example"}
    assert len(payload(portfolio, OTHER)["rows"]) == 4
    with pytest.raises(HTTPException) as error:
        payload(portfolio, UUID(int=999))
    assert error.value.status_code == 404
    portfolio.add(User(id=UUID(int=960), phone_number="synthetic-outsider", created_at=NOW))
    portfolio.flush()
    portfolio.add(HouseholdMember(id=UUID(int=961), user_id=UUID(int=960), name="Dara Example", created_at=NOW))
    portfolio.flush()
    portfolio.get(Folio, UUID(int=101)).household_member_id = UUID(int=961)
    portfolio.flush()
    assert len(payload(portfolio)["rows"]) == 8
    assert all(r["scheme_id"] != str(UUID(int=1)) for r in payload(portfolio)["rows"])
    with pytest.raises(HTTPException) as error:
        payload(portfolio, UUID(int=961))
    assert error.value.status_code == 404


def test_shared_holding_is_one_fund_with_both_member_names(portfolio):
    folio = Folio(id=UUID(int=970), household_member_id=OTHER, scheme_id=UUID(int=1),
                  folio_number="SYN-shared", plan_type=PlanType.REGULAR)
    portfolio.add(folio)
    portfolio.flush()
    portfolio.add(Transaction(id=UUID(int=971), folio_id=folio.id, import_id=UUID(int=903),
        type=TransactionType.PURCHASE, date=date(2026, 10, 1), units=Decimal("1"),
        amount=Decimal("10"), nav=Decimal("10")))
    portfolio.flush()
    result = payload(portfolio)
    assert result["counts"]["total"] == 9
    assert result["rows"][0]["member"] == "Asha Example, Bela Example"
    assert payload(portfolio, OTHER)["rows"][0]["member"] == "Bela Example"


def test_change_is_signed_one_decimal_or_none(portfolio):
    assert payload(portfolio)["rows"][0]["change"] == "+1.2"
    assert payload(portfolio)["rows"][1]["change"] is None
    from app.models.reference import FundScoreV2
    row = portfolio.get(FundScoreV2, (UUID(int=1), date(2026, 10, 31)))
    row.score = Decimal("86.21")
    portfolio.flush()
    assert payload(portfolio)["rows"][0]["change"] == "-1.2"
    row.score = Decimal("85.001")
    portfolio.flush()
    assert payload(portfolio)["rows"][0]["change"] == "+0.0"


def test_held_uses_last_published_card(portfolio):
    record(portfolio, UUID(int=1), as_of=date(2026, 12, 1), status="HELD", score=Decimal("20"))
    row = payload(portfolio)["rows"][0]
    assert (row["state"], row["score"], row["change"]) == ("held", "85.0", "+1.2")


def test_hidden_before_first_publication_and_empty_scope(portfolio):
    from app.models.reference import FundScoreV2
    portfolio.query(FundScoreV2).delete()
    portfolio.flush()
    assert payload(portfolio) == dict(status="unavailable", reason="score_off")
    record(portfolio, UUID(int=1))
    empty_member = HouseholdMember(id=UUID(int=950), user_id=USER, name="Cora Example", created_at=NOW)
    portfolio.add(empty_member)
    portfolio.flush()
    assert payload(portfolio, empty_member.id) == dict(status="ready", counts=dict(scored=0, total=0, not_scored=0), rows=[])


def test_calls_card_once_per_fund(portfolio, monkeypatch):
    from app.services.analytics.scorer_v2 import held_funds
    original = held_funds.score_card
    calls = []
    def card(db, sid, **kwargs):
        calls.append(sid)
        return original(db, sid, **kwargs)
    monkeypatch.setattr(held_funds, "score_card", card)
    payload(portfolio)
    assert len(calls) == len(set(calls)) == 9
