import asyncio
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from app.models.app_settings import AppSetting
from app.models.contacts import IntermediaryRegister
from app.services.contacts.register_copy import (
    REGISTER_KINDS, RegisterRow, apply_kind, fetch_kind, parse_register_page,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "contacts"
NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize(("kind", "page", "more"), [("ria", 1, True), ("ria", 2, True), ("rta", 1, True), ("rta", 2, False)])
def test_parse_page_reads_rows_and_next(kind, page, more):
    rows, has_next = parse_register_page((FIXTURES / f"sebi_{kind}_page{page}.html").read_text())
    assert len(rows) == 25 and has_next is more
    first = (page - 1) * 25 + 1
    prefix = "INA" if kind == "ria" else "INR"
    assert rows[0].reg_no == f"{prefix}{first:09d}"
    assert rows[0].name == f"Example {kind.upper()} {first:02d}"
    assert rows[0].email == f"contact{first}@{kind}.example"
    assert rows[0].phone == "9000000001" and rows[0].address == f"Office {first}, Example Road"
    assert rows[0].contact_person == f"Example Person {first}"
    assert rows[0].valid_from == date(2020, 12, 1)
    assert rows[0].valid_to == (None if first == 1 else date(2099, 11, 30))


def test_missing_labels_are_none_and_nested_values_are_joined():
    html = '<p>1 to 1 of 1 records</p><div><b>Name:</b><span>Example <em>Adviser</em></span><b>Registration No.:</b><span>INA000000001</span></div>'
    rows, more = parse_register_page(html)
    assert rows == [RegisterRow(reg_no="INA000000001", name="Example Adviser")]
    assert more is False


def test_pagination_footer_is_not_part_of_the_last_field():
    html = (FIXTURES / "sebi_rta_page2.html").read_text().replace("</body>", '<nav>Previous 1 2 Next</nav></body>')
    rows, more = parse_register_page(html)
    assert len(rows) == 25 and more is False
    assert rows[-1].valid_to == date(2099, 11, 30)


@pytest.mark.parametrize("html", [
    "<html>Service unavailable</html>",
    "<p>1 to 25 of 25 records</p><b>Name</b>Example<b>Registration No.</b>INA000000001",
    "<p>1 to 1 of 1 records</p><b>Name</b>Example<b>Registration No.</b>INA000000001<b>Validity</b>unknown format",
])
def test_malformed_pages_fail_closed(html):
    with pytest.raises(ValueError):
        parse_register_page(html)


def _seed(db, count):
    db.add_all([IntermediaryRegister(reg_no=f"INA{i:09d}", kind="ria", name=f"Old {i}", synced_at=NOW) for i in range(count)])
    db.commit()


def test_short_list_alerts_and_writes_nothing(db_session, capsys):
    _seed(db_session, 100)
    rows = [RegisterRow(reg_no=f"INA{i:09d}", name=f"New {i}") for i in range(10)]
    result = apply_kind(db_session, "ria", rows, now=NOW)
    assert (result.written, result.skipped_short, result.count, result.last_count) == (0, True, 10, 100)
    assert capsys.readouterr().out.strip() == "SEBI_REGISTER_SHORT_ALERT kind=ria count=10 last=100"
    assert not db_session.dirty and not db_session.new
    assert db_session.get(IntermediaryRegister, "INA000000000").name == "Old 0"


def test_empty_list_alerts(db_session, capsys):
    result = apply_kind(db_session, "ria", [], now=NOW)
    assert result.skipped_short and result.written == 0
    assert capsys.readouterr().out.strip() == "SEBI_REGISTER_SHORT_ALERT kind=ria count=0 last=0"


def test_full_list_keeps_missing_rows(db_session):
    _seed(db_session, 5)
    result = apply_kind(db_session, "ria", [RegisterRow(reg_no=f"INA{i:09d}", name=f"New {i}") for i in range(1, 6)], now=NOW)
    assert result.written == 5 and result.skipped_short is False
    assert db_session.query(IntermediaryRegister).count() == 6
    assert db_session.get(IntermediaryRegister, "INA000000000").name == "Old 0"
    assert db_session.get(IntermediaryRegister, "INA000000001").name == "New 1"


def test_short_threshold_comes_from_settings(db_session):
    _seed(db_session, 10)
    db_session.add(AppSetting(key="contacts.register_short_pct", value=50, effective_from=date(2026, 1, 1), approved_by="test-owner"))
    db_session.commit()
    result = apply_kind(db_session, "ria", [RegisterRow(reg_no=f"INA{i:09d}", name=f"New {i}") for i in range(5)], now=NOW)
    assert result.written == 5 and not result.skipped_short


def test_fetch_waits_between_requests():
    first_url = "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13"
    ajax_url = "https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp"
    first = (FIXTURES / "sebi_ria_page1.html").read_text()
    second = (FIXTURES / "sebi_ria_page2.html").read_text()
    last = '<p>51 to 51 of 51 records</p><b>Name</b>Example RIA 51<b>Registration No.</b>INA000000051'
    client = AsyncMock()
    client.get.return_value = httpx.Response(200, text=first, request=httpx.Request("GET", first_url))
    client.post.side_effect = [httpx.Response(200, text=html, request=httpx.Request("POST", ajax_url)) for html in (second, last)]
    sleep = AsyncMock()
    rows = asyncio.run(fetch_kind("ria", client, sleep=sleep))
    assert len(rows) == 51
    assert [call.args[0] for call in sleep.await_args_list] == [3, 3]
    client.get.assert_awaited_once_with(first_url)
    for page, call in enumerate(client.post.await_args_list, start=1):
        assert call.args == (ajax_url,)
        assert call.kwargs["headers"] == {"Referer": first_url}
        assert call.kwargs["data"] == {
            "nextValue": str(page), "next": "n", "intmId": "13", "contPer": "", "name": "", "regNo": "",
            "email": "", "location": "", "exchange": "", "affiliate": "", "alp": "", "language": "2",
            "model": "", "esgCategory": "", "doDirect": str(page), "intmIds": "",
        }


def test_brokers_read_all_equity_lists_and_deduplicate():
    client = AsyncMock()
    html = '<p>1 to 1 of 1 records</p><b>Name</b>Example Broker<b>Registration No.</b>INZ000000001'
    client.get.return_value = httpx.Response(200, text=html, request=httpx.Request("GET", "https://www.sebi.gov.in/"))
    sleep = AsyncMock()
    rows = asyncio.run(fetch_kind("broker", client, sleep=sleep))
    assert len(rows) == 1
    assert [int(httpx.URL(call.args[0]).params["intmId"]) for call in client.get.await_args_list] == [30, 31, 32, 37, 38, 2]
    assert sleep.await_count == 5
    assert REGISTER_KINDS == {"rta": 10, "ria": 13, "pms": 33, "aif": 16, "broker": 30}
