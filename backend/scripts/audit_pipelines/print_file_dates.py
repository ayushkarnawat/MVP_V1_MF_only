"""Print the date written inside each by-hand holdings workbook. Read-only: no database, no network, nothing saved.

    python scripts/audit_pipelines/print_file_dates.py <folder> 2026-11-30

One line per workbook (ZIP members too): OK (the expected date is printed above the table), WRONG (only other
dates are), FORTNIGHTLY, NO-DATE (a person opens it) or UNREADABLE. Exits 1 unless every file is OK. Needed for
Release 1 because the importer trusts --as-of until the date check of Release 2 (R2-1) is live.
"""
import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.services.analytics import portfolio_disclosure_parsing as parsing

_MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_DATE = re.compile(
    rf"(?P<y1>20\d\d)-(?P<m1>\d\d)-(?P<d1>\d\d)"
    rf"|(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?[\s\-,]*(?P<m2>{_MONTH})[\s\-,]*(?P<y2>20\d\d)"
    rf"|(?P<m3>{_MONTH})[\s\-]*(?P<d3>\d{{1,2}})(?:st|nd|rd|th)?[\s,\-]+(?P<y3>20\d\d)"
    rf"|(?P<d4>\d{{1,2}})[/.\-](?P<m4>\d{{1,2}})[/.\-](?P<y4>20\d\d)", re.I)


def dates_in(text: str) -> set[date]:
    found = set()
    for match in _DATE.finditer(text):
        for n in "1234":
            if match[f"y{n}"]:
                month = match[f"m{n}"]
                number = int(month) if month.isdigit() else _MONTHS[month[:3].lower()]
                try:
                    found.add(date(int(match[f"y{n}"]), number, int(match[f"d{n}"])))
                except ValueError:
                    pass
    return found


def check(data: bytes, expected: date) -> tuple[str, str]:
    read = parsing._read_xlsx_sheets if parsing.sniff_workbook_format(data) == "xlsx" else parsing._read_xls_sheets
    dates: set[date] = set()
    wrong_sheets, fortnightly = [], False
    for name, rows in parsing._logical_sheets(read(data)):
        header = parsing.find_header_row(rows)
        if header is None:
            continue
        above = " | ".join(str(c.date() if isinstance(c, datetime) else c)
                           for row in rows[:header[0] + 1] for c in row if c is not None)
        fortnightly = fortnightly or "fortnightly" in above.lower()
        found = dates_in(above)
        dates |= found
        if found and expected not in found:
            wrong_sheets.append(name)
    seen = ", ".join(str(d) for d in sorted(dates)) or "none"
    if wrong_sheets:
        return "WRONG", f"dates={seen} sheets={wrong_sheets[:3]}"
    if fortnightly:
        return "FORTNIGHTLY", f"dates={seen}"
    return ("OK" if expected in dates else "NO-DATE"), f"dates={seen}"


def main() -> int:
    folder, expected = Path(sys.argv[1]), date.fromisoformat(sys.argv[2])
    counts: dict[str, int] = {}
    for path in sorted(p for p in folder.iterdir() if p.suffix.lower() in (".xls", ".xlsx", ".zip")):
        data = path.read_bytes()
        members = parsing.extract_zip_members(data) if path.suffix.lower() == ".zip" else [(path.name, data)]
        for name, body in members:
            try:
                state, detail = check(body, expected)
            except Exception as exc:  # one bad file must not hide the others
                state, detail = "UNREADABLE", type(exc).__name__
            counts[state] = counts.get(state, 0) + 1
            print(f"{state:<12}{name} {detail}")
    print("TOTAL", " ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "no files")
    return 0 if set(counts) == {"OK"} else 1


if __name__ == "__main__":
    sys.exit(main())
