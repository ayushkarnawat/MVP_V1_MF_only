"""Debt figures from verified factsheet labels; durations are stored in years."""
from dataclasses import dataclass
from decimal import Decimal
import re

from app.services.analytics.fund_manager_layouts import (
    _absl_scheme_heading, _axis_nov2026_heading, _brand_line_heading, _canara_heading,
    _dsp_heading, _groww_heading,
)


@dataclass(frozen=True)
class DebtReading:
    heading: str
    ytm: Decimal | None
    modified_duration: Decimal | None
    macaulay_duration: Decimal | None
    average_maturity: Decimal | None
    page: int
    source_file: str = ""


_HEADINGS = {
    "abakkus": lambda p: _brand_line_heading(p, "Abakkus "),
    "absl": _absl_scheme_heading,
    # Falls back to the pre-Nov 2026 upper-case "AXIS ..." title itself.
    "axis": _axis_nov2026_heading,
    "canara": _canara_heading,
    "capitalmind": lambda p: _brand_line_heading(p, "Capitalmind "),
    "dsp": _dsp_heading,
    "groww": _groww_heading,
}
_NUMBER = r"(\d+(?:\.\d+)?)"


def _label_value(page: str, label: str) -> Decimal | None:
    # A complete labelled row only: do not read prose, holdings or NA's next row.
    # Real PDF text ends lines with "\r\n" (pypdfium2), so "\r" counts as line-end space.
    # Axis (Nov 2026) numbers the rows without a dot and puts the unit in brackets:
    # "2 Average Maturity (days): 29".
    match = re.search(
        rf"^[ \t]*(?:\d+\.[ \t]*|\d+[ \t]+)?{label}[ \t]*[*#@]*[ \t]*"
        rf"(?:\((years|days|%)\))?[ \t]*:?[ \t]*(?:\r?\n[ \t]*)?"
        rf"{_NUMBER}[ \t]*(%|days?|years?)?[ \t]*[*#@]*[ \t\r]*$",
        page, re.M | re.I,
    )
    if match is None:
        return None
    value = Decimal(match[2])
    unit = (match[3] or match[1] or "").lower()
    return value / Decimal(365) if unit in {"day", "days"} else value


def read_debt_numbers(layout: str, pages: list[str], boxes=None) -> list[DebtReading]:
    layout = "absl" if layout == "absl_september" else layout
    heading_reader = _HEADINGS.get(layout)
    if heading_reader is None:
        return []
    readings = []
    for index, page in enumerate(pages):
        heading = heading_reader(page)
        if not heading:
            continue
        if layout == "groww":
            table = re.search(
                rf"^Modified Duration Average Maturity Macaulay Duration Annualized YTM\s*\n"
                rf"{_NUMBER}[ \t]+{_NUMBER}[ \t]+{_NUMBER}[ \t]+{_NUMBER}%[ \t]*$",
                page, re.M,
            )
            if table is None:
                continue
            modified, maturity, macaulay, ytm = map(Decimal, table.groups())
        else:
            ytm_label = {
                # Nov 2026: "6 Yield to Maturity (%) 7.11" (also prints a separate
                # "Annualized Portfolio Yield", which is not the YTM).
                "axis": r"(?:Annualised Portfolio YTM|Yield to Maturity)",
                "canara": r"Annualised Portfolio YTM",
                "dsp": r"PORTFOLIO YTM",
            }.get(layout, r"(?:Yield to Maturity|YTM)")
            ytm = _label_value(page, ytm_label)
            modified = _label_value(page, r"Modified Duration")
            macaulay = _label_value(page, r"PORTFOLIO MACAULAY\s+DURATION" if layout == "dsp" else r"Macaulay Duration")
            maturity = _label_value(page, r"(?:RESIDUAL MATURITY|Average Maturity)" if layout == "axis" else r"Average Maturity")
        if all(value is None for value in (ytm, modified, macaulay, maturity)):
            continue
        page_number = getattr(pages, "page_numbers", range(1, len(pages) + 1))[index]
        source_file = getattr(pages, "source_files", [""] * len(pages))[index]
        readings.append(DebtReading(heading, ytm, modified, macaulay, maturity, page_number, source_file))
    return readings
