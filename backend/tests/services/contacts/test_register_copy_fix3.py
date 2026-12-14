"""Fix round 3 (14 Dec 2026): sebi-register-weekly failed on 5 and 12 Dec with 'SEBI register entry count does not
match the page.'

sebi.gov.in leaves a card out entirely when its value is empty (checked live on 14 Dec: one AIF record,
IN/AIF1/25-26/1857, has no Name card at all; E-mail, Telephone, Fax and Contact Person cards are often missing).
The old parser read the page as one stream of text and started a new record only at a 'Name' label, so a record
with no Name card in the middle of a page was glued onto the record before it (that record vanished and its name
went to the wrong registration number), and the count check failed. The parser now reads one record per
'fixed-table-body' block, so a missing card cannot move fields between records, and the count check compares the
number of record blocks with the page's 'x to y of z records'."""
import asyncio
import importlib.util
import logging
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from app.services.contacts.register_copy import parse_register_page

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "contacts"
PAGE = (FIXTURES / "sebi_aif_cards_2026-12.html").read_text(encoding="utf-8")
JOB_PATH = Path(__file__).resolve().parents[3] / "scripts" / "jobs" / "sebi_register_weekly.py"


def _job():
    spec = importlib.util.spec_from_file_location("sebi_register_weekly", JOB_PATH)
    job = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(job)
    return job


def test_a_record_with_no_name_card_mid_page_is_skipped_without_moving_fields(caplog):
    caplog.set_level(logging.WARNING)

    rows, more = parse_register_page(PAGE)

    assert more is False
    assert [(r.reg_no, r.name) for r in rows] == [
        ("IN/AIF2/24-25/0076", "Example Alpha Trust"),
        ("IN/AIF3/23-24/0078", "Example Gamma Fund"),
        ("IN/AIF2/22-23/0079", "Example Delta Trust"),
        ("IN/AIF1/21-22/0080", "Example Epsilon Fund"),
    ]
    alpha, _, delta, _ = rows
    assert alpha.email == "alpha@aif.example" and alpha.phone == "9000000076" and alpha.valid_from == date(2025, 9, 9)
    assert delta.email is None and delta.phone is None and delta.contact_person is None
    assert delta.address == "Office 79, Example Road, DELHI, 110001" and delta.valid_from == date(2021, 11, 26)
    assert "SEBI register: 1 of 5 entries on this page have no name; skipped: IN/AIF1/25-26/0077" in caplog.messages


def test_a_truncated_page_still_fails():
    last_block = PAGE.rindex("<div class='fixed-table-body card-table'>")
    truncated = PAGE[:last_block] + PAGE[PAGE.index("<div class='pagination'>", last_block):]

    with pytest.raises(ValueError, match="entry count does not match the page"):
        parse_register_page(truncated)


def test_a_block_with_no_registration_number_is_skipped_and_counted(caplog):
    caplog.set_level(logging.WARNING)
    named_beta = "<div class='card-view'><div class='title'><span>Name</span></div><div class='value'><span>Example Beta Trust</span></div></div>"
    html = PAGE.replace("<div class='card-view'><div class='title'><span>Registration No.</span></div><div class='value'><span>IN/AIF3/23-24/0078</span></div></div>", "").replace(
        "<div class='card-table-left'><div class='card-view'><div class='title'><span>Registration No.",
        "<div class='card-table-left'>" + named_beta + "<div class='card-view'><div class='title'><span>Registration No.", 1)

    rows, _ = parse_register_page(html)

    assert [r.reg_no for r in rows] == ["IN/AIF2/24-25/0076", "IN/AIF1/25-26/0077", "IN/AIF2/22-23/0079", "IN/AIF1/21-22/0080"]
    assert rows[1].name == "Example Beta Trust"
    assert any("no registration number" in message for message in caplog.messages)


def test_too_many_unusable_blocks_still_fail():
    html = PAGE.replace("<div class='title'><span>Name</span></div>", "<div class='title'><span>Other</span></div>")

    with pytest.raises(ValueError, match="no name"):
        parse_register_page(html)


def test_an_unknown_card_does_not_run_into_the_registration_number():
    html = PAGE.replace("<span>IN/AIF2/24-25/0076</span></div></div>",
                        "<span>IN/AIF2/24-25/0076</span></div></div><div class='card-view'><div class='title'><span>Category</span></div>"
                        "<div class='value'><span>Category II (Angel Fund), &amp; others</span></div></div>")

    rows, _ = parse_register_page(html)

    assert rows[0].reg_no == "IN/AIF2/24-25/0076" and len(rows) == 4


def test_a_page_that_fails_to_parse_marks_the_job_attention_and_the_other_kinds_still_run(db_session, capsys, monkeypatch):
    job = _job()

    calls = []

    async def fake_fetch(kind, client):
        calls.append(kind)
        if kind == "pms":
            raise ValueError("SEBI register entry count does not match the page.")
        return []

    monkeypatch.setattr(job, "fetch_kind", fake_fetch)
    monkeypatch.setattr(job.asyncio, "sleep", AsyncMock())

    asyncio.run(job.main_async(db_session))

    out = capsys.readouterr().out
    assert calls == ["rta", "ria", "pms", "aif", "broker"]
    assert 'SEBI_REGISTER_SHORT_ALERT kind=pms reason=fetch_failed detail="SEBI register entry count does not match the page."' in out


def test_a_network_error_is_also_reported_not_raised(db_session, capsys, monkeypatch):
    job = _job()

    async def fake_fetch(kind, client):
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(job, "fetch_kind", fake_fetch)
    monkeypatch.setattr(job.asyncio, "sleep", AsyncMock())

    asyncio.run(job.main_async(db_session))

    assert capsys.readouterr().out.count("reason=fetch_failed") == 5
