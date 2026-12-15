"""Real RBI SGB redemption-price notices (public pages, trimmed to the notice table): the parser must read each.

The 15 Dec 2026 staging run of sgb-notices-weekly (--from 2025-06-01) failed on wording the first six fixtures
did not cover. The rbi_6xxxx files added then are the pages fetched from rbi.org.in that day:
- "closing gold price" instead of "closing price of gold" (60585, 60636, 61165; 2025 notices);
- a holiday aside after the due date: "(March 08 being holiday)", "(October 20, 2026, being a holiday)",
  "2026(February 14 being holiday)" with no space (61165, 62217, 62345, 63184, 63307, 63822);
- two tranches in one price sentence: "due on March 07, 2026 and March 09, 2026, shall be" (62345, 63184);
- final redemption on a weekly window: "for the final redemption due on July 28, 2025, ... for the week
  July 21- 25, 2025" (60904);
- the half-yearly redemption calendar (63416), which has no price and is not a price notice.
"""
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.metals.anchors import NoticeFormatError, parse_notice

FIX = Path(__file__).resolve().parents[2] / "fixtures" / "gre" / "rbi_notices"
PRE, FINAL = "sgb_premature_redemption", "sgb_final_redemption"


def d(*parts):
    return date(*parts)


CASES = [
    ("rbi_62796.html", d(2026, 5, 25), [d(2026, 5, 20), d(2026, 5, 21), d(2026, 5, 22)], "15840", PRE),
    ("rbi_63381.html", d(2026, 8, 17), [d(2026, 8, 12), d(2026, 8, 13), d(2026, 8, 14)], "15295", PRE),
    ("rbi_63549.html", d(2026, 9, 9), [d(2026, 9, 4), d(2026, 9, 7), d(2026, 9, 8)], "15355", PRE),
    ("rbi_64030.html", d(2026, 11, 25), [d(2026, 11, 19), d(2026, 11, 20), d(2026, 11, 23)], "12612", PRE),
    ("rbi_64127.html", d(2026, 12, 7), [d(2026, 12, 2), d(2026, 12, 3), d(2026, 12, 4)], "12613", PRE),
    ("rbi_64144.html", d(2026, 12, 8), [d(2026, 12, 3), d(2026, 12, 4), d(2026, 12, 7)], "12746", PRE),
    # Added 15 Dec 2026 (the staging failure).
    ("rbi_60585.html", d(2025, 6, 4), [d(2025, 5, 30), d(2025, 6, 2), d(2025, 6, 3)], "9630", PRE),
    ("rbi_60636.html", d(2025, 6, 11), [d(2025, 6, 6), d(2025, 6, 9), d(2025, 6, 10)], "9646", PRE),
    ("rbi_60904.html", d(2025, 7, 28), [d(2025, 7, 21), d(2025, 7, 22), d(2025, 7, 23), d(2025, 7, 24),
                                        d(2025, 7, 25)], "9924", FINAL),
    ("rbi_61165.html", d(2025, 9, 6), [d(2025, 9, 3), d(2025, 9, 4), d(2025, 9, 5)], "10610", PRE),
    ("rbi_62201.html", d(2026, 2, 11), [d(2026, 2, 6), d(2026, 2, 9), d(2026, 2, 10)], "15440", PRE),
    ("rbi_62217.html", d(2026, 2, 13), [d(2026, 2, 10), d(2026, 2, 11), d(2026, 2, 12)], "15641", PRE),
    ("rbi_62345.html", d(2026, 3, 7), [d(2026, 3, 4), d(2026, 3, 5), d(2026, 3, 6)], "16063", PRE),
    ("rbi_63184.html", d(2026, 7, 18), [d(2026, 7, 15), d(2026, 7, 16), d(2026, 7, 17)], "14158", PRE),
    ("rbi_63307.html", d(2026, 8, 7), [d(2026, 8, 4), d(2026, 8, 5), d(2026, 8, 6)], "14564", PRE),
    ("rbi_63822.html", d(2026, 10, 19), [d(2026, 10, 14), d(2026, 10, 15), d(2026, 10, 16)], "14614", PRE),
    ("rbi_63847.html", d(2026, 10, 23), [d(2026, 10, 19), d(2026, 10, 21), d(2026, 10, 22)], "14425", FINAL),
    ("rbi_63996.html", d(2026, 11, 19), [d(2026, 11, 16), d(2026, 11, 17), d(2026, 11, 18)], "13345", PRE),
    ("rbi_64084.html", d(2026, 12, 1), [d(2026, 11, 26), d(2026, 11, 27), d(2026, 11, 30)], "12469", PRE),
    ("rbi_64161.html", d(2026, 12, 10), [d(2026, 12, 7), d(2026, 12, 8), d(2026, 12, 9)], "12887", PRE),
    ("rbi_64174.html", d(2026, 12, 11), [d(2026, 12, 8), d(2026, 12, 9), d(2026, 12, 10)], "12894", PRE),
]


def read(name):
    return (FIX / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name,due,window,price,kind", CASES)
def test_real_notice_parses(name, due, window, price, kind):
    (a,) = parse_notice(read(name))
    assert a.anchor_date == due
    assert list(a.window_dates) == window
    assert a.price_per_g_999 == Decimal(price)
    assert a.kind == kind


def test_redemption_calendar_is_not_a_price_notice():
    with pytest.raises(NoticeFormatError):
        parse_notice(read("rbi_63416.html"))


def test_calendar_title_is_not_crawled():
    from scripts.jobs.load_sgb_notices import _SgbListing
    html = ("<a href='BS_PressReleaseDisplay.aspx?prid=63416'>Sovereign Gold Bond (SGB) Scheme Calendar for "
            "premature redemption during October 2026 – March 2027</a>"
            "<a href='BS_PressReleaseDisplay.aspx?prid=64174'>Premature redemption under Sovereign Gold Bond (SGB) "
            "Scheme - Redemption Price for premature redemption of SGB 2019-20 Series I due on December 11, 2026</a>")
    parser = _SgbListing()
    parser.feed(html)
    parser.close()
    assert parser.prids == {64174}


# Negative cases: each is a real notice with one thing broken. None may produce a guessed anchor.
SAMPLE = "rbi_62345.html"


@pytest.mark.parametrize("old,new", [
    # Window dates after the redemption date.
    ("March 04, March 05, and March 06, 2026", "March 08, March 09, and March 10, 2026"),
    # "Three business days" but four dates listed.
    ("March 04, March 05, and March 06, 2026", "March 03, March 04, March 05, and March 06, 2026"),
    # Window words RBI has never used.
    ("for the three business days i.e., March 04, March 05, and March 06, 2026",
     "over a period beginning March 04 and ending March 06, 2026"),
    # A parenthesis that is not a holiday aside is not dropped, so the price sentence no longer reads.
    ("(March 08 being holiday) and March 09, 2026, shall", "(see annex) and March 09, 2026, shall"),
    # No price at all.
    ("₹16,063/-", "the amount"),
])
def test_broken_real_notice_is_refused(old, new):
    html = read(SAMPLE)
    assert old in html
    with pytest.raises(NoticeFormatError):
        parse_notice(html.replace(old, new, 1))


def test_week_window_must_be_monday_to_friday():
    html = read("rbi_60904.html")
    assert "July 21- 25, 2025" in html
    with pytest.raises(NoticeFormatError):
        parse_notice(html.replace("July 21- 25, 2025", "July 22- 26, 2025"))  # Tuesday to Saturday


def test_yearless_dates_roll_back_across_new_year():
    html = ("<p>Redemption due on January 05, 2026.</p><p>The redemption price shall be Rs 10,000 per gram, based "
            "on the simple average of closing price of gold for the three business days i.e., December 31, "
            "January 01, and January 02, 2026.</p>")
    (a,) = parse_notice(html)
    assert a.window_dates == (d(2025, 12, 31), d(2026, 1, 1), d(2026, 1, 2))
