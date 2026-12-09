import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.models.admin import AdminAuditLog
from app.models.member_coverage import FolioSighting
from app.models.source_checks import SourceCheck
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.services.admin import quality, sources_admin
from tests.services.admin.conftest import NOW


def test_queue_shows_both_sides_for_every_route_mix(db_session, held_cas_vs_mfc, held_cas_vs_cas, held_mfc_vs_mfc):
    rows = quality.queue(db_session, kind=None, cursor=None)
    assert {(r.side_a.label, r.side_b.label) for r in rows} == {
        ("CAS says", "MF Central says"), ("CAS of 31 Oct says", "CAS of 30 Nov says"),
        ("MF Central of 28 Oct says", "MF Central of 28 Nov says")}
    mixed = next(r for r in rows if r.id == held_cas_vs_mfc.id)
    assert mixed.side_a.rows[0].amount == "5000"
    assert len(mixed.side_b.rows) == 2
    assert {r.transaction_id for r in mixed.side_b.rows} == {uuid.UUID(v) for v in held_cas_vs_mfc.detail["candidates"]}
    assert "998841" not in mixed.model_dump_json()
    assert "8841" in mixed.folio_label


@pytest.mark.parametrize("action", ["add", "link", "discard"])
def test_resolve_is_single_shot(db_session, quality_family, held_cas_vs_mfc, action):
    actor, _, folios = quality_family
    target = db_session.query(Transaction).filter_by(folio_id=folios["priya"].id).first()
    quality.resolve(db_session, actor, held_cas_vs_mfc.id, action=action, link_to=target.id if action == "link" else None, reason="Checked statement")
    count = db_session.query(Transaction).count()
    with pytest.raises(quality.AlreadyResolved):
        quality.resolve(db_session, actor, held_cas_vs_mfc.id, action=action, link_to=target.id, reason="Retry")
    assert db_session.query(Transaction).count() == count
    assert len(db_session.scalars(select(AdminAuditLog)).all()) == 1
    assert quality.queue(db_session, kind=None, cursor=None) == []


def test_link_refuses_other_folio_and_support(db_session, quality_family, held_cas_vs_mfc, held_cas_vs_cas):
    actor, _, _ = quality_family
    target = uuid.UUID(held_cas_vs_cas.detail["candidates"][0])
    with pytest.raises(ValueError):
        quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="link", link_to=target, reason="Review")
    actor.role = "support"
    db_session.commit()
    with pytest.raises(PermissionError):
        quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="discard", link_to=None, reason="Review")
    assert held_cas_vs_mfc.resolved_at is None


def test_seen_is_additive_audited_and_leaves_queue(db_session, quality_family, held_cas_vs_mfc):
    actor, _, _ = quality_family
    diff = held_cas_vs_mfc
    diff.kind, diff.resolution, diff.resolved_at = "near_link", "link", NOW
    db_session.commit()
    assert [r.id for r in quality.queue(db_session, kind=None, cursor=None)] == [diff.id]
    quality.resolve(db_session, actor, diff.id, action="seen", link_to=None, reason="Labels checked")
    db_session.expire_all()
    assert diff.resolution == "link" and diff.resolved_at.replace(tzinfo=NOW.tzinfo) == NOW
    assert diff.detail["seen_at"] and diff.detail["seen_by"] == str(actor.id)
    assert quality.queue(db_session, kind=None, cursor=None) == []
    assert quality.tiles(db_session, NOW).source_differences == 0
    log = db_session.scalar(select(AdminAuditLog))
    assert log.action == "quality.seen" and log.after["seen_by"] == str(actor.id)
    with pytest.raises(quality.AlreadyResolved):
        quality.resolve(db_session, actor, diff.id, action="seen", link_to=None, reason="Retry")


def test_seen_refused_for_held_and_blank_reason(db_session, quality_family, held_cas_vs_mfc):
    actor = quality_family[0]
    for action, reason in (("seen", "Review"), ("discard", "  ")):
        with pytest.raises(ValueError):
            quality.resolve(db_session, actor, held_cas_vs_mfc.id, action=action, link_to=None, reason=reason)


@pytest.mark.parametrize("observation", ["past", "future", "none"])
def test_units_source_is_latest_observation_at_or_before_row(db_session, quality_family, held_cas_vs_mfc, observation):
    from app.models.imports import Import
    from app.models.enums import ImportStatus, SourceCasType

    _, people, folios = quality_family
    folio = folios["asha"]  # another member's imports/observations cannot supply a label
    if observation != "none":
        for offset, source in ((-2, SourceCasType.CAMS), (-1 if observation == "past" else 1, SourceCasType.MFCENTRAL)):
            imp = Import(household_member_id=people["asha"].id, status=ImportStatus.CONFIRMED,
                         source_cas_type=source, statement_to_date=date(2026, 11, 28),
                         confirmed_at=NOW+timedelta(days=offset), uploaded_at=NOW+timedelta(days=offset))
            db_session.add(imp)
            db_session.flush()
            db_session.add(FolioSighting(folio_id=folio.id, source="cas" if offset == -2 else "mfcentral",
                                         as_of=date(2026, 11, 28), import_id=imp.id))
    diff = SourceDifference(member_id=people["asha"].id, folio_id=folio.id, kind="units_differ", created_at=NOW,
                            detail={"closing_units":"1204.330", "our_units":"1204.318", "difference":"0.012"})
    db_session.add(diff)
    db_session.commit()
    row = quality.queue(db_session, kind="units_differ", cursor=None)[0]
    expected = {"past":"MF Central of 28 Nov says", "future":"CAS of 28 Nov says", "none":None}
    assert row.side_a.label == expected[observation]
    assert row.side_a.text == "Closing 1204.330" and row.side_b.text == "Our total 1204.318"


def test_tiles_and_cursor(db_session, held_cas_vs_mfc, held_cas_vs_cas):
    assert quality.tiles(db_session, NOW).held_folios == 2
    rows = quality.queue(db_session, kind=None, cursor=None)
    assert [r.id for r in quality.queue(db_session, kind=None, cursor=rows[0].id)] == [rows[1].id]
    with pytest.raises(ValueError):
        quality.queue(db_session, kind="invented", cursor=None)


def test_tiles_count_only_old_pending_cams_requests(db_session, quality_family):
    from app.models.enums import ImportStatus
    from app.models.imports import Import

    member = quality_family[1]["asha"]
    for age, status in ((8, ImportStatus.WAITING_FOR_USER), (7, ImportStatus.WAITING_FOR_USER),
                        (10, ImportStatus.EXPIRED)):
        db_session.add(Import(household_member_id=member.id, status=status, source_tab="request",
                              uploaded_at=NOW-timedelta(days=age)))
    db_session.commit()
    assert quality.tiles(db_session, NOW).stuck_cams_requests == 1


def test_units_ignore_future_only_observation_and_unrelated_member_import(db_session, quality_family):
    from app.models.imports import Import
    from app.models.enums import ImportStatus, SourceCasType

    _, people, folios = quality_family
    imp = Import(household_member_id=people["asha"].id, status=ImportStatus.CONFIRMED,
        source_cas_type=SourceCasType.CAMS, statement_to_date=date(2026, 11, 30),
        confirmed_at=NOW+timedelta(seconds=1), uploaded_at=NOW-timedelta(days=1))
    db_session.add(imp)
    db_session.flush()
    db_session.add(FolioSighting(folio_id=folios["asha"].id, source="cas", as_of=date(2026, 11, 30), import_id=imp.id))
    db_session.add(SourceDifference(member_id=people["asha"].id, folio_id=folios["asha"].id,
        kind="units_differ", created_at=NOW, detail={"closing_units":"1.000", "our_units":"0.000"}))
    db_session.commit()
    assert quality.queue(db_session, kind="units_differ", cursor=None)[0].side_a.label is None


def test_sources_acknowledgement_is_audited_and_new_incident_returns(db_session, quality_family):
    actor = quality_family[0]
    source = SourceCheck(source_name="amfi_members_pages", state="changed", reason="host_changed",
        last_checked_at=NOW, first_seen_at=NOW, last_host="moved.example.test", registry_fingerprint="a"*64)
    db_session.add(source)
    db_session.commit()
    assert any(r.name == source.source_name for r in sources_admin.rows(db_session, view="changed"))
    sources_admin.acknowledge(db_session, actor, source.source_name, reason="Investigating")
    assert not sources_admin.rows(db_session, view="changed")
    assert sources_admin.rows(db_session, view="known")[0].state == "known"
    assert source.state == "changed"  # the source watcher retains its real health state
    source.first_seen_at = NOW + timedelta(days=1)
    db_session.commit()
    assert len(sources_admin.rows(db_session, view="changed")) == 1
    assert db_session.scalar(select(AdminAuditLog)).action == "sources.acknowledge"


def test_source_check_now_uses_registered_worker_job():
    from app.services.admin.run_now import catalogue_job
    assert catalogue_job("check-sources-daily").argv == ("scripts/jobs/check_sources_daily.py",)


@pytest.mark.parametrize("dispatch", ["accepted", "refused", "error"])
def test_add_invalidates_derived_totals_and_rechecks_units(db_session, quality_family, held_cas_vs_mfc, monkeypatch, dispatch):
    from decimal import Decimal
    from app.models.analytics import AnalyticsSection, AnalyticsRecomputeStatus
    from app.models.snapshot import PortfolioSnapshot
    from unittest.mock import Mock

    def send(account_id):
        if dispatch == "error":
            raise RuntimeError("Worker unavailable")
        return dispatch == "accepted"
    monkeypatch.setattr(quality, "_build_dispatcher", lambda:Mock(dispatch=send))

    actor, people, folios = quality_family
    member, folio = people["priya"], folios["priya"]
    folio.units_check, folio.units_check_on = "differs", date(2026, 11, 30)
    mismatch = SourceDifference(member_id=member.id, folio_id=folio.id, kind="units_differ", created_at=NOW,
        detail={"closing_units":"125.436", "our_units":"83.624", "difference":"41.812"})
    db_session.add_all([mismatch, PortfolioSnapshot(household_member_id=member.id, snapshot_month=date(2026, 10, 31),
        total_value=Decimal("10000"), computed_at=NOW), AnalyticsSection(user_id=people["account"].id,
        scope_key="combined", section="allocation", payload={"stale":True}, computed_at=NOW)])
    db_session.commit()
    quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="add", link_to=None, reason="Checked three purchases")
    assert db_session.query(PortfolioSnapshot).count() == 0
    assert db_session.query(AnalyticsSection).count() == 0
    assert db_session.get(AnalyticsRecomputeStatus, people["account"].id).generation == 1
    assert (db_session.get(AnalyticsRecomputeStatus, people["account"].id).started_at is not None) is (dispatch == "accepted")
    db_session.refresh(folio)
    db_session.refresh(mismatch)
    assert folio.units_check == "match" and mismatch.resolution == "match"


def test_add_clears_old_units_match_without_closing_evidence(db_session, quality_family, held_cas_vs_mfc):
    from decimal import Decimal
    actor, _, folios = quality_family
    folio = folios["priya"]
    folio.units_check, folio.units_check_diff, folio.units_check_on = "match", Decimal("0"), date(2026, 11, 30)
    db_session.commit()
    quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="add", link_to=None, reason="Checked purchase")
    db_session.refresh(folio)
    assert folio.units_check == "not_checked" and folio.units_check_diff is None


@pytest.fixture
def quality_api(db_session, quality_family, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api.admin.quality import router as quality_router
    from app.api.admin.sources import router as sources_router
    from app.config import settings
    from app.db.session import get_db
    from app.services.admin import session

    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    actor = quality_family[0]
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    pending, _ = session.start_pending(db_session, actor, ip=None, user_agent=None, now=now)
    token = session.promote(db_session, pending, "active", now=now)
    db_session.commit()
    app = FastAPI()
    app.include_router(quality_router)
    app.include_router(sources_router)
    def database():
        yield db_session
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client


def test_routes_enforce_roles_resolve_conflict_and_export(quality_api, db_session, quality_family, held_cas_vs_mfc):
    actor = quality_family[0]
    assert quality_api.get("/admin/api/quality").json()["held_folios"] == 1
    payload = quality_api.get("/admin/api/quality/queue").json()[0]
    assert payload["side_a"]["label"] == "CAS says"
    assert quality_api.get("/admin/api/quality/queue.csv").content.startswith(b"\xef\xbb\xbf")
    assert quality_api.get("/admin/api/sources/export.csv").status_code == 200
    url = f"/admin/api/quality/{held_cas_vs_mfc.id}/resolve"
    body = {"action":"discard", "reason":"Checked both statements"}
    actor.role = "support"
    db_session.commit()
    assert quality_api.get("/admin/api/quality/queue").status_code == 200
    assert quality_api.post(url, json=body).status_code == 403
    assert quality_api.post("/admin/api/sources/check-now", json={"reason":"Review"}).status_code == 403
    actor.role = "ops"
    db_session.commit()
    assert quality_api.post(url, json=body).status_code == 204
    assert quality_api.post(url, json=body).status_code == 409
    assert quality_api.post(url, json={"action":"seen", "reason":" "}).status_code == 422
    assert quality_api.post(f"/admin/api/quality/{uuid.uuid4()}/resolve", json=body).status_code == 404
    actor.role = "reviewer"
    db_session.commit()
    assert quality_api.get("/admin/api/quality/queue").status_code == 403
    assert quality_api.get("/admin/api/sources").status_code == 403


def test_routes_acknowledge_and_queue_check(quality_api, db_session, quality_family, monkeypatch):
    from app.config import settings
    from app.models.admin import JobExecution
    from app.services.admin import run_now
    from unittest.mock import Mock

    monkeypatch.setattr(settings, "worker_container_url", "http://worker.example.test")
    monkeypatch.setattr(settings, "admin_worker_token", "invented-token")
    monkeypatch.setattr(run_now.httpx, "post", Mock(return_value=Mock(status_code=202)))
    source = SourceCheck(source_name="amfi_members_pages", state="changed", reason="host_changed",
                         last_checked_at=NOW, first_seen_at=NOW, registry_fingerprint="a"*64)
    db_session.add(source)
    db_session.commit()
    response = quality_api.post("/admin/api/sources/amfi_members_pages/acknowledge", json={"reason":"Investigating"})
    assert response.status_code == 204
    assert quality_api.get("/admin/api/sources?view=known").json()[0]["state"] == "known"
    queued = quality_api.post("/admin/api/sources/check-now", json={"reason":"Recheck"})
    assert queued.status_code == 202
    assert db_session.get(JobExecution, queued.json()["execution_id"]).job == "check-sources-daily"
    assert quality_api.post("/admin/api/sources/check-now", json={"reason":"Recheck"}).status_code == 409


@pytest.mark.parametrize("closing,expected", [("125.436", "match"), ("140", "differs")])
def test_add_rechecks_latest_statement_without_existing_mismatch(db_session, quality_family, held_cas_vs_mfc, closing, expected):
    from app.models.imports import Import
    from decimal import Decimal
    actor, _, folios = quality_family
    folio = folios["priya"]
    imp = db_session.get(Import, held_cas_vs_mfc.import_id)
    imp.raw_parser_output = {"folios": [{"folio":"998841", "schemes":[{"scheme":"Alpha Flexi Cap", "close":closing}]}]}
    folio.units_check, folio.units_check_on = "match", date(2026, 11, 30)
    db_session.commit()
    quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="add", link_to=None, reason="Checked")
    assert folio.units_check == expected
    assert folio.units_check_on == date(2026, 11, 30)
    if expected == "differs":
        diff = db_session.query(SourceDifference).filter_by(folio_id=folio.id, kind="units_differ", resolved_at=None).one()
        assert Decimal(diff.detail["closing_units"]) == Decimal(closing)


def test_csv_exports_all_filtered_rows(db_session, quality_family, held_cas_vs_mfc):
    import csv
    import io
    diff = held_cas_vs_mfc
    for _ in range(104):
        db_session.add(SourceDifference(member_id=diff.member_id, folio_id=diff.folio_id,
            import_id=diff.import_id, kind="held_ambiguous", created_at=NOW, detail=diff.detail))
    db_session.commit()
    assert len(quality.queue(db_session, kind="held_ambiguous", cursor=None)) == 100
    from app.api.admin.quality import export
    response = export(kind="held_ambiguous", cursor=None, actor=quality_family[0], db=db_session)
    rows = list(csv.DictReader(io.StringIO(response.body.decode("utf-8-sig"))))
    assert len(rows) == 105
    assert {r["Kind"] for r in rows} == {"held_ambiguous"}


def test_add_uses_latest_statement_instead_of_stale_mismatch(db_session, quality_family, held_cas_vs_mfc):
    from app.models.imports import Import
    from app.models.enums import ImportStatus, SourceCasType
    actor, people, folios = quality_family
    folio = folios["priya"]
    db_session.add(Import(household_member_id=people["priya"].id, status=ImportStatus.CONFIRMED,
        source_cas_type=SourceCasType.CAMS, uploaded_at=NOW, confirmed_at=NOW,
        statement_to_date=date(2026, 12, 1), raw_parser_output={"folios":[{"folio":"998841",
        "schemes":[{"scheme":"Alpha Flexi Cap", "close":"125.436"}]}]}))
    db_session.add(SourceDifference(member_id=people["priya"].id, folio_id=folio.id,
        kind="units_differ", created_at=NOW, detail={"closing_units":"999"}))
    folio.units_check_on = date(2026, 11, 30)
    db_session.commit()
    quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="add", link_to=None, reason="Checked")
    assert folio.units_check == "match" and folio.units_check_on == date(2026, 12, 1)


def test_add_preserves_mismatch_when_latest_statement_has_no_closing_units(db_session, quality_family, held_cas_vs_mfc):
    from app.models.imports import Import
    from decimal import Decimal
    actor, _, folios = quality_family
    folio = folios["priya"]
    imp = db_session.get(Import, held_cas_vs_mfc.import_id)
    imp.raw_parser_output = {"folios":[{"folio":"998841", "schemes":[{"scheme":"Alpha Flexi Cap", "close":None}]}]}
    folio.units_check, folio.units_check_diff, folio.units_check_on = "differs", Decimal("1"), date(2026, 11, 30)
    db_session.commit()
    quality.resolve(db_session, actor, held_cas_vs_mfc.id, action="add", link_to=None, reason="Checked")
    assert folio.units_check == "differs" and folio.units_check_diff == Decimal("1")


def test_registry_known_block_shows_as_known_with_its_note(db_session):
    # fix2-alerts: a source answering with its registry-recorded block stays visible on the Admin
    # page (view "known" and "all") with the registry's note, and never under "changed".
    db_session.add(SourceCheck(source_name="fund_house_www_growwmf_in", state="blocked", reason="status_403",
        last_status=403, last_checked_at=NOW, first_seen_at=NOW, registry_fingerprint="a"*64))
    db_session.commit()
    assert not sources_admin.rows(db_session, view="changed")
    (row,) = sources_admin.rows(db_session, view="known")
    assert row.name == "fund_house_www_growwmf_in" and row.state == "known" and row.last_status == 403
    assert "firewall" in row.known_block
