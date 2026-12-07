"""Invented households, independent literal exposures, fixed clock."""
from datetime import date, datetime, timezone

NOW = datetime(2026, 12, 7, 6, tzinfo=timezone.utc)
AS_OF = date(2026, 11, 30)
ISINS = ("INE000000001", "INE000000002", "INE000000003")
CANDIDATE = ("40", "35", "24.8")
HOUSEHOLDS = (
    ("Example Asha", ("10", "20", "30")),
    ("Example Bela", ("0", "0", "0")),
    ("Example Chara", ("60", "40", "0")),
    ("Example Daya", ("40", "35", "24.8")),
    ("Example Esha", ("1.234", "2.345", "3.456")),
    ("Example Fara", ("100", "0", "0")),
    ("Example Gita", ("0", "100", "0")),
    ("Example Hema", ("0", "0", "100")),
    ("Example Ila", ("39.9", "34.9", "25")),
    ("Example Jaya", None),
)
APPROVED_TEXT = "**See how this fund fits what you already own.**\nTo show this, Unifolio compares this fund's stocks with the funds in your uploaded statements. It uses only data already in your account. Nothing is shared with the fund house or anyone else. You can turn this off at any time in Profile.\n[Show me]  [Not now]"
