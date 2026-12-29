import pytest

from app.services.analytics.fund_manager_layouts import _sundaram_heading, sundaram_managers


@pytest.mark.parametrize("title, expected", [
    ("Sundaram Dynamic Asset Allocation Fund\n(Formerly Sundaram Balanced Advantage Fund)",
     "Sundaram Dynamic Asset Allocation Fund"),
    ("Sundaram Short Term Fund (Formerly Sundaram\nShort Duration Fund)", "Sundaram Short Term Fund"),
    ("Sundaram Mid Cap Fund", "Sundaram Mid Cap Fund"),
])
def test_heading_is_the_current_name(title, expected):
    assert _sundaram_heading(f"trade.\n{title}\nType Of Scheme: An open ended scheme") == expected


def test_start_dates_follow_the_printed_ordinal():
    page = ("Name of Fund Managers:\n• I. Asha Rao\n• II. Vikram Sen\n• III. Neel Das (Overseas)\n"
            "Total Experience: (I) 20 Yrs\nManaging Since: (I & II) 27 Feb 2026; (III) 10\nDec 2025\nMinimum Investment")
    assert [m["since_raw"] for m in sundaram_managers(page)] == ["27 Feb 2026", "27 Feb 2026", "10 Dec 2025"]
