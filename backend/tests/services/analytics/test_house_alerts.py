import asyncio
import importlib
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock

import httpx
import pytest
from sqlalchemy import delete, select

from app.models.degraded import DegradedPart
from app.models.transaction import Transaction
from app.services.admin import degraded
from app.services.analytics import amfi_factsheet_client as fc
from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
from tests.services.explore.test_held import households
from tests.services.analytics.test_amfi_factsheet_client import f7_house


def alerts():
    return importlib.import_module("app.services.analytics.house_alerts")


def test_nothing_is_reported_before_day_10(monkeypatch):
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda *args: calls.append(args))
    alerts().report_house("factsheet", "Example AMC", "refused", "site refused", today=date(2027, 1, 9))
    assert calls == []
    alerts().report_house("factsheet", "Example AMC", "refused", "site refused", today=date(2027, 1, 10))
    assert calls == [("AMC factsheets", "refused", "Example AMC", "site refused")]


def test_each_cause_maps_to_one_kind():
    expected = {"http_401": "refused", "http_403": "refused", "http_406": "refused", "http_429": "refused",
                "no_file_found_after_deadline": "no_file_found", "date_not_readable": "date_not_readable",
                "unreadable_file": "could_not_read", "download_failed": "could_not_read",
                "failed_sum_check": "weights_do_not_add_up", "manual_upload_pending": "due_by_hand",
                "refused_http_403": "refused", "site_error_http_503": "could_not_read",
                "timeout": "could_not_read", "not_a_factsheet": "could_not_read",
                "no_landing_url": "no_file_found", "stale_month": "no_file_found"}
    module = alerts()
    for cause, kind in expected.items():
        assert module.alert_kind(cause) == kind
    assert expected.items() <= module.MAP.items()
    assert module.alert_kind("unknown_future_cause") == "could_not_read"


def test_detail_names_the_house_and_the_number_of_users(monkeypatch):
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda *args: calls.append(args))
    module = alerts()
    module.report_house("factsheet", "Example AMC", "refused", module.house_detail("refused_http_403", 12), today=date(2027, 1, 10))
    assert calls == [("AMC factsheets", "refused", "Example AMC", "the site refused our server; held by 12 of our users")]
    assert module.house_detail("timeout", 1).endswith("; held by 1 of our users")
    assert "held by" not in module.house_detail("timeout", 0)


def test_a_good_load_closes_the_alert(db_session, monkeypatch):
    module = alerts()
    now = datetime.now(timezone.utc)
    for feature, house in [("AMC factsheets", "Example AMC"), ("AMC holdings", "Example AMC"), ("AMC factsheets", "Other AMC")]:
        db_session.add(DegradedPart(feature=feature, kind="refused", scope_key=house, count=1, first_seen=now, last_seen=now))
    db_session.commit()
    key = ("AMC factsheets", "refused", "Example AMC")
    monkeypatch.setattr(degraded, "_last_written", {key: 99})
    module.close_house(db_session, "factsheet", "Example AMC")
    assert key not in degraded._last_written
    assert len(db_session.scalars(select(DegradedPart)).all()) == 2
    db_session.rollback()
    assert len(db_session.scalars(select(DegradedPart)).all()) == 3


def test_held_by_users_ignores_sold_funds(db_session, households):
    families, schemes = households
    # Keep one ordinary holder, one sold holder and one with a floored redemption.
    keep = {member.id for i in (0, 1, 8) for member in families[i][1]}
    from app.models.folio import Folio
    db_session.execute(delete(Transaction).where(Transaction.folio_id.in_(select(Folio.id).where(Folio.household_member_id.not_in(keep)))))
    for scheme in schemes:
        scheme.amc_name = "HDFC Mutual Fund"
    db_session.flush()
    assert alerts().held_by_users(db_session) == {"HDFC Mutual Fund": 2}


def test_unknown_house_in_the_amfi_list_is_reported_once(db_session, monkeypatch):
    module = alerts()
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda *args: (calls.append(args), degraded._upsert(db_session, *args)))
    monkeypatch.setattr(module, "AMC_RESOLVERS", {"Known": ResolverEntry(ResolverKind.MANUAL, "Known A.M.C. Limited")})
    listed = ["known amc  limited", "New AMC", "New  AMC"]
    assert module.new_or_renamed_houses(db_session, listed) == ["New AMC"]
    assert module.new_or_renamed_houses(db_session, listed) == []
    assert calls == [("AMC factsheets", "new_house", "New AMC", "Not in our list of fund houses")]


def test_amc_digest_lists_every_house_most_held_first():
    now = datetime.now(timezone.utc)
    rows = [DegradedPart(feature="AMC factsheets", kind="refused", scope_key=f"House {i}", count=1,
                         first_seen=now, last_seen=now, last_detail=f"the site refused our server; held by {i} of our users") for i in range(5)]
    _, body = degraded.build_email(degraded._group(rows), now)
    lines = [f"House {i}: the site refused our server; held by {i} of our users" for i in range(4, -1, -1)]
    assert all(line in body for line in lines)
    assert [body.index(line) for line in lines] == sorted(body.index(line) for line in lines)
    assert len(degraded._group(rows)[0].samples) == 5


def test_amc_digest_uses_plain_kind_for_groups():
    now = datetime.now(timezone.utc)
    group = degraded.DegradedGroup(feature="AMC holdings", kind="refused", scopes=1, count=1,
                                   first_seen=now, last_seen=now, samples=("HDFC Mutual Fund",),
                                   detail="refused_http_403; held by 12 of our users")
    _, body = degraded.build_email([group], now)
    assert "HDFC Mutual Fund: the site refused our server; held by 12 of our users" in body


@pytest.mark.parametrize("day,cause,kind", [(9, "fetch_failed", None), (10, "fetch_failed", "could_not_read"), (24, "stale_month", None), (25, "stale_month", "no_file_found"), (10, "refused_http_403", "refused")])
def test_factsheet_alert_window(db_session, monkeypatch, f7_house, day, cause, kind):
    monkeypatch.setattr(fc, "_MIN_DIRECTORY_ENTRIES", 0)
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda *args: calls.append(args))
    monkeypatch.setattr(fc, "_resolve_and_read", AsyncMock(return_value=(None, cause)))
    asyncio.run(fc.refresh_fund_managers(db_session, today=date(2027, 1, day)))
    assert [(call[1], call[2]) for call in calls] == ([] if kind is None else [(kind, "Example Mutual Fund")])


def test_manual_houses_reported_without_automatic_pending(db_session, monkeypatch):
    monkeypatch.setattr(fc, "AMC_RESOLVERS", {"Manual AMC": ResolverEntry(ResolverKind.MANUAL, "Manual", layout="hdfc")})
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda *args: calls.append(args))
    monkeypatch.setattr(fc, "_fetch_amfi_directory", AsyncMock(side_effect=AssertionError("no automatic houses")))
    result = asyncio.run(fc.refresh_fund_managers(db_session, today=date(2027, 1, 10)))
    assert result.by_hand == 1
    assert calls == [("AMC factsheets", "due_by_hand", "Manual AMC", "due by hand")]


def test_loaded_factsheet_closes_alert_before_commit(db_session, monkeypatch, f7_house):
    from tests.services.analytics.test_amfi_factsheet_client import _fixture_pages
    monkeypatch.setattr(fc, "_MIN_DIRECTORY_ENTRIES", 0)
    monkeypatch.setattr(fc, "extract_page_text", lambda _: [_fixture_pages()[0].replace("August 31, 2026", "December 31, 2026")] * 3)
    db_session.add(DegradedPart(feature="AMC factsheets", kind="refused", scope_key="Example Mutual Fund", last_detail="refused"))
    db_session.commit()
    result = asyncio.run(fc.refresh_fund_managers(db_session, today=date(2027, 1, 12)))
    assert result.amcs_processed == 1
    assert db_session.scalar(select(DegradedPart).where(DegradedPart.scope_key == "Example Mutual Fund")) is None


def test_current_manual_house_closes_alert(db_session, monkeypatch):
    from tests.services.analytics.test_manual_factsheet_alert import _import
    monkeypatch.setattr(fc, "AMC_RESOLVERS", {"Manual AMC": ResolverEntry(ResolverKind.MANUAL, "Manual", layout="hdfc")})
    _import(db_session, "Manual AMC", date(2027, 1, 1))
    db_session.add(DegradedPart(feature="AMC factsheets", kind="due_by_hand", scope_key="Manual AMC"))
    db_session.commit()
    asyncio.run(fc.refresh_fund_managers(db_session, today=date(2027, 1, 12)))
    assert db_session.scalar(select(DegradedPart)) is None


def test_http_refusal_keeps_its_real_reason(db_session, monkeypatch, f7_house):
    monkeypatch.setattr(fc, "_MIN_DIRECTORY_ENTRIES", 0)
    calls = []
    monkeypatch.setattr(degraded, "record_degraded", lambda *args: calls.append(args))
    request = httpx.Request("GET", "https://example.test/file")
    error = httpx.HTTPStatusError("refused", request=request, response=httpx.Response(403, request=request))
    monkeypatch.setattr(fc, "_download_pdf", AsyncMock(side_effect=error))
    asyncio.run(fc.refresh_fund_managers(db_session, today=date(2027, 1, 10)))
    assert calls == [("AMC factsheets", "refused", "Example Mutual Fund", "the site refused our server")]


def test_a_failing_alert_helper_never_stops_the_job(db_session, monkeypatch, f7_house):
    module = alerts()
    def broken(*args):
        raise RuntimeError("alert helper is broken")
    monkeypatch.setattr(fc, "_MIN_DIRECTORY_ENTRIES", 0)
    monkeypatch.setattr(module, "held_by_users", broken)
    monkeypatch.setattr(module, "new_or_renamed_houses", broken)
    result = asyncio.run(fc.refresh_fund_managers(db_session, today=date(2026, 12, 12)))
    assert result.success is True
