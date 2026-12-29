from datetime import date
from decimal import Decimal

import pytest

from app.services.mira.money_text import day, percent, rupees, show


@pytest.mark.parametrize("value,text", [
    ("142000", "₹1,42,000"), ("0", "₹0"), ("999", "₹999"), ("1000", "₹1,000"), ("100000", "₹1,00,000"),
    ("-86400.50", "−₹86,400.50"), ("12345678.9", "₹1,23,45,678.90"), ("-0.001", "₹0"), ("0.995", "₹1")])
def test_rupees(value, text):
    assert rupees(value) == text


def test_percent_day_and_show():
    assert (percent("14.249"), percent(Decimal("-3.05")), percent("-0.01")) == ("14.2%", "−3.1%", "0.0%")
    assert (day(date(2026, 12, 24), "en"), day(date(2026, 12, 24), "hi", year=False)) == ("24 December 2026", "24 दिसंबर")
    assert (show("2026-12-24", "date", "en"), show("12", "count", "en"), show("5", "inr", "hi")) == ("24 December 2026", "12", "₹5")
