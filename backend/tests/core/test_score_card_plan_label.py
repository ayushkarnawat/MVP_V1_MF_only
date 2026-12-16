from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics
from app.services.explore.score_card import score_card
from app.services.settings import clear_settings_cache
from tests.services.explore.test_score_card import NOW, record, scheme, setting


def _card(db, plan):
    setting(db, "explore.score_visible", True)
    fund = scheme(db, 500, plan_type=plan)
    record(db, fund.id, plan_type=plan.value.upper())
    for sid in range(501, 507):
        peer = scheme(db, sid, plan_type=plan)
        db.add(ExploreFundMetrics(
            scheme_id=peer.id, name=peer.name, amc_name=peer.amc_name,
            category_key=peer.sebi_category, plan_type=plan.value,
            is_live=True, eligibility="ok", computed_at=NOW, formula_version="explore-v1",
        ))
    db.flush()
    try:
        return score_card(db, fund.id, now=NOW).model_dump(mode="json")
    finally:
        clear_settings_cache()


def test_plan_label_direct_when_stored_uppercase(db_session):
    assert _card(db_session, SchemePlanType.DIRECT)["plan"] == "direct"


def test_plan_label_regular(db_session):
    assert _card(db_session, SchemePlanType.REGULAR)["plan"] == "regular"
