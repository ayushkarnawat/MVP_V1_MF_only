"""Six real RBI SGB premature-redemption notices (trimmed to the notice table, 2026): the parser must read each."""
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.metals.anchors import parse_notice

FIX = Path(__file__).resolve().parents[2] / "fixtures" / "gre" / "rbi_notices"
CASES = [
    ("rbi_62796.html", date(2026, 5, 25), [date(2026, 5, 20), date(2026, 5, 21), date(2026, 5, 22)], "15840"),
    ("rbi_63381.html", date(2026, 8, 17), [date(2026, 8, 12), date(2026, 8, 13), date(2026, 8, 14)], "15295"),
    ("rbi_63549.html", date(2026, 9, 9), [date(2026, 9, 4), date(2026, 9, 7), date(2026, 9, 8)], "15355"),
    ("rbi_64030.html", date(2026, 11, 25), [date(2026, 11, 19), date(2026, 11, 20), date(2026, 11, 23)], "12612"),
    ("rbi_64127.html", date(2026, 12, 7), [date(2026, 12, 2), date(2026, 12, 3), date(2026, 12, 4)], "12613"),
    ("rbi_64144.html", date(2026, 12, 8), [date(2026, 12, 3), date(2026, 12, 4), date(2026, 12, 7)], "12746"),
]


@pytest.mark.parametrize("name,due,window,price", CASES)
def test_real_notice_parses(name, due, window, price):
    (a,) = parse_notice((FIX / name).read_text(encoding="utf-8"))
    assert a.anchor_date == due
    assert list(a.window_dates) == window
    assert a.price_per_g_999 == Decimal(price)
    assert a.kind == "sgb_premature_redemption"
