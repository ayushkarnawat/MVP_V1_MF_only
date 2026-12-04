from datetime import date

import pytest

from app.services.analytics.debt_instruments import (
    instrument_kind,
    parse_maturity,
    prc_cell_to_numbers,
    riskometer_to_number,
)


@pytest.mark.parametrize(
    "name, expected",
    [
        ("5.74% GOI (MD 15/11/2026)", date(2026, 11, 15)),
        ("91 Days Tbill (MD 08/10/2026)", date(2026, 10, 8)),
        ("7.55% REC Ltd. (MD 31/10/2026)", date(2026, 10, 31)),
        ("7.50% Tamil Nadu SDL (24-Apr-2031)", date(2031, 4, 24)),
        ("7.68% IRFC (24/11/2026)", date(2026, 11, 24)),
        ("HDFC Bank Ltd (14/12/2026)", date(2026, 12, 14)),
        ("CD 12-Dec-2026", date(2026, 12, 12)),
        ("7.55% REC Ltd 10 May 2030", date(2030, 5, 10)),
        ("GOI 2033", None),
        ("LIC Housing Finance Ltd - 7.7% - 16/05", None),
        ("Bond 31/02/2026", None),
        ("CD 12-Foo-2026", None),
        ("", None),
    ],
)
def test_parse_maturity_formats(name: str, expected: date | None):
    assert parse_maturity(name) == expected


@pytest.mark.parametrize(
    "name, section, expected",
    [
        ("91 Days Tbill (MD 08/10/2026)", None, "tbill"),
        ("364 Days Treasury Bills", None, "tbill"),
        ("91 Day T-Bill", "Cash & Cash Equivalents", "tbill"),
        ("7.58% Gujarat SDL (MD 29/11/2026)", None, "sdl"),
        ("7.50% Tamil Nadu SDL (24-Apr-2031)", None, "sdl"),
        ("State Development Loan", None, "sdl"),
        ("7.30% Government of India", None, "gsec"),
        ("5.74% GOI (MD 15/11/2026)", None, "gsec"),
        ("7.18% GOI 2033", None, "gsec"),
        ("Punjab National Bank CD", None, "cd"),
        ("Reliance Retail Ventures CP", "Cash & Cash Equivalents", "cp"),
        ("7.55% REC Ltd", None, "bond"),
        ("8.04% Sundaram Finance NCD", None, "ncd"),
        ("Issuer PTC", None, "ptc"),
        ("TREPS", None, "treps"),
        ("Net Receivables / (Payables)", None, "cash"),
        ("Issuer", "Commercial Paper", "cp"),
        ("Issuer", "Certificates of Deposit", "cd"),
        ("Issuer", "Corporate Bonds", "bond"),
        ("Issuer", "Pass Through Certificates", "ptc"),
        ("Issuer", None, "other_debt"),
        ("CDSL Ltd", None, "other_debt"),
    ],
)
def test_instrument_kind_names(name: str, section: str | None, expected: str):
    assert instrument_kind(name, section) == expected


@pytest.mark.parametrize(
    "cell, expected",
    [
        ("A-I", (1, 1)),
        ("B-III", (3, 2)),
        ("C-II", (2, 3)),
        (" b - ii ", (2, 2)),
        ("A-IV", None),
        ("D-I", None),
        ("", None),
    ],
)
def test_prc_cell(cell: str, expected: tuple[int, int] | None):
    assert prc_cell_to_numbers(cell) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Low", 1),
        ("Low to Moderate", 2),
        ("Moderate", 3),
        ("Moderately High", 4),
        ("High", 5),
        ("Very High", 6),
        ("  very   HIGH ", 6),
        ("Unknown", None),
        ("", None),
    ],
)
def test_riskometer_levels(text: str, expected: int | None):
    assert riskometer_to_number(text) == expected
