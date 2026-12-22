# backend/scripts/jobs/import_manual_fund_managers.py
"""Monthly manual import of fund managers for AMCs whose factsheet can't be fetched
automatically (HDFC, Kotak; attribute 04, card 5). Ops downloads the factsheet(s) in a browser
and runs, once per AMC:

    python scripts/jobs/import_manual_fund_managers.py --amc "HDFC Mutual Fund" \
        --pdf HDFC_active_2026-09.pdf --pdf HDFC_passive_2026-09.pdf

Same reader, matcher and month check as the monthly job; rows are marked MANUAL. Prints
matched=N: compare it with last month's number for the AMC (in the ops guide)."""
import argparse
import logging
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.analytics.amfi_factsheet_client import FactsheetPages, _latest_as_on, _parse_managing_since, extract_page_text, extract_page_words, import_pages, import_benchmarks, import_reported_valuation, looks_like_current_factsheet
from app.services.analytics.fund_manager_layouts import LAYOUTS
from app.services.analytics.benchmark_layouts import NEEDS_BOXES as BENCHMARK_NEEDS_BOXES, read_benchmarks
from app.services.analytics.fund_valuation_layouts import NEEDS_BOXES, read_valuation
from app.services.analytics.fund_debt_layouts import read_debt_numbers
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS, ResolverKind, canonical_amc_name


def import_factsheets(db, amc_name: str, files: list[tuple[str, bytes]], *,
                      period: date, today: date, quiet: bool):
    from app.services.analytics.amfi_factsheet_client import (
        _MONTH_END_SLACK, _read_schemes, build_families, match_scheme_families, factsheet_reference_period)
    from app.services.analytics.portfolio_disclosure_client import _filename_as_of_date
    from app.services.analytics.portfolio_disclosure_manual import FileOutcome, ManualImportResult
    from app.models.reference import Scheme, SchemeFundManager
    from app.schemas.pipelines import SheetRow, UnmatchedSheet
    amc_name = canonical_amc_name(amc_name)
    entry = AMC_RESOLVERS[amc_name]
    reader = LAYOUTS[entry.layout]
    families = build_families(db.query(Scheme).filter_by(amc_name=amc_name).all())
    result = ManualImportResult()
    accepted = []
    for name, data in files:
        found, origin, other = None, None, None
        code = 'ok'
        try:
            text = extract_page_text(data)
            boxes = extract_page_words(data) if (entry.needs_boxes or entry.layout in NEEDS_BOXES
                                                 or entry.layout in BENCHMARK_NEEDS_BOXES) else [[] for _ in text]
            pages = FactsheetPages(text, boxes, source_files=[name] * len(text))
            readings = [(i, page) for i, text in enumerate(pages)
                        for page in _read_schemes(reader, text, pages.words[i])]
            if not readings:
                code = 'no_table'
        except Exception:
            code = 'unreadable'
        if code in {'no_table', 'unreadable'}:
            result.outcomes.append(FileOutcome(name, code, code, None, None, None))
            continue
        if not any(match_scheme_families(page, families) for _, page in readings):
            for house in AMC_RESOLVERS:
                if house == amc_name:
                    continue
                others = build_families(db.query(Scheme).filter_by(amc_name=house).all())
                if any(match_scheme_families(page, others) for _, page in readings):
                    code, other = 'wrong_house', house
                    break
        found = _file_as_on(pages, entry, today)
        origin = 'sheet'
        if found is None:
            found, origin = _filename_as_of_date('https://manual.invalid/' + name), 'file_name'
        if code == 'ok':
            # The newest date in a factsheet is often a few days into the next month (NAV, riskometer), so
            # October's file can say 3 November. A month's own file is dated from its last week until the next one's.
            after = period + timedelta(days=1)
            next_end = (after.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            if found is None or not period - _MONTH_END_SLACK <= found < next_end - _MONTH_END_SLACK:
                code = 'wrong_month'
            else:
                found = period
        result.outcomes.append(FileOutcome(name, code, None if code == 'ok' else code, found, origin, other))
        if code != 'ok':
            continue
        accepted.append(pages)
        for i, page in readings:
            matches = match_scheme_families(page, families)
            if not matches:
                result.unmatched.append(UnmatchedSheet(file=name, sheet=str(i + 1)))
            for family, _, _ in matches:
                result.sheets.append(SheetRow(file=name, sheet=str(i + 1), scheme=family.schemes[0].name,
                                              rows=len(page.managers), our_total=None))
    pages = FactsheetPages([p for group in accepted for p in group],
        [words for group in accepted for words in group.words],
        source_files=[name for group in accepted for name in group.source_files],
        page_numbers=[number for group in accepted for number in group.page_numbers])
    if accepted:
        reference = factsheet_reference_period(period)
        result.matched, _ = import_pages(db, amc_name, pages, reader, reference, manual=True)
        readings = read_valuation(entry.layout, pages, pages.words) + read_debt_numbers(entry.layout, pages, pages.words)
        from app.services.analytics.fund_valuation_layouts import ValuationReading
        if quiet and not any(isinstance(reading, ValuationReading) for reading in readings):
            # The shared importer also sends a missing-P/E alert in this case. A check must have no alerts.
            from app.services.analytics.fund_manager_layouts import SchemePage
            from app.services.analytics.portfolio_disclosure_writer import upsert_debt_metric
            for reading in readings:
                for family, method, _ in match_scheme_families(SchemePage(reading.heading, []), families):
                    if method not in {'EXACT', 'ISIN'}:
                        continue
                    for scheme in family.schemes:
                        for metric, value in (('portfolio_ytm', reading.ytm), ('modified_duration', reading.modified_duration),
                                              ('macaulay_duration', reading.macaulay_duration), ('average_maturity', reading.average_maturity)):
                            if value is not None:
                                upsert_debt_metric(db, scheme.id, period, metric, value,
                                                   'factsheet', reading.source_file, reading.page)
        else:
            # Debt numbers carry the date they are true for, like the daily job's; under the 1st of the next
            # month they would win over that month's own holdings file.
            import_reported_valuation(db, amc_name, readings, reference,
                                      debt_periods={name: period for name, _ in files})
        # One benchmark row per fund and no month on it: an older factsheet must not replace a newer one's.
        newer = (db.query(SchemeFundManager.id).join(Scheme, Scheme.id == SchemeFundManager.scheme_id)
                 .filter(Scheme.amc_name == amc_name, SchemeFundManager.reference_period > reference).first())
        if newer is None:
            import_benchmarks(db, amc_name, read_benchmarks(entry.layout, pages, pages.words), today)
    return result


def _file_as_on(pages, entry, today: date) -> date | None:
    if entry.as_on_pattern is None:
        return _latest_as_on(pages, today)
    dates = [_parse_managing_since(match.group(1)) for page in pages
             for match in re.finditer(entry.as_on_pattern, page, re.I)]
    return max((value for value in dates if value is not None and value <= today + timedelta(days=7)), default=None)


def _record_rejection(amc_name: str, reason: str, filename: str) -> None:
    # A rejected file changes nothing, so without this a layout change stays unnoticed until someone reads a log
    # (21 Dec 2026: seven houses were rejected as not_a_factsheet). Nothing here ever raises.
    from app.services.admin import degraded
    degraded.record_degraded("By-hand factsheet import", reason, amc_name, filename)


def run(db, amc_name: str, pdfs: list[Path], today: date,
        this_month_only: bool = False, as_of: date | None = None) -> dict[str, int]:
    amc_name = canonical_amc_name(amc_name)  # a former house name (e.g. "Zerodha Mutual Fund") still works
    entry = AMC_RESOLVERS.get(amc_name)
    if entry is None or (entry.kind is not ResolverKind.MANUAL and not this_month_only):
        sys.exit(f"{amc_name!r} isn't a manual-import AMC; the monthly job handles it.")
    if entry.layout is None:
        sys.exit(f"{amc_name!r} has no factsheet reader; no managers were imported.")
    reader = LAYOUTS[entry.layout]
    needs_boxes = entry.needs_boxes or entry.layout in NEEDS_BOXES or entry.layout in BENCHMARK_NEEDS_BOXES
    pages_per_file = []
    file_dates = []
    needs_warning = False
    for pdf in pdfs:
        pdf_bytes = pdf.read_bytes()
        pages = extract_page_text(pdf_bytes)
        pages = FactsheetPages(pages, extract_page_words(pdf_bytes) if entry.needs_boxes else [[] for _ in pages],
                               source_files=[pdf.name] * len(pages))
        ok, reason = looks_like_current_factsheet(pages, reader, as_of if as_of is not None else today, as_on_pattern=entry.as_on_pattern, min_schemes=entry.min_schemes)
        if not ok:
            # Checked for every file before writing anything, so a wrong file changes nothing.
            _record_rejection(amc_name, reason, pdf.name)
            sys.exit(f"{pdf.name}: {reason} -- download this month's factsheet and run again.")
        file_date = _file_as_on(pages, entry, today)
        if as_of is not None and (file_date is None or (as_of - file_date).days > 45):
            # --as-of may only relax the 45-day age limit for the file's own real-clock date; a caption later
            # than the real today (+7 days) never counts, so a stray future date cannot make an old file look current.
            _record_rejection(amc_name, "stale_month", pdf.name)
            sys.exit(f"{pdf.name}: stale_month (no usable 'as on' date within 45 days of --as-of; a future date is not accepted) -- download this month's factsheet and run again.")
        file_dates.append((pdf.name, file_date))
        if as_of is not None and file_date is not None and (today - file_date).days > 45:
            needs_warning = True
        # Valuation-only geometry is unnecessary for a refused file. Existing
        # positional manager readers still receive boxes during validation.
        if needs_boxes and not entry.needs_boxes:
            pages = FactsheetPages(pages, extract_page_words(pdf_bytes), source_files=pages.source_files)
        pages_per_file.append(pages)
    # One import over every file: a fund printed in both files keeps both files' managers.
    all_pages = [page for pages in pages_per_file for page in pages]
    all_pages = FactsheetPages(all_pages, [words for pages in pages_per_file for words in pages.words],
                               source_files=[source for pages in pages_per_file for source in pages.source_files],
                               page_numbers=[number for pages in pages_per_file for number in pages.page_numbers])
    from app.services.analytics.house_lock import lock_house
    lock_house(db, amc_name)
    matched, unmatched = import_pages(db, amc_name, all_pages, reader, today.replace(day=1), manual=True)
    readings = read_valuation(entry.layout, all_pages, all_pages.words)
    readings += read_debt_numbers(entry.layout, all_pages, all_pages.words)
    # A manager-overridden old file keeps its own month, so its ratios age out under the 75-day rule
    # instead of being relabelled as this month's.
    dated = [file_date for _, file_date in file_dates if file_date is not None]
    valuation_month = min(dated).replace(day=1) if needs_warning and dated else today.replace(day=1)
    import_reported_valuation(db, amc_name, readings, valuation_month,
                              debt_periods={filename: file_date for filename, file_date in file_dates if file_date is not None})
    import_benchmarks(db, amc_name, read_benchmarks(entry.layout, all_pages, all_pages.words), today)
    db.commit()
    for filename, file_date in file_dates:
        print(f"{filename}: as on {file_date.isoformat() if file_date else 'date not found'}")
    if needs_warning:
        print(f"Warning: --as-of {as_of.isoformat()} was needed because the file's own date is more than 45 days before {today.isoformat()}; the data date shown above is unchanged.")
    if this_month_only and entry.kind is not ResolverKind.MANUAL:
        print(f"this-month-only import: {amc_name} stays automatic in the registry; the monthly job will be tried again next month")
    return {"matched": matched, "unmatched": unmatched}


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Import fund managers from downloaded AMC factsheet PDFs.")
    parser.add_argument("--amc", required=True, help='Exact fund-house name, e.g. "HDFC Mutual Fund"')
    parser.add_argument("--pdf", required=True, type=Path, action="append", help="A downloaded factsheet; repeat for HDFC's two files")
    parser.add_argument("--this-month-only", action="store_true", help="Import this month while keeping the fund house automatic in the registry")
    parser.add_argument("--as-of", type=date.fromisoformat, metavar="YYYY-MM-DD", help="Date used only to check whether the factsheet is more than 45 days old")
    args = parser.parse_args()
    with SessionLocal() as db:
        result = run(db, args.amc, args.pdf, date.today(), this_month_only=args.this_month_only, as_of=args.as_of)
    print(f"matched={result['matched']} unmatched={result['unmatched']}")


if __name__ == "__main__":
    main()
