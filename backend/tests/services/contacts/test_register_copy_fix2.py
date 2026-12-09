"""Fix round 2 (9 Dec 2026): sebi-register-weekly failed on 5 Dec with 'SEBI register entry has no name.'

Reproduced live on 9 Dec (intmId=10, first page): sebi.gov.in now shows a search form above the records whose
'Registration No.' label (with ':' and an empty input) was read as a record with no name. The parser now ignores
a block whose registration number is not a registration number, skips and counts a real record with no name, and
fails only when an implausible share of a page has no name."""
import logging
from pathlib import Path

import pytest

from app.services.contacts.register_copy import parse_register_page

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "contacts"
PAGE = (FIXTURES / "sebi_rta_search_form_2026-12.html").read_text(encoding="utf-8")


def _entry(name, reg_no):
    return (f'<div><span>Name</span><span>{name}</span></div>' if name is not None else '') + (
        f'<div><span>Registration No.</span><span>{reg_no}</span></div>')


def test_the_search_form_above_the_records_is_not_a_record():
    rows, more = parse_register_page(PAGE)

    assert len(rows) == 25 and more is True
    assert rows[0].reg_no == "INR000000001" and rows[0].name == "Example RTA 01"
    assert rows[-1].reg_no == "INR000000025" and rows[-1].email == "contact25@rta.example"


def test_one_nameless_record_is_skipped_counted_and_warned(caplog):
    html = "<p>1 to 3 of 3 records</p>" + _entry("Alpha", "INR000000001") + "<div><span>Name</span><span></span></div>" + (
        _entry(None, "INR000000002")) + _entry("Gamma", "INR000000003")
    caplog.set_level(logging.WARNING)

    rows, _ = parse_register_page(html)

    assert [r.reg_no for r in rows] == ["INR000000001", "INR000000003"]
    assert "SEBI register: 1 of 3 entries on this page have no name; skipped: INR000000002" in caplog.messages


def test_a_page_where_many_records_have_no_name_still_fails():
    html = "<p>1 to 4 of 4 records</p>" + "".join(
        "<div><span>Name</span><span></span></div>" + _entry(None, f"INR00000000{i}") for i in range(1, 3)) + (
        _entry("Gamma", "INR000000003") + _entry("Delta", "INR000000004"))

    with pytest.raises(ValueError, match="no name"):
        parse_register_page(html)


def test_an_empty_row_with_neither_name_nor_number_is_ignored():
    html = "<p>1 to 1 of 1 records</p><div><span>Name</span></div><div><span>Registration No.</span></div>" + (
        _entry("Alpha", "INA000000001"))

    rows, _ = parse_register_page(html)

    assert [r.reg_no for r in rows] == ["INA000000001"]


def test_slashed_aif_style_registration_numbers_still_count_as_numbers():
    html = "<p>1 to 1 of 1 records</p>" + _entry("Example AIF", "IN/AIF3/24-25/1234")

    rows, _ = parse_register_page(html)

    assert rows[0].reg_no == "IN/AIF3/24-25/1234"


# Also seen live on 9 Dec 2026, once the search form was skipped: the validity value swallowed what follows it,
# so every page failed 'Unrecognised SEBI validity range'. PMS records carry a 'Website' line, brokers one
# 'Exchange Name' line per exchange, and the last record on every page runs into the page numbers and the
# site's login box.
_TAIL = '<ul class="pagination"><li>1</li><li>2</li><li>3</li><li></li></ul><div>× Intermediaries Details × Login Remember me</div>'


def _card(name, reg_no, validity, *extra):
    cells = [("Name", name), ("Registration No.", reg_no), ("Validity", validity), *extra]
    return "".join(f'<div class="card-view"><div class="title"><span>{label}</span></div><div class="value"><span>{value}</span></div></div>'
                   for label, value in cells)


def test_validity_stops_at_website_exchange_lines_and_the_page_tail():
    html = "<p>1 to 3 of 3 records</p>" + _card("Example PMS", "INP000000001", "Sep 25, 2014 - Perpetual", ("Website", "https://pms.example/")) + (
        _card("Example Broker", "INZ000000002", "Apr 10, 2012 - Perpetual", ("Exchange Name", "NSE Clearing Limited"),
              ("Exchange Name", "BOMBAY STOCK EXCHANGE LIMITED"))) + (
        _card("Example RTA", "INR000000003", "Jul 10, 2026 - Perpetual")) + _TAIL

    rows, _ = parse_register_page(html)

    from datetime import date
    assert [(r.reg_no, r.valid_from, r.valid_to) for r in rows] == [
        ("INP000000001", date(2014, 9, 25), None),
        ("INZ000000002", date(2012, 4, 10), None),
        ("INR000000003", date(2026, 7, 10), None),
    ]


def test_a_validity_range_followed_by_page_text_keeps_both_dates():
    html = "<p>1 to 1 of 1 records</p>" + _card("Example RIA", "INA000000001", "01-Dec-2020 to 30-Nov-2099") + _TAIL

    rows, _ = parse_register_page(html)

    from datetime import date
    assert (rows[0].valid_from, rows[0].valid_to) == (date(2020, 12, 1), date(2099, 11, 30))


def test_validity_text_that_does_not_start_with_a_date_still_fails():
    html = "<p>1 to 1 of 1 records</p>" + _card("Example RIA", "INA000000001", "valid until further notice")

    with pytest.raises(ValueError):
        parse_register_page(html)


def test_a_broker_trade_name_line_is_not_glued_onto_the_name():
    html = "<p>1 to 1 of 1 records</p>" + _card("1FC SECURITIES PRIVATE LIMITED", "INZ000000001", "Apr 10, 2012 - Perpetual").replace(
        '<div class="card-view"><div class="title"><span>Registration No.',
        '<div class="card-view"><div class="title"><span>Trade Name</span></div><div class="value"><span>1FC SECURITIES</span></div></div>'
        '<div class="card-view"><div class="title"><span>Registration No.', 1)

    rows, _ = parse_register_page(html)

    assert rows[0].name == "1FC SECURITIES PRIVATE LIMITED"
