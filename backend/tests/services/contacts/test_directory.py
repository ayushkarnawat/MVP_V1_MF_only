import asyncio
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from app.models.contacts import EscalationEntry, IntermediaryRegister
from app.services.contacts.directory_builder import build_drafts, parse_amfi_member, parse_irdai_gros
from app.services.contacts.directory_queue import (
    add_manual_entry, fix_entry, keep_old_entry, list_queue, verify_entry,
)
from app.services.source_watch.registry import entry_for

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "contacts"
AMFI = "https://portal.amfiindia.com/amfiMembers.aspx"
IRDAI = "https://irdai.gov.in/list-of-gros"


def _client():
    client = AsyncMock()
    amfi = (FIXTURES / "amfi_member_alpha.html").read_text()
    irdai = (FIXTURES / "irdai_gros.html").read_text()
    client.get.side_effect = lambda url: httpx.Response(200, text=amfi if url == AMFI else irdai, request=httpx.Request("GET", url))
    client.post.return_value = httpx.Response(200, text=amfi, request=httpx.Request("POST", AMFI))
    return client


def _rta(db):
    db.add(IntermediaryRegister(reg_no="INR000000001", kind="rta", name="Example Registrar", email="help@rta.example", synced_at=NOW))
    db.commit()


def _changed(db):
    row = EscalationEntry(kind="amc", ref_key="Alpha Mutual Fund", name="Alpha Mutual Fund", email="old@alpha.example",
                          source_url=AMFI, status="changed", verified_by="previous-reviewer", verified_on=date(2026, 11, 1),
                          fetched_value={"name": "Alpha Mutual Fund", "email": "new@alpha.example", "phone": "9000000001", "url": None, "source_url": AMFI}, fetched_at=NOW)
    db.add(row)
    db.commit()
    return row


def test_first_fetch_writes_drafts_with_source_and_date(db_session):
    _rta(db_session)
    client, sleep = _client(), AsyncMock()
    result = asyncio.run(build_drafts(db_session, now=NOW, client=client, sleep=sleep))
    assert (result.new_drafts, result.changed, result.unchanged, result.failed_sources) == (4, 0, 0, [])
    rows = list_queue(db_session)
    assert len(rows) == 4 and {row.kind for row in rows} == {"amc", "rta", "insurer"}
    alpha = next(row for row in rows if row.kind == "amc")
    assert alpha.status == "draft" and alpha.verified_on is None and alpha.email is None
    assert alpha.source_url == AMFI and alpha.fetched_at.replace(tzinfo=timezone.utc) == NOW
    assert alpha.fetched_value["email"] == "service@alpha.example"
    assert alpha.fetched_value["url"] == "https://alpha.example/help"
    client.post.assert_awaited_once_with(AMFI, data={
        "__VIEWSTATE": "invented-viewstate", "__VIEWSTATEGENERATOR": "invented-generator", "__EVENTVALIDATION": "invented-validation",
        "__EVENTTARGET": "ctl00$amfiHomeContent$cmbMutualFund", "__EVENTARGUMENT": "", "__LASTFOCUS": "", "ctl00$amfiHomeContent$cmbMutualFund": "alpha",
    })
    assert [call.args for call in client.get.await_args_list] == [(AMFI,), (IRDAI,)]
    assert [call.args[0] for call in sleep.await_args_list] == [3, 3]


def test_changed_value_keeps_old_verified_value_visible(db_session, capsys):
    _rta(db_session)
    client = _client()
    asyncio.run(build_drafts(db_session, now=NOW, client=client, sleep=AsyncMock()))
    row = next(row for row in list_queue(db_session) if row.kind == "amc")
    verify_entry(db_session, row.id, actor="reviewer", now=NOW)
    client = _client()
    html = (FIXTURES / "amfi_member_alpha.html").read_text().replace("service@alpha.example", "changed@alpha.example")
    client.post.return_value = httpx.Response(200, text=html, request=httpx.Request("POST", AMFI))
    result = asyncio.run(build_drafts(db_session, now=NOW + timedelta(days=30), client=client, sleep=AsyncMock()))
    assert result.changed == 1 and result.new_drafts == 0
    assert row.status == "changed" and row.email == "service@alpha.example"
    assert row.fetched_value["email"] == "changed@alpha.example"
    assert row.verified_by == "reviewer" and row.verified_on == NOW.date()
    assert "DIRECTORY_CHANGED_ALERT count=1" in capsys.readouterr().out


def test_verify_copies_fetched_value(db_session):
    row = _changed(db_session)
    verified = verify_entry(db_session, row.id, actor="new-reviewer", now=NOW)
    assert verified.email == "new@alpha.example" and verified.phone == "9000000001"
    assert verified.status == "verified" and verified.verified_by == "new-reviewer" and verified.verified_on == NOW.date()
    assert list_queue(db_session) == [] and list_queue(db_session, status="verified") == [row]


@pytest.mark.parametrize("source", ["http://bank.example/help", "javascript:alert(1)", "https:///missing-host", "https://user:pass@bank.example/help"])
def test_add_manual_entry_requires_https_source(db_session, source):
    with pytest.raises(ValueError):
        add_manual_entry(db_session, kind="bank", name="Example Bank", ref_key="Example Bank", source_url=source,
                         values={"email": "help@bank.example"}, actor="reviewer", now=NOW)
    assert db_session.query(EscalationEntry).count() == 0


def test_add_manual_entry_is_a_draft_until_verified(db_session):
    row = add_manual_entry(db_session, kind="bank", name="Example Bank", ref_key="Example Bank", source_url="https://bank.example/help",
                           values={"email": "help@bank.example"}, actor="reviewer", now=NOW)
    assert row.status == "draft" and row.email is None
    verify_entry(db_session, row.id, actor="reviewer", now=NOW)
    assert row.email == "help@bank.example" and row.status == "verified"


def test_fix_entry_preserves_identity_and_approves_corrected_values(db_session):
    row = _changed(db_session)
    fixed = fix_entry(db_session, row.id, values={"email": "fixed@alpha.example"}, actor="reviewer", now=NOW)
    assert fixed.email == "fixed@alpha.example" and fixed.status == "verified"
    assert fixed.ref_key == "Alpha Mutual Fund" and fixed.kind == "amc"
    with pytest.raises(ValueError):
        fix_entry(db_session, row.id, values={"status": "draft"}, actor="reviewer", now=NOW)


def test_keep_old_entry_preserves_verified_values_and_reviewer(db_session):
    row = _changed(db_session)
    kept = keep_old_entry(db_session, row.id, actor="keep-reviewer", now=NOW)
    assert kept.email == "old@alpha.example" and kept.status == "verified"
    assert kept.verified_by == "keep-reviewer" and kept.verified_on == NOW.date()
    assert kept.fetched_value["email"] == "new@alpha.example" and list_queue(db_session) == []


def test_keep_old_does_not_reopen_the_same_candidate(db_session):
    _rta(db_session)
    row = _changed(db_session)
    row.fetched_value = {**row.fetched_value, "email": "service@alpha.example", "url": "https://alpha.example/help"}
    db_session.commit()
    keep_old_entry(db_session, row.id, actor="reviewer", now=NOW)
    result = asyncio.run(build_drafts(db_session, now=NOW, client=_client(), sleep=AsyncMock()))
    assert result.changed == 0 and row.status == "verified" and row.email == "old@alpha.example"


def test_failed_source_changes_nothing(db_session):
    row = _changed(db_session)
    before = (row.email, row.status, row.fetched_value.copy(), row.fetched_at)
    client = _client()
    client.get.side_effect = httpx.ConnectError("invented failure")
    result = asyncio.run(build_drafts(db_session, now=NOW + timedelta(days=30), client=client, sleep=AsyncMock()))
    assert "amfi_members_pages" in result.failed_sources and "irdai_gro_list" in result.failed_sources
    assert (row.email, row.status, row.fetched_value, row.fetched_at) == before
    assert db_session.query(EscalationEntry).count() == 1


def test_empty_sources_alert_and_preserve_existing_rows(db_session, capsys):
    _changed(db_session)
    client = _client()
    client.get.side_effect = lambda url: httpx.Response(200, text="<html></html>", request=httpx.Request("GET", url))
    result = asyncio.run(build_drafts(db_session, now=NOW, client=client, sleep=AsyncMock()))
    assert len(result.failed_sources) == 3 and db_session.query(EscalationEntry).count() == 1
    output = capsys.readouterr().out
    assert "SOURCE_EMPTY_ALERT source=amfi_members_pages" in output
    assert "SOURCE_EMPTY_ALERT source=irdai_gro_list" in output


def test_parsers_use_labels_and_both_insurer_header_variants():
    member = parse_amfi_member((FIXTURES / "amfi_member_alpha.html").read_text(), name="Alpha Mutual Fund")
    assert member.name == "Alpha Mutual Fund" and member.email == "service@alpha.example"
    insurers = parse_irdai_gros((FIXTURES / "irdai_gros.html").read_text())
    assert {row.name for row in insurers} == {"Example Life Insurer", "Example Health Insurer"}
    assert insurers[0].email == "gro@life.example" and insurers[0].url == "https://life.example/grievance"


def test_amfi_refreshes_hidden_form_fields_for_each_fund(db_session):
    _rta(db_session)
    client = _client()
    alpha = (FIXTURES / "amfi_member_alpha.html").read_text().replace("</select>", '<option value="beta">Beta Mutual Fund</option></select>')
    beta = alpha.replace("invented-viewstate", "fresh-viewstate").replace("Alpha Mutual Fund</span>", "Beta Mutual Fund</span>").replace("service@alpha.example", "service@beta.example")
    client.get.side_effect = [httpx.Response(200, text=html, request=httpx.Request("GET", url)) for html, url in (
        (alpha, AMFI), (beta, AMFI), ((FIXTURES / "irdai_gros.html").read_text(), IRDAI),
    )]
    client.post.side_effect = [httpx.Response(200, text=html, request=httpx.Request("POST", AMFI)) for html in (alpha, beta)]
    asyncio.run(build_drafts(db_session, now=NOW, client=client, sleep=AsyncMock()))
    assert client.post.await_args_list[1].kwargs["data"]["__VIEWSTATE"] == "fresh-viewstate"
    assert client.post.await_args_list[1].kwargs["data"]["ctl00$amfiHomeContent$cmbMutualFund"] == "beta"


def test_directory_sources_are_registered_weekly():
    assert entry_for("amfi_members_pages").url == AMFI
    assert entry_for("irdai_gro_list").url == IRDAI
    assert entry_for("amfi_members_pages").cadence == entry_for("irdai_gro_list").cadence == "weekly"
