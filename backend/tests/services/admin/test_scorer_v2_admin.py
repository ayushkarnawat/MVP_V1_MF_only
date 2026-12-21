from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser
from app.models.app_settings import AppSetting
from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics, FundScoreV2, NavHistory, Scheme
from app.services.admin import scorer_v2_admin as service
from app.services.admin.audit import verify_chain
from app.services.admin.settings_admin import SettingsError
from app.services.settings import clear_settings_cache

MONTH = date(2026, 11, 30)
NOW = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
SID = UUID(int=1)
CATEGORY = "Equity Scheme - Large Cap Fund"


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminAuditLog.__table__,
        Scheme.__table__, FundScoreV2.__table__, AppSetting.__table__, ExploreFundMetrics.__table__, NavHistory.__table__])
    with Session(engine) as db:
        for i in range(1, 7):
            db.add(Scheme(id=UUID(int=i), name=f"Example Fund {i}", amc_name="Example AMC",
                          sebi_category=CATEGORY, plan_type=SchemePlanType.REGULAR, option_kind="growth"))
            db.add(ExploreFundMetrics(scheme_id=UUID(int=i), name=f"Example Fund {i}", amc_name="Example AMC",
                category_key=CATEGORY, plan_type="regular", is_live=True, eligibility="ok",
                option_kind="growth", computed_at=NOW, formula_version="explore-v1"))
        db.add(AdminUser(id=UUID(int=100), name="Example Owner", email="owner@example.test",
                         role="owner", status="active"))
        db.add(AppSetting(key="explore.score_visible", value=True, effective_from=date(2026, 1, 1),
                          approved_by="Example Owner"))
        db.commit()
        record(db, as_of=date(2026, 10, 31), status="PUBLISHED", score="70", band="Good")
        record(db)
        db.commit()
        clear_settings_cache()
        yield db
    clear_settings_cache()
    engine.dispose()


def record(db, *, sid=SID, as_of=MONTH, status="HELD", score="45", band="Below Average", **kw):
    row = FundScoreV2(scheme_id=sid, as_of=as_of, amfi_code=str(100000 + sid.int), plan_type="REGULAR",
        sebi_category=CATEGORY, tier="FULL", status=status, score=Decimal(score), band=band,
        peer_count=6, methodology_version="2.0", computed_at=NOW, **kw)
    db.add(row)
    db.flush()
    return row


def owner(db):
    return db.get(AdminUser, UUID(int=100))


def test_held_scores_lists_only_unresolved(db):
    record(db, sid=UUID(int=2), held_reason="owner_kept")
    record(db, sid=UUID(int=3), status="DRAFT")
    record(db, sid=UUID(int=4), as_of=date(2026, 12, 31))
    record(db, sid=UUID(int=5), held_reason="large_move")
    db.commit()
    page = service.held_scores(db, NOW.date())
    assert page.as_of == MONTH
    rows = page.rows
    assert [r.scheme_id for r in rows] == [SID, UUID(int=5)]
    assert rows[0].model_dump(mode="json") == {
        "scheme_id": str(SID), "fund_name": "Example Fund 1", "plan": "Regular",
        "old_score": "70.0", "old_band": "Good", "new_score": "45.0", "new_band": "Below Average",
        "move": "−25.0", "held_reason": None, "why": "Review needed", "incomplete_reason": None}
    assert rows[1].old_score is None and rows[1].move is None


def test_publish_held_flips_status_and_stamps_time(db):
    record(db, sid=UUID(int=2))
    db.commit()
    assert service.publish_held(db, MONTH, [SID], owner(db), reason="Reviewed", now=NOW) == 1
    row = db.get(FundScoreV2, (SID, MONTH))
    assert row.status == "PUBLISHED" and row.published_at.replace(tzinfo=timezone.utc) == NOW
    assert db.get(FundScoreV2, (UUID(int=2), MONTH)).status == "HELD"
    assert service.publish_held(db, MONTH, [SID], owner(db), reason="Reviewed", now=NOW) == 0


def test_keep_held_removes_from_list_and_keeps_old_score_visible(db):
    from app.services.explore.score_card import score_card

    assert service.keep_held(db, MONTH, None, owner(db), reason="Keep previous") == 1
    assert service.held_scores(db, NOW.date()).model_dump(mode="json") == {"as_of": None, "rows": []}
    row = db.get(FundScoreV2, (SID, MONTH))
    assert (row.status, row.held_reason, row.published_at) == ("HELD", "owner_kept", None)
    card = score_card(db, SID, now=NOW)
    assert (card.score, card.band, card.score_as_of) == ("70.0", "Good", date(2026, 10, 31))
    assert service.publish_held(db, MONTH, None, owner(db), reason="Reviewed", now=NOW) == 0


@pytest.mark.parametrize("role", ["ops", "support", "reviewer"])
@pytest.mark.parametrize("action", ["publish_held", "keep_held"])
def test_actions_require_owner_role(db, role, action):
    actor = owner(db)
    actor.role = role
    db.commit()
    with pytest.raises(SettingsError) as error:
        getattr(service, action)(db, MONTH, None, actor, reason="Reviewed")
    assert error.value.status_code == 403
    assert db.get(FundScoreV2, (SID, MONTH)).status == "HELD"


@pytest.mark.parametrize("action", ["publish_held", "keep_held"])
def test_actions_write_audit_record(db, action):
    record(db, sid=UUID(int=2))
    db.commit()
    assert getattr(service, action)(db, MONTH, None, owner(db), reason="Reviewed") == 2
    rows = db.scalars(select(AdminAuditLog)).all()
    assert len(rows) == 1 and rows[0].reason == "Reviewed"
    assert rows[0].after["scheme_ids"] == [str(SID), str(UUID(int=2))]
    assert rows[0].before["status"] == "HELD"
    assert verify_chain(db).ok


@pytest.mark.parametrize("action", ["publish_held", "keep_held"])
def test_actions_require_reason(db, action):
    with pytest.raises(SettingsError, match="reason_required"):
        getattr(service, action)(db, MONTH, None, owner(db), reason=" \n ")
    assert db.get(FundScoreV2, (SID, MONTH)).status == "HELD"
    assert db.scalars(select(AdminAuditLog)).all() == []


def test_today_provider_registered_and_counts(db):
    from app.services.admin import today
    from app.services.admin.today_modules import register_providers

    register_providers()
    order, provider = today._PROVIDERS["scorer_v2"]
    assert order == 90
    lines = provider(db, NOW).lines
    assert len(lines) == 1
    assert (lines[0].text, lines[0].link) == ("1 scores waiting for your review", "/admin/jobs")
    service.keep_held(db, MONTH, [], owner(db), reason="Empty selection")
    assert len(provider(db, NOW).lines) == 1
    service.keep_held(db, MONTH, None, owner(db), reason="Reviewed")
    assert provider(db, NOW).lines == []


@pytest.mark.parametrize("reason,why", [
    ("moved +17.0 points", "Moved more than 15 points"),
    ("moved -18.7 points", "Moved more than 15 points"),
    ("data_gap", "Data was missing for this fund"),
    ("owner_kept", "Kept by owner"),
    ("other_reason", "Other reason"),
])
def test_why_mapping(db, reason, why):
    assert service._why(reason) == why
    if reason != "owner_kept":
        db.get(FundScoreV2, (SID, MONTH)).held_reason = reason
        db.commit()
        assert service.held_scores(db, NOW.date()).rows[0].why == why


@pytest.mark.parametrize("score,expected", [("87", "+17.0"), ("51.3", "−18.7"), ("70", "+0.0")])
def test_move_signed_one_decimal(db, score, expected):
    db.get(FundScoreV2, (SID, MONTH)).score = Decimal(score)
    db.commit()
    assert service.held_scores(db, NOW.date()).rows[0].move == expected


def test_held_response_uses_one_month_and_title_case_plans(db):
    row = record(db, sid=UUID(int=2), as_of=date(2026, 9, 30))
    row.plan_type = "DIRECT"
    db.commit()
    page = service.held_scores(db, NOW.date())
    assert page.as_of == MONTH and [r.scheme_id for r in page.rows] == [SID]
    previous = service.held_scores(db, date(2026, 9, 30))
    assert previous.as_of == date(2026, 9, 30) and previous.rows[0].plan == "Direct"


def test_data_gap_has_no_new_score(db):
    row = db.get(FundScoreV2, (SID, MONTH))
    row.score, row.band, row.held_reason = None, None, "data_gap"
    db.commit()
    result = service.held_scores(db, NOW.date()).rows[0]
    assert result.old_score == "70.0" and result.new_score is None and result.new_band is None
    assert result.move is None and result.why == "Data was missing for this fund"


def test_publish_skips_a_held_row_without_a_score_but_keep_accepts_it(db):
    row = FundScoreV2(scheme_id=UUID(int=9), as_of=MONTH, amfi_code="100009", plan_type="REGULAR",
        sebi_category=CATEGORY, tier="FULL", status="HELD", score=None, band=None, held_reason="data_gap",
        peer_count=6, methodology_version="2.0", computed_at=NOW)
    db.add(row)
    db.commit()
    assert service.publish_held(db, MONTH, [UUID(int=9)], owner(db), reason="Reviewed", now=NOW) == 0
    assert db.get(FundScoreV2, (UUID(int=9), MONTH)).status == "HELD"
    assert service.keep_held(db, MONTH, [UUID(int=9)], owner(db), reason="Reviewed") == 1
