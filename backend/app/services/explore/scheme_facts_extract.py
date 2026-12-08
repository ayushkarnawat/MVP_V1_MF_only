"""Conservative extraction from retained scheme documents; no remote discovery."""
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import logging
import os
import re
from typing import Literal, Protocol, cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import Scheme, SchemeFacts
from app.services.import_.file_storage import build_s3_client

Kind = Literal["sid", "kim", "factsheet"]
logger = logging.getLogger(__name__)
MAX_DOCUMENT_BYTES = 25 * 1024 * 1024
_KIND_PRIORITY = {"sid": 3, "kim": 2, "factsheet": 1}
_FIELDS = (
    "launch_date", "objective", "min_lumpsum", "min_sip", "lock_in_months",
    "exit_load", "redemption_days", "riskometer", "benchmark_name", "manager_quals", "as_of",
)


def _date(raw: str | None) -> date | None:
    if raw:
        for fmt in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(raw.strip(), fmt).date()
            except ValueError:
                pass
    return None


def extract_facts(doc_text: str, kind: Kind) -> SchemeFacts:
    if kind not in ("sid", "kim", "factsheet"):
        raise ValueError("Unknown document kind")

    def field(label: str, *, multiline: bool = False) -> str | None:
        match = re.search(rf"^(?:{label})[ \t]*:[ \t]*([^ \t\n\r][^\n\r]*)", doc_text, re.I | re.M)
        if match is None:
            return None
        parts = [match[1].strip()]
        if multiline:
            for line in doc_text[match.end():].splitlines()[1:]:
                if re.match(r"^[ \t]*[^:\r\n]+:", line):
                    break
                if line.strip():
                    parts.append(line.strip())
        return " ".join(parts)

    def number(raw: str, maximum: Decimal) -> Decimal | None:
        try:
            value = Decimal(raw.replace(",", ""))
            return value if value.is_finite() and 0 <= value <= maximum else None
        except (InvalidOperation, ValueError, OverflowError):
            return None

    def amount(label: str) -> Decimal | None:
        raw = field(label)
        match = re.fullmatch(
            r"(?:Rs\.?|INR|\u20b9)[ \t]*(\d[\d,]*(?:\.\d{1,2})?)(?:[ \t]*/-)?"
            r"(?:[ \t]+and in multiples of[ \t]+(?:Re\.?|Rs\.?|INR|\u20b9)[ \t]*"
            r"\d[\d,]*(?:\.\d{1,2})?(?:[ \t]+thereafter)?)?", raw or "", re.I)
        return number(match[1], Decimal("999999999999.99")) if match else None

    result = SchemeFacts(extraction_status="extracted")
    result.launch_date = _date(field("Launch Date|Date of Allotment|Inception Date"))
    result.as_of = _date(field("As of|As on|Data as on"))
    result.objective = field("Investment Objective|Objective", multiline=True)
    result.min_lumpsum = amount("Minimum Lumpsum|Minimum Application Amount")
    result.min_sip = amount("Minimum SIP(?: Amount)?")
    lock = re.fullmatch(r"(\d+)\s*(months?|years?)", field("Lock-in(?: Period)?") or "", re.I)
    if lock:
        multiplier = 12 if lock[2].lower().startswith("year") else 1
        months = number(lock[1], Decimal(1000 // multiplier))
        if months is not None:
            result.lock_in_months = int(months) * multiplier
    redemption = re.fullmatch(r"(\d+)\s*(?:business |working )?days?", field("Redemption(?: Time)?") or "", re.I)
    if redemption:
        days = number(redemption[1], Decimal(365))
        if days is not None:
            result.redemption_days = int(days)
    result.riskometer = field("Riskometer")
    result.benchmark_name = field("Benchmark(?: Name)?")
    qualifications = field("Fund Manager Qualifications")
    if qualifications and ":" in qualifications:
        name, quals = qualifications.split(":", 1)
        if name.strip() and quals.strip():
            result.manager_quals = [{"name": name.strip(), "qualifications": quals.strip()}]
    load = field("Exit Load", multiline=True)
    if load:
        slabs: list[dict[str, str | int | None]] = []
        if re.fullmatch(r"nil|none|0(?:\.0+)?%", load, re.I):
            slabs = [{"days_max": None, "pct": "0.00"}]
        else:
            for part in load.split(";"):
                if re.fullmatch(r"nil thereafter", part.strip(), re.I) and slabs:
                    slabs.append({"days_max": None, "pct": "0.00"})
                    continue
                match = re.fullmatch(r"(\d+(?:\.\d+)?)%\s+if redeemed within\s+(\d+)\s+(days?|years?)", part.strip(), re.I)
                if match is None:
                    slabs = []
                    break
                multiplier = 365 if match[3].lower().startswith("year") else 1
                duration = number(match[2], Decimal(36500 // multiplier))
                pct = number(match[1], Decimal(100))
                if duration is None or pct is None:
                    slabs = []
                    break
                days = int(duration) * multiplier
                slabs.append({"days_max": days, "pct": format(pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")})
        effective = _date(field("Effective Date"))
        if effective:
            for slab in slabs:
                slab["effective"] = effective.isoformat()
        result.exit_load = slabs or None
    return result


@dataclass(frozen=True)
class Document:
    key: str
    amc_key: str
    kind: Kind
    month: date
    source_url: str

    @classmethod
    def from_key(cls, key: str, bucket: str) -> "Document":
        parts = key.split("/")
        if (len(parts) != 5 or parts[0] != "scheme-docs" or not parts[1]
                or parts[2] not in ("sid", "kim", "factsheet")
                or not re.fullmatch(r"\d{4}-\d{2}", parts[3])
                or not parts[4].lower().endswith((".pdf", ".txt"))):
            raise ValueError("Invalid scheme document key")
        month = date.fromisoformat(parts[3] + "-01")
        return cls(key, parts[1], cast(Kind, parts[2]), month, f"s3://{bucket}/{key}")


class DocumentSource(Protocol):
    def list_documents(self) -> Iterable[Document]: ...
    def read(self, document: Document) -> bytes: ...


class S3DocumentSource:
    def __init__(self, bucket: str):
        self.bucket = bucket
        self.client = build_s3_client()

    def list_documents(self) -> Iterable[Document]:
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix="scheme-docs/"):
            for obj in page.get("Contents", []):
                try:
                    doc = Document.from_key(obj["Key"], self.bucket)
                except ValueError:
                    continue
                yield doc

    def read(self, document: Document) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=document.key)
        body = response["Body"]
        try:
            if response.get("ContentLength", 0) > MAX_DOCUMENT_BYTES:
                logger.warning("Skipping scheme document %s: exceeds 25 MB", document.key)
                raise ValueError("Scheme document exceeds 25 MB")
            content = body.read(MAX_DOCUMENT_BYTES + 1)
            if len(content) > MAX_DOCUMENT_BYTES:
                logger.warning("Skipping scheme document %s: exceeds 25 MB", document.key)
                raise ValueError("Scheme document exceeds 25 MB")
            return content
        finally:
            body.close()


def _text(content: bytes) -> str:
    if not content.startswith(b"%PDF"):
        return content.decode("utf-8-sig")
    import pypdfium2 as pdfium

    with pdfium.PdfDocument(content) as pdf:
        pages = []
        for index in range(len(pdf)):
            with pdf[index] as page, page.get_textpage() as text:
                pages.append(text.get_text_range())
        return "\n".join(pages)


def _fund_section(text: str, scheme: Scheme) -> str | None:
    # Only explicit scheme headings qualify: never apply an AMC's first fund to all funds.
    headings = list(re.finditer(r"^(?:Scheme|Scheme Name|Fund Name)\s*:\s*(.+?)\s*$", text, re.M | re.I))
    for index, heading in enumerate(headings):
        if heading[1].strip().casefold() in {name.casefold() for name in (scheme.name, scheme.base_name) if name}:
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            return text[heading.start():end]
    return None


def refresh_scheme_facts(db: Session, source: DocumentSource | None = None, *, today: date) -> int:
    if source is None:
        bucket = os.environ.get("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "").strip()
        if not bucket:
            logger.info("Scheme facts extraction skipped: no document bucket configured")
            return 0
        source = S3DocumentSource(bucket)
    docs = sorted((doc for doc in source.list_documents() if doc.month <= today),
                  key=lambda doc: (doc.month, doc.key), reverse=True)
    schemes = db.scalars(select(Scheme).where(Scheme.is_active.is_(True))).all()
    existing = {row.scheme_id: row for row in db.scalars(
        select(SchemeFacts).join(Scheme).where(Scheme.is_active.is_(True))
    )}
    by_amc: dict[str, list[Scheme]] = {}
    for scheme in schemes:
        amc_key = re.sub(r"[^a-z0-9]+", "-", scheme.amc_name.lower()).strip("-")
        by_amc.setdefault(amc_key, []).append(scheme)
    extracted: dict[UUID, SchemeFacts] = {}
    ranks: dict[UUID, tuple[date, int, date, str]] = {}
    for doc in docs:
        candidates = by_amc.get(doc.amc_key, [])
        if not candidates:
            continue
        try:
            text = _text(source.read(doc))
        except Exception:
            logger.warning("Skipping unreadable scheme document %s", doc.key, exc_info=True)
            continue
        for scheme in candidates:
            section = _fund_section(text, scheme)
            if section is None:
                continue
            result = extract_facts(section, doc.kind)
            if result.as_of is not None and result.as_of > today:
                continue
            # Newest month wins; within a month prefer SID, KIM, factsheet,
            # then latest as_of. Key breaks exact ties deterministically.
            rank = (doc.month, _KIND_PRIORITY[doc.kind], result.as_of or date.min, doc.key)
            if scheme.id in ranks and rank <= ranks[scheme.id]:
                continue
            result.source_url = doc.source_url
            extracted[scheme.id] = result
            ranks[scheme.id] = rank
    for scheme in schemes:
        row = existing.get(scheme.id)
        result = extracted.get(scheme.id)
        if result is None and row is not None:
            continue
        if row is None:
            row = SchemeFacts(scheme_id=scheme.id)
            db.add(row)
        if result is None:
            row.extraction_status = "no_source"
        else:
            for field in _FIELDS:
                value = getattr(result, field)
                if value is not None:
                    setattr(row, field, value)
            row.source_url = result.source_url
            row.extraction_status = "extracted"
    db.flush()
    return len(schemes)
