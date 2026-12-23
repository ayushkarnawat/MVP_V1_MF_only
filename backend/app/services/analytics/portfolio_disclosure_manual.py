"""Human-downloaded portfolio intake; shared parsing/matching/writing pipeline.

The printed sheet date is checked against --as-of or the outer filename. Dates
inside ZIP member names never override it. Non-month-end dates require --allow-any-date;
--allow-old never permits a future date.
"""
from __future__ import annotations

import io
import os
import zipfile
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import date, datetime, timedelta, timezone
from pathlib import PureWindowsPath

from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus as Status
from app.models.reference import DisclosureBatch, Scheme
from app.services.admin import degraded
from app.services.analytics import portfolio_disclosure_client as client
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_client import _alert, _filename_as_of_date, _latest_month_end, _plan_matches, LocatedFile
from app.services.analytics.debt_file_alerts import debt_house_alerts
from app.services.analytics.portfolio_disclosure_matching import disclosure_families, live_scheme_ids
from app.services.analytics.portfolio_disclosure_parsing import ParsedSheet, check_unpacked_size, extract_zip_members, parse_workbook, read_index_sheet, sniff_workbook_format
from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS, DisclosureResolverKind
from app.services.analytics.portfolio_disclosure_writer import write_disclosure_batch, declared_total_reconciles
from app.schemas.pipelines import FileResult, SheetRow, UnmatchedSheet, WeightFailure


@dataclass(frozen=True)
class FileOutcome:
    name: str
    result: FileResult
    reason: str | None
    date_found: date | None
    date_from: str | None
    other_house: str | None


@dataclass
class ManualImportResult:
    outcomes: list[FileOutcome] = field(default_factory=list)
    matched: int = 0
    unmatched: list[UnmatchedSheet] = field(default_factory=list)
    sheets: list[SheetRow] = field(default_factory=list)
    weight_failures: list[WeightFailure] = field(default_factory=list)


def import_manual_files_detailed(db: Session, amc_name: str, files: list[tuple[str, bytes]], *,
                                as_of: date, today: date, source_tag: str, quiet: bool) -> ManualImportResult:
    result = ManualImportResult()
    families = build_families(db.query(Scheme).filter_by(amc_name=amc_name, is_active=True).all())
    families = disclosure_families(families, live_scheme_ids(db, families, as_of))
    for filename, data in files:
        disclosed = None
        date_from = None
        other_house = None
        code: FileResult = 'ok'
        try:
            try:
                sniff_workbook_format(data)
                members = [(filename, data)]
            except ValueError:
                members = extract_zip_members(data)
            parsed = [(name, parse_workbook(body), read_index_sheet(body)) for name, body in members]
            sheets = [sheet for _, group, _ in parsed for sheet in group]
            if not members or any(sheet.error for sheet in sheets):
                code = 'unreadable'
            elif not any(sheet.holdings for sheet in sheets):
                code = 'no_table'
        except Exception:
            code = 'unreadable'
        if code != 'ok':
            result.outcomes.append(FileOutcome(filename, code, code, None, None, None))
            continue
        located = LocatedFile(data, 'manual:' + filename, as_of)
        matching = [(name if len(parsed) > 1 or name != filename else located.source_url, group, index)
                    for name, group, index in parsed]
        plan = _plan_matches(located, amc_name, families, matching)
        if not plan or any(amc_name.split(' Mutual Fund')[0].casefold() not in sheet.sheet_name.casefold() for sheet in sheets if sheet.holdings):
            houses = db.query(Scheme.amc_name).filter(Scheme.is_active.is_(True), Scheme.amc_name != amc_name).distinct()
            for (house,) in houses:
                if house not in AMC_DISCLOSURE_RESOLVERS:
                    continue
                # The name is looked for first: building every house's funds for each file took minutes for 77 files.
                if not any(house.split(' Mutual Fund')[0].casefold() in sheet.sheet_name.casefold()
                           for sheet in sheets if sheet.holdings):
                    continue
                others = build_families(db.query(Scheme).filter_by(amc_name=house, is_active=True).all())
                if _plan_matches(located, house, others, matching):
                    other_house, code = house, 'wrong_house'
                    break
        try:
            disclosed, date_from = check_file_date(filename, None, sheets)
            if disclosed is None:
                disclosed = _filename_as_of_date('https://manual.invalid/' + filename)
                date_from = 'file_name'
            if disclosed is not None:
                disclosed = client._sheet_disclosure_date(disclosed)  # the last working day counts as the month end
            # The day matters too: Bandhan and Edelweiss also publish a file for the 15th.
            if disclosed != as_of or disclosed > today:
                if code == 'ok':
                    code = 'wrong_month'
        except ValueError:
            if code == 'ok':
                code = 'wrong_month'
        result.outcomes.append(FileOutcome(filename, code, None if code == 'ok' else code,
                                           disclosed, date_from, other_house))
        if code != 'ok':
            continue
        for member, group, _ in matching:
            for sheet in group:
                if not sheet.holdings:
                    continue
                match = plan.get((member, sheet.sheet_name))
                total = sum((h.pct_to_nav for h in sheet.holdings), Decimal('0'))
                name = match[0].schemes[0].name if match else None
                result.sheets.append(SheetRow(file=filename, sheet=sheet.sheet_name, scheme=name,
                                              rows=len(sheet.holdings), our_total=f'{total:.1f}'))
                if match is None:
                    result.unmatched.append(UnmatchedSheet(file=filename, sheet=sheet.sheet_name))
                    continue
                result.matched += 1
                valid = (declared_total_reconciles(sheet.holdings, sheet.declared_total) if sheet.declared_total is not None
                         else Decimal('90') <= total <= Decimal('101'))
                if not valid:
                    result.weight_failures.append(WeightFailure(scheme=name, our_total=f'{total:.1f}',
                        file_total=f'{sheet.declared_total:.1f}' if sheet.declared_total is not None else None, is_new=True))
                    continue
                family, method, confidence = match
                write_disclosure_batch(db, family, as_of, amc_name, source_tag + filename,
                    sheet.holdings, method, confidence, declared_total=sheet.declared_total, footer=sheet.footer)
        if not quiet:
            client.save_raw_disclosure(amc_name, as_of, filename, data)
    return result


def ensure_manual_queue_rows(db: Session, today: date) -> int:
    from app.services.analytics.house_lock import lock_house
    as_of = _latest_month_end(today)
    count = 0
    for amc, entry in AMC_DISCLOSURE_RESOLVERS.items():
        if entry.kind is not DisclosureResolverKind.MANUAL:
            continue
        # One house at a time and committed: a save of the same new month may be writing the same rows.
        lock_house(db, amc)
        for scheme in db.query(Scheme).filter_by(amc_name=amc, is_active=True).all():
            if db.query(DisclosureBatch).filter_by(scheme_id=scheme.id, as_of_date=as_of).first() is None:
                db.add(DisclosureBatch(scheme_id=scheme.id, as_of_date=as_of, amc_name=amc,
                                      status=Status.AWAITING_MANUAL_UPLOAD))
                count += 1
        db.commit()
    return count


def manual_queue_summary(db: Session, today: date | None = None) -> dict[str, int]:
    result = {}
    for batch in db.query(DisclosureBatch).filter_by(as_of_date=_latest_month_end(today),
                                                    status=Status.AWAITING_MANUAL_UPLOAD):
        result[batch.amc_name] = result.get(batch.amc_name, 0) + 1
    return result


def check_file_date(filename: str, named: date | None, sheets: list[ParsedSheet]) -> tuple[date | None, str]:
    dates = sorted({client._sheet_disclosure_date(sheet.as_on) for sheet in sheets if sheet.holdings and sheet.as_on is not None})
    if len(dates) > 1:
        raise ValueError(f'{filename}: has two different dates, {dates[0]:%d %B %Y} and {dates[1]:%d %B %Y}')
    if not dates:
        return named, 'file_name'
    if named is not None and dates[0] != named:
        raise ValueError(f'{filename}: the file says {dates[0]:%d %B %Y}, expected {named:%d %B %Y}')
    return dates[0], 'sheet'


def import_manual_files(db: Session, amc_name: str, files: list[tuple[str, bytes]],
                        as_of: date | None, today: date, *, allow_old: bool = False, allow_any_date: bool = False) -> dict[str, int]:
    client._RAW_ARCHIVE_DISABLED = False
    started = datetime.now(timezone.utc)  # debt footer e-mails: once per house per disclosure month
    entry = AMC_DISCLOSURE_RESOLVERS.get(amc_name)
    if entry is None:
        raise ValueError(f'{amc_name!r} is not a known fund house')
    if not files:
        raise ValueError('At least one workbook is required')
    prepared = []
    # All files, members and dates are checked before any database write.
    for filename, data in files:
        filename = PureWindowsPath(filename).name
        if not filename.lower().endswith(('.xls', '.xlsx', '.zip')):
            raise ValueError(f'{filename}: expected .xls/.xlsx/.zip')
        named = as_of or _filename_as_of_date('https://manual.invalid/'+filename)
        check_unpacked_size(data)
        try:
            sniff_workbook_format(data)
        except ValueError:
            if not zipfile.is_zipfile(io.BytesIO(data)):
                raise ValueError(f'{filename}: not a workbook or ZIP') from None
            members = extract_zip_members(data)
            if not members:
                raise ValueError(f'{filename}: ZIP has no workbooks')
        else:
            members = [(filename, data)]
        sheets_with_maps = []
        for member, body in members:
            sniff_workbook_format(body)
            sheets = parse_workbook(body)
            if not sheets or any(sheet.error for sheet in sheets):
                raise ValueError(f'{filename}/{member}: unreadable workbook/sheet')
            sheets_with_maps.append((member, sheets, read_index_sheet(body)))
        disclosed, _ = check_file_date(filename, None if allow_any_date else named,
                                      [sheet for _, sheets, _ in sheets_with_maps for sheet in sheets])
        if allow_any_date and named is not None:
            disclosed = named
        if disclosed is None:
            raise ValueError(f'{filename}: date missing; supply --as-of')
        if not allow_any_date and (disclosed + timedelta(days=1)).day != 1:
            raise ValueError(f'{filename}: expected a month-end date; use --allow-any-date for an intentional non-month-end import')
        if disclosed > today or (not allow_old and (today-disclosed).days > 45):
            raise ValueError(f'{filename}: future or more than 45 days old; --allow-old permits old dates only')
        prepared.append((filename, data, disclosed, sheets_with_maps))
    families = build_families(db.query(Scheme).filter_by(amc_name=amc_name, is_active=True).all())
    # Liveness is judged against the newest month in this upload.
    if prepared:
        newest = max(item[2] for item in prepared)
        families = disclosure_families(families, live_scheme_ids(db, families, newest))
    matched = unmatched = written = 0
    archive_files = []
    from app.services.analytics.house_lock import lock_house
    lock_house(db, amc_name)
    with db.begin_nested():
        for filename, data, disclosed, members in prepared:
            file_written = 0
            file = LocatedFile(data, 'manual:'+filename, disclosed)
            # ZIP member filenames identify schemes, never the disclosure date.
            is_zip = len(members) > 1 or members[0][0] != filename
            matching_members = [(member if is_zip else file.source_url, sheets, index_map)
                                for member, sheets, index_map in members]
            plan = _plan_matches(file, amc_name, families, matching_members)
            for member, sheets, index_map in matching_members:
                for sheet in sheets:
                    if not sheet.holdings:
                        continue
                    match = plan.get((member, sheet.sheet_name))
                    if match is None:
                        unmatched += 1
                        continue
                    family, method, confidence = match
                    count = write_disclosure_batch(db, family, disclosed, amc_name,
                        'manual:'+filename, sheet.holdings, method, confidence,
                        declared_total=sheet.declared_total, footer=sheet.footer)
                    written += count
                    file_written += count
                    matched += 1
            if file_written:
                archive_files.append((filename, data, disclosed))
    for filename, data, disclosed in archive_files:
        if not client.save_raw_disclosure(amc_name, disclosed, filename, data) and os.getenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET'):
            degraded.record_degraded('AMC holdings', 'storage_failed', amc_name)
    if written:
        for period in sorted({item[2] for item in prepared}):
            for line in debt_house_alerts(db, amc_name, period, since=started):
                _alert("ALL", "debt_columns", line)
    return {'matched': matched, 'unmatched': unmatched, 'schemes_written': written}
