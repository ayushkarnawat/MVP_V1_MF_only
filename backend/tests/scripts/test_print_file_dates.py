from datetime import date
from io import BytesIO

import pytest
from openpyxl import Workbook

from scripts.audit_pipelines.print_file_dates import check, dates_in


@pytest.mark.parametrize("text", [
    "Monthly Portfolio Statement as on November 30, 2026", "as on 30th November 2026", "30-Nov-2026",
    "30/11/2026", "2026-11-30", "Portfolio as on 30-11-2026"])
def test_dates_in_reads_each_printed_form(text):
    assert dates_in(text) == {date(2026, 11, 30)}


def _book(title):
    book = Workbook()
    sheet = book.active
    sheet.append([title])
    sheet.append(["Name of the Instrument", "ISIN", "Quantity", "Market Value (Rs. in Lakhs)", "% to NAV"])
    sheet.append(["Equity & Equity related"])
    sheet.append(["HDFC Bank Limited", "INE040A01034", 100, 50, 100])
    out = BytesIO()
    book.save(out)
    return out.getvalue()


@pytest.mark.parametrize("title, state", [
    ("Monthly Portfolio Statement as on November 30, 2026", "OK"),
    ("Monthly Portfolio Statement as on October 31, 2026", "WRONG"),
    ("Fortnightly Portfolio Statement as on November 30, 2026", "FORTNIGHTLY"),
    ("Monthly Portfolio Statement", "NO-DATE")])
def test_check_names_the_problem(title, state):
    assert check(_book(title), date(2026, 11, 30))[0] == state
