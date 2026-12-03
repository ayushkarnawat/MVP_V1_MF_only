import asyncio
import re
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from html.parser import HTMLParser

import httpx
from sqlalchemy.orm import Session

from app.models.contacts import IntermediaryRegister
from app.services.settings import get_setting

REGISTER_KINDS: dict[str, int] = {"rta": 10, "ria": 13, "pms": 33, "aif": 16, "broker": 30}
BROKER_REGISTER_IDS = (30, 31, 32, 37, 38, 2)
REQUEST_GAP_SECONDS = 3
FIRST_PAGE_URL = "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13"
NEXT_PAGE_URL = "https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp"
_LABEL = re.compile(r"^(Registration\s+No\.?|Correspondence Address|Contact Person|Fax No\.?|E-mail|Telephone|Validity|Address|Name)\s*(?::\s*(.*))?$", re.I)
_PAGE = re.compile(r"(\d+)\s+to\s+(\d+)\s+of\s+([\d,]+)\s+records", re.I)
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}[-/][A-Za-z]+[-/]\d{4}|\d{1,2}/\d{1,2}/\d{4}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4}")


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


def _validity(raw: str | None) -> tuple[date | None, date | None]:
    if not raw:
        return None, None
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
    rows: list[RegisterRow] = []
    fields: dict[str, str | None] = {}
    label: str | None = None
    parts: list[str] = []

    def flush() -> None:
        if label:
            fields[label] = " ".join(parts) or None
        parts.clear()

    def finish() -> None:
        if fields.get("registration no"):
            if not fields.get("name"):
                raise ValueError("SEBI register entry has no name.")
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
    if len(rows) != expected:
        raise ValueError("SEBI register entry count does not match the page.")
    return rows, end < total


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
