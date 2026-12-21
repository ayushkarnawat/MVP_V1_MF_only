"""Archive readers for the 36-month holdings-history backfill (Task X0-5 follow-up, 15 Dec 2026).

The backfill script (`scripts/backfill_holdings_history.py`) asks a reader for one fund house and one
month at a time. This module supplies the real reader. It has two sources, tried in this order:

1. The raw-file archive bucket (`PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`, prefix
   `portfolio-disclosures/<amc-slug>/<yyyy-mm>/`), written by the daily disclosure job since the bucket
   was set. Read through the app's one object-storage client (`build_s3_client`).
2. The fund house's own public monthly portfolio files, found by the daily job's own locators run "as
   if" on the first day of the following month. Only houses whose locator can address an older month
   find anything; houses whose site lists only the newest files simply report no archive.

Both sources go through the daily job's own parse and match code (`_parse_file`, `_plan_matches`) and
its own quality rule (a sheet with a parse error or a total outside the sum-check band is not used),
so a backfilled month holds exactly what the daily job would have written for that month.
Nothing here writes to the database; the script stages and commits.
"""
from __future__ import annotations

import asyncio
import calendar
import logging
import os
import re
import time
import urllib.parse
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Protocol
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeHoldingHistory
from app.services.analytics import portfolio_disclosure_client as client_module
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_matching import disclosure_families
from app.services.analytics.portfolio_disclosure_parsing import SUM_CHECK_MAX, SUM_CHECK_MIN
from app.services.analytics.portfolio_disclosure_resolvers import (
    AMC_DISCLOSURE_RESOLVERS, DisclosureResolverKind,
)
from app.services.analytics.portfolio_disclosure_writer import declared_total_reconciles

logger = logging.getLogger(__name__)

ARCHIVE_PREFIX = "portfolio-disclosures"
DEFAULT_PACE_SECONDS = Decimal("2")


@dataclass(frozen=True)
class ArchiveHolding:
    scheme_id: UUID
    isin: str | None
    name: str
    sector: str | None
    weight_pct: Decimal
    shares: Decimal | None
    market_value: Decimal
    rating_raw: str | None = None
    rating_bucket: str | None = None
    ytm: Decimal | None = None
    maturity_date: date | None = None
    instrument_kind: str | None = None


@dataclass(frozen=True)
class MonthFile:
    data: bytes
    source_url: str
    as_of: date
    scheme_hint: str | None = None


class MonthFileSource(Protocol):
    name: str

    def files_for_month(self, amc_name: str, month: date) -> list[MonthFile] | None:
        """Files for that month (possibly empty), or None when this source holds nothing for it."""
        ...


class UnknownFundHouseError(ValueError):
    pass


def amc_slug(amc_name: str) -> str:
    # Same slug the daily job uses for the bucket key (portfolio_disclosure_client._save_archive).
    return re.sub(r"[^a-z0-9]+", "-", amc_name.lower()).strip("-") or "unknown"


def resolve_fund_house(key: str) -> str:
    """Map a CLI key ("hdfc", "hdfc-mutual-fund", "HDFC Mutual Fund") to one registry name."""
    wanted = amc_slug(key)
    names = list(AMC_DISCLOSURE_RESOLVERS)
    exact = [name for name in names if amc_slug(name) == wanted]
    if exact:
        return exact[0]
    partial = [name for name in names if amc_slug(name).startswith(wanted + "-")]
    if len(partial) == 1:
        return partial[0]
    if partial:
        raise UnknownFundHouseError(f"--amc {key!r} matches several fund houses: {', '.join(sorted(partial))}")
    raise UnknownFundHouseError(f"--amc {key!r} matches no fund house in the disclosure registry")


def _month_end(month: date) -> date:
    return date(month.year, month.month, calendar.monthrange(month.year, month.month)[1])


def _in_month(day: date, month: date) -> bool:
    return (day.year, day.month) == (month.year, month.month)


# ---------------------------------------------------------------- source 1: the archive bucket


class BucketSource:
    """Reads `portfolio-disclosures/<slug>/<yyyy-mm>/*` from the archive bucket. Needs List and Get."""

    name = "bucket"

    def __init__(self, bucket: str, *, s3_client=None, pace_seconds: Decimal = Decimal("0")):
        self.bucket = bucket
        self._client = s3_client
        self.pace_seconds = Decimal(str(pace_seconds))

    @property
    def client(self):
        if self._client is None:
            from app.services.import_.file_storage import build_s3_client
            self._client = build_s3_client()
        return self._client

    def _keys(self, prefix: str) -> list[str]:
        keys: list[str] = []
        token = None
        while True:
            kwargs = {"Bucket": self.bucket, "Prefix": prefix}
            if token:
                kwargs["ContinuationToken"] = token
            page = self.client.list_objects_v2(**kwargs)
            keys.extend(item["Key"] for item in page.get("Contents", []) if not item["Key"].endswith("/"))
            if not page.get("IsTruncated"):
                return keys
            token = page.get("NextContinuationToken")

    def files_for_month(self, amc_name: str, month: date) -> list[MonthFile] | None:
        prefix = f"{ARCHIVE_PREFIX}/{amc_slug(amc_name)}/{month:%Y-%m}/"
        keys = self._keys(prefix)
        if not keys:
            return None
        files = []
        for key in sorted(keys):
            _pause(self.pace_seconds)
            body = self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()
            filename = key.rsplit("/", 1)[-1]
            disclosed = client_module._filename_as_of_date("https://archive.invalid/" + urllib.parse.quote(filename))
            as_of = disclosed if disclosed is not None and _in_month(disclosed, month) else _month_end(month)
            files.append(MonthFile(body, f"s3://{self.bucket}/{key}", as_of))
        return files


# ---------------------------------------------------------------- source 2: the fund house's site


class PublicSiteSource:
    """The daily job's own locator for this house, run as if on the 1st of the following month.

    Only files dated inside the requested month are kept (a locator falls back to older months
    when the requested one is missing; that fallback must never land under the wrong month).
    Every request waits `pace_seconds` first, so one run never hammers a fund house's site.
    """

    name = "public"

    def __init__(self, *, pace_seconds: Decimal = DEFAULT_PACE_SECONDS,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.pace_seconds = Decimal(str(pace_seconds))
        self.transport = transport
        self.notes: list[str] = []

    @staticmethod
    def supported(amc_name: str) -> bool:
        entry = AMC_DISCLOSURE_RESOLVERS.get(amc_name)
        return (entry is not None and entry.kind is not DisclosureResolverKind.MANUAL
                and client_module._is_locate_implemented(entry))

    def files_for_month(self, amc_name: str, month: date, *, scheme_rows: Sequence[Scheme] = ()) -> list[MonthFile] | None:
        if not self.supported(amc_name):
            return None
        return asyncio.run(self._files(amc_name, month, list(scheme_rows)))

    async def _files(self, amc_name: str, month: date, scheme_rows: list[Scheme]) -> list[MonthFile] | None:
        entry = AMC_DISCLOSURE_RESOLVERS[amc_name]
        seconds = self.pace_seconds

        async def pace(request):  # rate limit: one pause before every request, discovery included
            if seconds > 0:
                numerator, denominator = seconds.as_integer_ratio()
                await asyncio.sleep(numerator / denominator)

        kwargs = dict(timeout=client_module._HTTP_TIMEOUT, headers=client_module._HEADERS,
                      follow_redirects=True, event_hooks={"request": [pace]})
        if self.transport is not None:
            kwargs["transport"] = self.transport
        # The locators read "today" and "discovery only" from these two context variables.
        today_token = client_module._RUN_TODAY.set(_month_end(month) + timedelta(days=1))
        try:
            async with httpx.AsyncClient(**kwargs) as http:
                discovery = client_module._DISCOVERY_ONLY.set(True)
                try:
                    references = await client_module._locate_and_fetch(http, entry, scheme_rows)
                except (httpx.HTTPError, ValueError, KeyError, TypeError, NotImplementedError) as error:
                    self.notes.append(f"{month:%Y-%m} public locate failed: {client_module._plain_cause(error)}")
                    return None
                finally:
                    client_module._DISCOVERY_ONLY.reset(discovery)
                references = [ref for ref in references if _in_month(ref.as_of_date, month)]
                if not references:
                    return None
                files: list[MonthFile] = []
                seen: set[str] = set()
                for reference in sorted(references, key=lambda ref: ref.as_of_date, reverse=True):
                    if reference.source_url in seen:
                        continue
                    seen.add(reference.source_url)
                    data, used = None, reference.source_url
                    for url in (reference.source_url, *reference.alternatives):
                        try:
                            data = await client_module._download_workbook(http, url)
                        except (httpx.HTTPError, httpx.InvalidURL, httpx.StreamError) as error:
                            self.notes.append(f"{month:%Y-%m} download failed: {client_module._plain_cause(error)} {url}")
                            data = None
                        if data is not None:
                            used = url
                            break
                    if data is None:
                        continue
                    try:
                        hint = client_module._downloaded_hint(data, entry, reference.scheme_hint)
                    except Exception:  # a title reader failure must not lose the file
                        hint = reference.scheme_hint
                    files.append(MonthFile(data, used, reference.as_of_date, hint))
                return files
        finally:
            client_module._RUN_TODAY.reset(today_token)


def _pause(seconds: Decimal) -> None:
    if seconds > 0:
        numerator, denominator = seconds.as_integer_ratio()
        time.sleep(numerator / denominator)


# ---------------------------------------------------------------- parse and match


def _sheet_usable(sheet) -> bool:
    """write_disclosure_batch's own WRITTEN rule (holdings, no parse error, total in band)."""
    if not sheet.holdings or sheet.error:
        return False
    total = sum((holding.pct_to_nav for holding in sheet.holdings), Decimal("0"))
    if not total.is_finite():
        return False
    if sheet.declared_total is not None:
        return declared_total_reconciles(sheet.holdings, sheet.declared_total)
    return SUM_CHECK_MIN <= total <= SUM_CHECK_MAX


@dataclass
class MonthParse:
    holdings: list[ArchiveHolding] = field(default_factory=list)
    sheets_used: int = 0
    sheets_rejected: int = 0
    sheets_unmatched: int = 0
    files_unreadable: int = 0


def holdings_from_files(amc_name: str, scheme_rows: Sequence[Scheme], files: Iterable[MonthFile]) -> MonthParse:
    """Parse and match one month's files. When one fund matches in two files of the same month
    (a fortnightly file beside the month-end one), the latest-dated file wins."""
    entry = AMC_DISCLOSURE_RESOLVERS.get(amc_name)
    # Whitespace twins only: a past month has no reliable "live now" signal to break name ties.
    families = disclosure_families(build_families(list(scheme_rows)))
    result = MonthParse()
    filled: set[str] = set()
    for month_file in sorted(files, key=lambda item: item.as_of, reverse=True):
        located = client_module.LocatedFile(month_file.data, month_file.source_url, month_file.as_of,
                                            month_file.scheme_hint)
        try:
            members = list(client_module._parse_file(located, amc_name))
            plan = client_module._plan_matches(located, amc_name, families, members,
                                               file_shape=entry.file_shape if entry else None)
        except Exception as error:  # one unreadable file must not stop the month's other files
            logger.warning("holdings backfill: unreadable file %s (%s)", month_file.source_url, type(error).__name__)
            result.files_unreadable += 1
            continue
        for member, sheets, _ in members:
            for sheet in sheets:
                if not sheet.holdings:
                    continue
                match = plan.get((member, sheet.sheet_name))
                if match is None:
                    result.sheets_unmatched += 1
                    continue
                family = match[0]
                if family.base_name in filled:
                    continue
                if not _sheet_usable(sheet):
                    result.sheets_rejected += 1
                    continue
                filled.add(family.base_name)
                result.sheets_used += 1
                for scheme in family.schemes:
                    for holding in sheet.holdings:
                        result.holdings.append(ArchiveHolding(
                            scheme_id=scheme.id, isin=holding.isin, name=holding.instrument_name,
                            sector=holding.sector_raw, weight_pct=holding.pct_to_nav,
                            shares=holding.quantity, market_value=holding.market_value,
                            rating_raw=holding.rating_raw,
                            rating_bucket=(holding.rating_bucket.value if holding.rating_bucket is not None
                                           else None),
                            ytm=holding.ytm, maturity_date=holding.maturity_date,
                            instrument_kind=holding.instrument_kind,
                        ))
    return result


# ---------------------------------------------------------------- the reader the script uses


def _held_months(db: Session, scheme_ids: list[UUID]) -> dict[UUID, set[date]]:
    held: dict[UUID, set[date]] = {}
    for scheme_id, month in db.execute(select(SchemeHoldingHistory.scheme_id, SchemeHoldingHistory.month).where(
            SchemeHoldingHistory.scheme_id.in_(scheme_ids)).distinct()):
        held.setdefault(scheme_id, set()).add(month)
    for scheme_id, day in db.execute(select(DisclosureBatch.scheme_id, DisclosureBatch.as_of_date).where(
            DisclosureBatch.scheme_id.in_(scheme_ids), DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
            select(SchemeHolding.id).where(SchemeHolding.batch_id == DisclosureBatch.id).exists())):
        held.setdefault(scheme_id, set()).add(day.replace(day=1))
    return held


class DisclosureArchiveReader:
    """`ArchiveReader` for the backfill script. Sources are tried in order; the first that holds
    the month is used. A month every disclosing fund of the house already holds is not fetched."""

    def __init__(self, db: Session, amc_key: str, sources: Sequence[MonthFileSource]):
        self.db = db
        self.amc_name = resolve_fund_house(amc_key)
        self.sources = list(sources)
        self.scheme_rows = list(db.scalars(select(Scheme).where(
            Scheme.amc_name == self.amc_name, Scheme.is_active.is_(True))))
        ids = [scheme.id for scheme in self.scheme_rows]
        self._held = _held_months(db, ids) if ids else {}
        self.notes: list[str] = []
        self.months_by_source: dict[str, int] = {}
        self.months_already_held = 0
        self.sheets_used = self.sheets_rejected = self.sheets_unmatched = self.files_unreadable = 0

    def _already_held(self, month: date) -> bool:
        disclosing = [months for months in self._held.values() if months]
        return bool(disclosing) and all(month in months for months in disclosing)

    def read_month(self, amc: str, month: date) -> list[ArchiveHolding] | None:
        if not self.scheme_rows:
            return None
        if self._already_held(month):
            self.months_already_held += 1
            return []
        for source in self.sources:
            if isinstance(source, PublicSiteSource):
                files = source.files_for_month(self.amc_name, month, scheme_rows=self.scheme_rows)
            else:
                files = source.files_for_month(self.amc_name, month)
            if not files:
                continue
            parsed = holdings_from_files(self.amc_name, self.scheme_rows, files)
            self.sheets_used += parsed.sheets_used
            self.sheets_rejected += parsed.sheets_rejected
            self.sheets_unmatched += parsed.sheets_unmatched
            self.files_unreadable += parsed.files_unreadable
            if not parsed.holdings:
                self.notes.append(f"{month:%Y-%m} {source.name}: {len(files)} file(s), no usable sheet")
                continue
            self.months_by_source[source.name] = self.months_by_source.get(source.name, 0) + 1
            return parsed.holdings
        return None

    def summary(self) -> dict:
        notes = [*self.notes]
        for source in self.sources:
            notes.extend(getattr(source, "notes", []))
        return {
            "fund_house": self.amc_name,
            "sources": [source.name for source in self.sources],
            "months_by_source": self.months_by_source,
            "months_already_held": self.months_already_held,
            "sheets_used": self.sheets_used,
            "sheets_rejected": self.sheets_rejected,
            "sheets_unmatched": self.sheets_unmatched,
            "files_unreadable": self.files_unreadable,
            "notes": notes[:50],
        }


def build_sources(source: str, *, bucket: str | None = None, pace_seconds: Decimal = DEFAULT_PACE_SECONDS,
                  bucket_factory: Callable[[str], BucketSource] | None = None,
                  public_factory: Callable[[], PublicSiteSource] | None = None) -> tuple[list[MonthFileSource], list[str]]:
    """Sources for `--source bucket|public|both`, plus why any asked-for source is unavailable."""
    bucket = bucket if bucket is not None else os.environ.get("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "")
    sources: list[MonthFileSource] = []
    missing: list[str] = []
    if source in ("bucket", "both"):
        if bucket:
            sources.append(bucket_factory(bucket) if bucket_factory else BucketSource(bucket))
        else:
            missing.append("bucket: PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET is not set")
    if source in ("public", "both"):
        sources.append(public_factory() if public_factory else PublicSiteSource(pace_seconds=pace_seconds))
    return sources, missing
