from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2, Scheme
from app.services.explore.normalise import option_kind
from app.services.explore.score_card import score_card
from app.services.settings import clear_settings_cache


NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
MONTH = date(2026, 11, 30)


@pytest.fixture
def mapping_db(db_session):
    clear_settings_cache()
    db_session.add(AppSetting(key="explore.score_visible", value=True,
                              effective_from=date(2026, 12, 1), approved_by="Example Reviewer"))
    db_session.flush()
    yield db_session
    clear_settings_cache()


def test_unclassified_plan_gives_plan_unknown_state(mapping_db):
    scheme = Scheme(id=UUID(int=1), name="Example Equity Fund - Growth",
                    amc_name="Example AMC", sebi_category="Equity Scheme - Large Cap Fund",
                    plan_type=None, option_kind="growth", family_key="example:equity")
    mapping_db.add(scheme)
    mapping_db.flush()
    # Scores show only once a month is published (SB-10 visibility rule), so publish one for another fund.
    other = Scheme(id=UUID(int=9), name="Other Equity Fund - Growth", amc_name="Example AMC",
                   sebi_category="Equity Scheme - Large Cap Fund", plan_type=SchemePlanType.REGULAR,
                   option_kind="growth", family_key="other:equity")
    mapping_db.add(other)
    mapping_db.flush()
    mapping_db.add(FundScoreV2(scheme_id=other.id, as_of=MONTH, amfi_code="900009", plan_type="REGULAR",
                               sebi_category="Large Cap Fund", tier="FULL", status="PUBLISHED", peer_count=10,
                               score=Decimal("60"), band="Good", methodology_version="2.0", computed_at=NOW))
    mapping_db.flush()

    card = score_card(mapping_db, scheme.id, now=NOW)

    assert card.state == "not_scored"
    assert card.reason == "plan_unknown"
    assert card.text_key == "not_scored.plan_unknown"
    assert card.score is card.band is card.rank is None


def test_idcw_option_resolves_growth_twin(mapping_db, monkeypatch):
    # The card reads the live peer count from explore metrics, which this test does not build; the peer rule is not under test here.
    monkeypatch.setattr("app.services.explore.score_card.peer_flag", lambda *args, **kwargs: "none")
    for plan in (SchemePlanType.DIRECT, SchemePlanType.REGULAR):
        for option in ("Growth", "IDCW Payout", "IDCW Reinvestment"):
            name = f"Example Equity Fund - {plan.value.title()} Plan - {option}"
            scheme = Scheme(id=UUID(int=len(mapping_db.new) + 1), name=name,
                            amc_name="Example AMC", sebi_category="Equity Scheme - Large Cap Fund",
                            plan_type=plan, option_kind=option_kind(name, None),
                            family_key="example:equity", is_active=True)
            mapping_db.add(scheme)
    mapping_db.flush()
    for sid, plan, score in ((1, "direct", "81"), (4, "regular", "67")):
        mapping_db.add(FundScoreV2(
            scheme_id=UUID(int=sid), as_of=MONTH, amfi_code=str(900000 + sid),
            plan_type=plan, sebi_category="Large Cap Fund", tier="FULL", status="PUBLISHED",
            peer_count=10, score=Decimal(score), band="Excellent" if sid == 1 else "Good",
            methodology_version="2.0", computed_at=NOW,
        ))
    mapping_db.flush()

    for sid, twin, score in ((2, 1, "81.0"), (3, 1, "81.0"), (5, 4, "67.0"), (6, 4, "67.0")):
        card = score_card(mapping_db, UUID(int=sid), now=NOW)
        assert card.scheme_id == UUID(int=sid)
        assert card.basis_scheme_id == UUID(int=twin)
        assert card.idcw_growth_twin is True
        assert card.score == score
