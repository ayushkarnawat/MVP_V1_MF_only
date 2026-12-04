from dataclasses import FrozenInstanceError
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.analytics.amfi_factsheet_client import FactsheetPages
from app.services.analytics.fund_debt_layouts import DebtReading, read_debt_numbers

ROOT = Path(__file__).parents[2] / "fixtures/factsheets"


def _read(layout, fixture):
    texts = (ROOT / fixture).read_text(encoding="utf-8").split("\f")
    pages = FactsheetPages(texts, [[] for _ in texts],
                          source_files=[fixture] * len(texts),
                          page_numbers=list(range(11, 11 + len(texts))))
    return read_debt_numbers(layout, pages)


def _numbers(row):
    return row.ytm, row.modified_duration, row.macaulay_duration, row.average_maturity


def test_fixture_abakkus_known_numbers():
    row, = _read("abakkus", "abakkus.txt")
    # fixtures/factsheets/abakkus.txt:333-335: 48 Days; :337: YTM 6.13.
    assert row.heading == "Abakkus Liquid Fund"
    assert _numbers(row) == (Decimal("6.13"),) + (Decimal(48) / Decimal(365),) * 3
    assert (row.page, row.source_file) == (12, "abakkus.txt")
    with pytest.raises(FrozenInstanceError):
        row.page = 1


def test_fixture_absl_headings_known_numbers():
    # fixtures/factsheets/absl_headings.txt:17-21 and :170-174: all four metrics NA.
    assert _read("absl_september", "absl_headings.txt") == []
    assert _read("absl", "absl_headings.txt") == []


def test_fixture_axis_snapshot_known_numbers():
    rows = _read("axis", "axis_snapshot.txt")
    assert [r.heading for r in rows] == ["AXIS LONG TERM FUND", "AXIS GILT FUND"]
    # fixtures/factsheets/axis_snapshot.txt:23: 28.08; :25: 10.26; :27: 10.65; :47: 7.42%.
    assert _numbers(rows[0]) == tuple(map(Decimal, ("7.42", "10.26", "10.65", "28.08")))
    # fixtures/factsheets/axis_snapshot.txt:86: 17.15; :88: 8.20; :90: 8.50; :127: 7.29%.
    assert _numbers(rows[1]) == tuple(map(Decimal, ("7.29", "8.20", "8.50", "17.15")))


def test_fixture_canara_known_numbers():
    rows = _read("canara", "canara.txt")
    assert [r.heading for r in rows] == ["CANARA ROBECO CONSERVATIVE HYBRID FUND", "CANARA ROBECO BALANCED ADVANTAGE FUND"]
    # fixtures/factsheets/canara.txt:83: 7.03%; :84: 2.05 Years; :85: 3.78; :86: 2.16.
    assert _numbers(rows[0]) == tuple(map(Decimal, ("7.03", "2.05", "2.16", "3.78")))
    # fixtures/factsheets/canara.txt:415: 6.90%; :416: 2.32 Years; :417: 3.05; :418: 2.46.
    assert _numbers(rows[1]) == tuple(map(Decimal, ("6.90", "2.32", "2.46", "3.05")))


def test_fixture_capitalmind_known_numbers():
    row, = _read("capitalmind", "capitalmind.txt")
    # fixtures/factsheets/capitalmind.txt:266-268: 34 days; :271: YTM 6.06% (not yield :270: 6.07%).
    assert row.heading == "Capitalmind Liquid Fund"
    assert _numbers(row) == (Decimal("6.06"),) + (Decimal(34) / Decimal(365),) * 3


def test_fixture_dsp_known_numbers():
    row, = _read("dsp", "dsp.txt")
    # fixtures/factsheets/dsp.txt:352: 3.76; :354: 2.35; :356: portfolio YTM 7.16%; :362: 2.47.
    # :359 is a separately labelled annualised YTM (7.19%); retain the explicit portfolio YTM.
    assert row.heading == "DSP Dynamic Asset Allocation Fund"
    assert _numbers(row) == tuple(map(Decimal, ("7.16", "2.35", "2.47", "3.76")))


def test_fixture_groww_known_numbers():
    row, = _read("groww", "groww.txt")
    # fixtures/factsheets/groww.txt:252 column labels; :253: 0.07 0.07 0.07 5.28%.
    assert row.heading == "GROWW Aggressive Hybrid Fund"
    assert _numbers(row) == tuple(map(Decimal, ("5.28", "0.07", "0.07", "0.07")))


@pytest.mark.parametrize("layout", ["unknown", "invesco", "uti", "hdfc"])
def test_unlabelled_house_returns_empty(layout):
    assert read_debt_numbers(layout, ["Fund\nModified Duration 2.5\nYTM 7.2% "]) == []


@pytest.mark.parametrize("label,field", [("Macaulay Duration", "macaulay_duration"),
    ("Modified Duration", "modified_duration"), ("Average Maturity", "average_maturity"),
    ("Yield to Maturity", "ytm"), ("YTM", "ytm")])
def test_label_variants(label, field):
    row, = read_debt_numbers("abakkus", [f"Abakkus Liquid Fund\n{label} (years): 0.25"])
    assert getattr(row, field) == Decimal("0.25")
    assert row.page == 1 and row.source_file == ""


def test_no_heading_or_no_numeric_value_returns_empty():
    assert read_debt_numbers("canara", ["Modified Duration 2.5 Years"]) == []
    assert read_debt_numbers("abakkus", ["Abakkus Liquid Fund\nYTM: NA\nAverage Maturity: N.A."]) == []
