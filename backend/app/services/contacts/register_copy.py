import asyncio
import logging
import re
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from html.parser import HTMLParser

import httpx
from sqlalchemy.orm import Session

from app.models.contacts import IntermediaryRegister
from app.services.settings import get_setting

logger = logging.getLogger(__name__)

REGISTER_KINDS: dict[str, int] = {"rta": 10, "ria": 13, "pms": 33, "aif": 16, "broker": 30}
BROKER_REGISTER_IDS = (30, 31, 32, 37, 38, 2)
REQUEST_GAP_SECONDS = 3
FIRST_PAGE_URL = "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13"
NEXT_PAGE_URL = "https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp"
# Website, Exchange Name and Trade Name (fix round 2, 9 Dec 2026) are read only so their text does not run into
# the field before them (validity for PMS and brokers, the name for brokers); they are not stored.
_LABEL = re.compile(r"^(Registration\s+No\.?|Correspondence Address|Contact Person|Fax No\.?|E-mail|Telephone|Validity|Address|Website|Exchange Name|Trade Name|Name)\s*(?::\s*(.*))?$", re.I)
_PAGE = re.compile(r"(\d+)\s+to\s+(\d+)\s+of\s+([\d,]+)\s+records", re.I)
# A registration number has letters then at least one digit (INR000001773, INA000000001, IN/AIF3/24-25/1234).
# Fix round 2 (9 Dec 2026): since about 5 Dec the page carries a search form above the records whose
# 'Registration No.' label is followed by ':' and an empty input; that block is not a record.
_REG_NO = re.compile(r"[A-Z]{2}[A-Z0-9/.\- ]*\d[A-Z0-9/.\- ]*", re.I)
# More nameless records than this share of a page (and more than one) means the layout changed: fail.
_NAMELESS_MAX_SHARE = 0.1
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}[-/][A-Za-z]+[-/]\d{4}|\d{1,2}/\d{1,2}/\d{4}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4}")
_VALIDITY_HEAD = re.compile(rf"\s*(?:{_DATE.pattern})(?:\s*(?:-|to|till|until)\s*(?:{_DATE.pattern}|perpetual\b))?", re.I)


@dataclass(frozen=True)
class RegisterRow:
    reg_no: str
    name: str
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    contact_person: str | None = None
    valid_from: date | None = None
    valid_to: date | None = None


@dataclass(frozen=True)
class ApplyOutcome:
    written: int
    skipped_short: bool
    count: int
    last_count: int


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "nav", "footer"):
            self.ignored += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "footer") and self.ignored:
            self.ignored -= 1

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if value and not self.ignored:
            self.parts.append(value)


class _Cards(HTMLParser):
    """One list of (title, value) pairs per record block (fix round 3, 14 Dec 2026).

    sebi.gov.in renders each record as <div class="fixed-table-body card-table"> holding one
    <div class="card-view"> per field, a title div and a value div, and leaves a card out entirely when its value is
    empty (a record with no name has no Name card). Reading the blocks keeps every field inside its own record, so a
    missing card cannot glue two records together, and the number of blocks is what the page actually delivered."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.records: list[list[tuple[str, str]]] = []
        self._stack: list[str] = []  # the role of each open div: "record", "title", "value" or ""
        self._title: list[str] = []
        self._value: list[str] = []
        self._pending_title = ""
        self._ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self._ignored += 1
        if tag != "div":
            return
        classes = (dict(attrs).get("class") or "").split()
        role = ""
        if "fixed-table-body" in classes:
            role = "record"
            self.records.append([])
        elif self.records and "record" in self._stack and "title" in classes:
            role, self._title = "title", []
        elif self.records and "record" in self._stack and "value" in classes:
            role, self._value = "value", []
        self._stack.append(role)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._ignored:
            self._ignored -= 1
        if tag != "div" or not self._stack:
            return
        role = self._stack.pop()
        if role == "title":
            self._pending_title = " ".join(self._title)
        elif role == "value":
            self.records[-1].append((self._pending_title, " ".join(self._value)))
            self._pending_title = ""

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if not value or self._ignored or not self._stack:
            return
        if "value" in self._stack:
            self._value.append(value)
        elif "title" in self._stack:
            self._title.append(value)


def _validity_head(raw: str) -> str:
    """The validity range at the start of the value, without what the page puts after it (fix round 2, 9 Dec 2026:
    the last record on a page runs into the page numbers and the site's login box, and a label the parser does not
    know would run into it too). Text that does not start with a date is returned whole, so it still fails."""
    head = _VALIDITY_HEAD.match(raw)
    return head.group(0) if head else raw


def _validity(raw: str | None) -> tuple[date | None, date | None]:
    if not raw:
        return None, None
    raw = _validity_head(raw)
    values: list[date] = []
    for token in _DATE.findall(raw):
        for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d/%m/%Y", "%d/%b/%Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y", "%d %b %Y", "%d %B %Y"):
            try:
                values.append(datetime.strptime(token, fmt).date())
                break
            except ValueError:
                continue
        else:
            raise ValueError("Unrecognised SEBI validity date.")
    remainder = re.sub(r"\b(to|till|until|perpetual)\b|[\s-]+", "", _DATE.sub("", raw), flags=re.I)
    if remainder or len(values) > 2 or (len(values) == 1 and "perpetual" not in raw.lower()):
        raise ValueError("Unrecognised SEBI validity range.")
    if len(values) == 2:
        if values[0] > values[1]:
            raise ValueError("Reversed SEBI validity range.")
        return values[0], values[1]
    return (values[0] if values else None), None


def parse_register_page(html: str) -> tuple[list[RegisterRow], bool]:
    parser = _Text()
    parser.feed(html)
    summary = _PAGE.search(" ".join(parser.parts))
    if summary is None:
        raise ValueError("SEBI register page has no record count.")
    start, end, total = (int(value.replace(",", "")) for value in summary.groups())
    if not (0 <= start <= end <= total) or (total and start == 0):
        raise ValueError("Invalid SEBI record count.")
    cards = _Cards()
    cards.feed(html)
    if cards.records:
        return _rows_from_cards(cards.records, end - start + 1 if total else 0), end < total
    # No record blocks: the older label-and-text reading below (kept for pages without the card markup).
    rows: list[RegisterRow] = []
    nameless: list[str] = []
    fields: dict[str, str | None] = {}
    label: str | None = None
    parts: list[str] = []

    def flush() -> None:
        if label:
            fields[label] = " ".join(parts) or None
        parts.clear()

    def finish() -> None:
        reg_no = (fields.get("registration no") or "").strip()
        if reg_no and not _REG_NO.fullmatch(reg_no):
            reg_no = ""  # the search form's label, or an empty row: not a record
        if reg_no:
            if not fields.get("name"):
                nameless.append(reg_no.upper())
                fields.clear()
                return
            valid_from, valid_to = _validity(fields.get("validity"))
            rows.append(RegisterRow(
                reg_no=fields["registration no"].strip().upper(), name=fields["name"],
                email=fields.get("e-mail"), phone=fields.get("telephone"),
                address=fields.get("address") or fields.get("correspondence address"),
                contact_person=fields.get("contact person"), valid_from=valid_from, valid_to=valid_to,
            ))
        fields.clear()

    for value in parser.parts:
        match = _LABEL.fullmatch(value)
        if match:
            flush()
            new_label = " ".join(match[1].lower().rstrip(".").split())
            if new_label == "name":
                finish()
            label = new_label
            if match[2]:
                parts.append(match[2])
        elif label and not _PAGE.search(value):
            parts.append(value)
    flush()
    finish()
    expected = end - start + 1 if total else 0
    if nameless:
        if len(nameless) > max(1, expected * _NAMELESS_MAX_SHARE):
            raise ValueError(f"SEBI register entry has no name ({len(nameless)} of {expected} on one page).")
        logger.warning("SEBI register: %d of %d entries on this page have no name; skipped: %s",
                       len(nameless), expected, ",".join(nameless))
    if len(rows) + len(nameless) != expected:
        raise ValueError("SEBI register entry count does not match the page.")
    return rows, end < total


def _rows_from_cards(records: list[list[tuple[str, str]]], expected: int) -> list[RegisterRow]:
    # The safety check: every record the page says it shows must be a block on the page, so a cut-off page fails.
    if len(records) != expected:
        raise ValueError(f"SEBI register entry count does not match the page ({len(records)} record blocks, page says {expected}).")
    rows: list[RegisterRow] = []
    nameless: list[str] = []
    unnumbered = 0
    for cells in records:
        fields: dict[str, str] = {}
        for title, value in cells:
            match = _LABEL.fullmatch(title)
            # Cards whose title is not a known label (Website, Exchange Name, a new one) are ignored, not glued on.
            if match and not match[2] and value:
                fields.setdefault(" ".join(match[1].lower().rstrip(".").split()), value)
        reg_no = fields.get("registration no", "").strip()
        if not _REG_NO.fullmatch(reg_no):
            unnumbered += 1
        elif not fields.get("name"):
            nameless.append(reg_no.upper())
        else:
            valid_from, valid_to = _validity(fields.get("validity"))
            rows.append(RegisterRow(
                reg_no=reg_no.upper(), name=fields["name"], email=fields.get("e-mail"), phone=fields.get("telephone"),
                address=fields.get("address") or fields.get("correspondence address"),
                contact_person=fields.get("contact person"), valid_from=valid_from, valid_to=valid_to,
            ))
    # More unusable records than _NAMELESS_MAX_SHARE of a page (and more than one) means the layout changed: fail.
    limit = max(1, expected * _NAMELESS_MAX_SHARE)
    if len(nameless) + unnumbered > limit:
        raise ValueError(f"SEBI register entry has no name or number ({len(nameless)} with no name, {unnumbered} with no "
                         f"registration number, of {expected} on one page).")
    if nameless:
        logger.warning("SEBI register: %d of %d entries on this page have no name; skipped: %s",
                       len(nameless), expected, ",".join(nameless))
    if unnumbered:
        logger.warning("SEBI register: %d of %d entries on this page have no registration number; skipped.", unnumbered, expected)
    return rows


async def fetch_kind(
    kind: str, client: httpx.AsyncClient, sleep: Callable[[int], Awaitable[object]] = asyncio.sleep,
) -> list[RegisterRow]:
    ids = BROKER_REGISTER_IDS if kind == "broker" else (REGISTER_KINDS[kind],)
    collected: dict[str, RegisterRow] = {}
    requested = False
    for intm_id in ids:
        first_url = str(httpx.URL(FIRST_PAGE_URL).copy_set_param("intmId", str(intm_id)))
        seen: set[str] = set()
        page = 0
        while True:
            if requested:
                await sleep(REQUEST_GAP_SECONDS)
            requested = True
            if page == 0:
                response = await client.get(first_url)
            else:
                data = {key: "" for key in ("contPer", "name", "regNo", "email", "location", "exchange", "affiliate", "alp", "model", "esgCategory", "intmIds")}
                data.update(nextValue=str(page), next="n", intmId=str(intm_id), language="2", doDirect=str(page))
                response = await client.post(NEXT_PAGE_URL, data=data, headers={"Referer": first_url})
            response.raise_for_status()
            rows, more = parse_register_page(response.text)
            new_ids = {row.reg_no for row in rows} - seen
            if more and not new_ids:
                raise ValueError("SEBI pagination made no progress.")
            seen.update(new_ids)
            for row in rows:
                previous = collected.get(row.reg_no)
                if previous:
                    row = replace(previous, **{key: value for key, value in asdict(row).items() if getattr(previous, key) is None and value is not None})
                collected[row.reg_no] = row
            if not more:
                break
            page += 1
    return list(collected.values())


def apply_kind(db: Session, kind: str, rows: Sequence[RegisterRow], *, now: datetime) -> ApplyOutcome:
    if kind not in REGISTER_KINDS:
        raise ValueError("Unknown SEBI register kind.")
    incoming = {row.reg_no: row for row in rows}
    count = len(incoming)
    existing = {row.reg_no: row for row in db.query(IntermediaryRegister).filter_by(kind=kind).all()}
    last_count = len(existing)
    threshold = get_setting(db, "contacts.register_short_pct", 80, on=now.date())
    if not 0 <= threshold <= 100:
        raise ValueError("Invalid SEBI short-list threshold.")
    if not count or count * 100 < last_count * threshold:
        print(f"SEBI_REGISTER_SHORT_ALERT kind={kind} count={count} last={last_count}")
        return ApplyOutcome(0, True, count, last_count)
    if db.query(IntermediaryRegister).filter(IntermediaryRegister.reg_no.in_(incoming), IntermediaryRegister.kind != kind).first():
        raise ValueError("SEBI registration already belongs to another kind.")
    for draft in incoming.values():
        row = existing.get(draft.reg_no)
        if row is None:
            row = IntermediaryRegister(reg_no=draft.reg_no, kind=kind)
            db.add(row)
        for field, value in asdict(draft).items():
            setattr(row, field, value)
        row.synced_at = now
    db.flush()
    return ApplyOutcome(count, False, count, last_count)
