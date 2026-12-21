import asyncio
import re
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from html.parser import HTMLParser
from typing import Literal
from urllib.parse import urljoin, urlsplit

import httpx
from sqlalchemy.orm import Session

from app.models.contacts import EscalationEntry, IntermediaryRegister
from app.services.contacts.directory_queue import _snapshot, _validated
from app.services.contacts.register_copy import FIRST_PAGE_URL, REQUEST_GAP_SECONDS
from app.services.source_watch.hooks import client_hooks

AMFI_MEMBERS_URL = "https://portal.amfiindia.com/amfiMembers.aspx"
IRDAI_GROS_URL = "https://irdai.gov.in/list-of-gros"
_DROPDOWN = "ctl00$amfiHomeContent$cmbMutualFund"


@dataclass(frozen=True)
class DirectoryValue:
    name: str
    email: str | None = None
    phone: str | None = None
    url: str | None = None


@dataclass(frozen=True)
class BuildOutcome:
    new_drafts: int
    changed: int
    unchanged: int
    failed_sources: list[str]


class _EmptySource(ValueError):
    pass


@dataclass(eq=False)
class _Node:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list["_Node | str"] = field(default_factory=list)
    parent: "_Node | None" = field(default=None, repr=False)

    def text(self) -> str:
        return " ".join(" ".join(child.text() if isinstance(child, _Node) else child for child in self.children).split())

    def nodes(self, tag: str | None = None) -> Iterator["_Node"]:
        if tag is None or self.tag == tag:
            yield self
        for child in self.children:
            if isinstance(child, _Node):
                yield from child.nodes(tag)


class _HTML(HTMLParser):
    def __init__(self, html: str):
        super().__init__(convert_charrefs=True)
        self.root = _Node("root")
        self.stack = [self.root]
        self.feed(html)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = _Node(tag, {key: value or "" for key, value in attrs}, parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in ("input", "br", "hr", "img", "meta", "link", "area", "base", "embed", "source", "wbr"):
            self.stack.append(node)

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data: str) -> None:
        if not any(node.tag in ("script", "style", "nav", "footer") for node in self.stack):
            self.stack[-1].children.append(data)


def _normalise(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


_LABELS = {
    "name": "name", "nameofthemutualfund": "name", "nameofmutualfund": "name", "mutualfund": "name",
    "email": "email", "emailid": "email", "investorserviceemail": "email", "investorserviceemailid": "email",
    "telephone": "phone", "phone": "phone", "investorservicetelephone": "phone", "investorservicephone": "phone",
    "website": "url", "investorservicewebsite": "url",
}


def parse_amfi_member(html: str, *, name: str) -> DirectoryValue:
    root = _HTML(html).root
    values: dict[str, str] = {}
    for label in root.nodes():
        if label.tag not in ("label", "th", "td", "b", "strong", "span", "dt"):
            continue
        key = _LABELS.get(_normalise(label.text()))
        if key is None:
            continue
        anchor = label
        for _ in range(3):
            if anchor.parent is None:
                break
            siblings = anchor.parent.children
            following: list[_Node | str] = []
            for sibling in siblings[siblings.index(anchor) + 1:]:
                if isinstance(sibling, _Node) and _normalise(sibling.text()) in _LABELS:
                    break
                following.append(sibling)
            text = " ".join(" ".join(item.text() if isinstance(item, _Node) else item for item in following).split())
            links = [node.attrs.get("href", "") for item in following if isinstance(item, _Node) for node in item.nodes("a")]
            if text or links:
                if key == "url" and links:
                    text = urljoin(AMFI_MEMBERS_URL, links[0])
                elif key == "email" and links and links[0].startswith("mailto:"):
                    text = links[0][7:].split("?", 1)[0]
                values[key] = text
                break
            anchor = anchor.parent
    if values.get("name", "").casefold() != name.strip().casefold():
        raise ValueError("AMFI response does not match the selected fund house.")
    if not any(values.get(key) for key in ("email", "phone", "url")):
        raise _EmptySource()
    result = _validated({"name": name, "email": values.get("email"), "phone": values.get("phone"), "url": values.get("url"), "source_url": AMFI_MEMBERS_URL})
    return DirectoryValue(name=result["name"], email=result["email"], phone=result["phone"], url=result["url"])


def _amfi_form(html: str) -> tuple[str, dict[str, str], list[tuple[str, str]]]:
    root = _HTML(html).root
    for form in root.nodes("form"):
        select = next((node for node in form.nodes("select") if node.attrs.get("name") == _DROPDOWN), None)
        if select is None:
            continue
        options = [(node.attrs.get("value", ""), node.text()) for node in select.nodes("option")
                   if node.attrs.get("value") not in (None, "", "-1") and not node.text().lower().startswith("select")]
        if not options:
            raise _EmptySource()
        state = {node.attrs["name"]: node.attrs.get("value", "") for node in form.nodes("input") if node.attrs.get("name") in ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION")}
        if set(state) != {"__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION"}:
            raise ValueError("AMFI form state is missing.")
        action = urljoin(AMFI_MEMBERS_URL, form.attrs.get("action") or AMFI_MEMBERS_URL)
        target = urlsplit(action)
        if target.scheme != "https" or target.netloc != urlsplit(AMFI_MEMBERS_URL).netloc:
            raise ValueError("AMFI form action changed host.")
        return action, state, options
    raise _EmptySource()


def parse_irdai_gros(html: str) -> list[DirectoryValue]:
    insurers: list[DirectoryValue] = []
    recognised = 0
    for table in _HTML(html).root.nodes("table"):
        headers: dict[str, int] | None = None
        table_count = 0
        for row in table.nodes("tr"):
            cells = [node for node in row.children if isinstance(node, _Node) and node.tag in ("td", "th")]
            labels = [_normalise(cell.text()) for cell in cells]
            name_header = next((label for label in labels if label in ("nameoftheinsurer", "nameoftheinsurancecompany")), None)
            if name_header:
                required = {"name": name_header, "url": "grievanceredressalsystemwebsitelink", "email": "emailidofgro", "phone": "grievanceredressalcontactno"}
                if not all(label in labels for label in required.values()):
                    raise ValueError("IRDAI table headers changed.")
                headers = {key: labels.index(label) for key, label in required.items()}
                recognised += 1
                continue
            if headers is None or not cells or not any(cell.text() for cell in cells):
                continue
            if len(cells) <= max(headers.values()):
                raise ValueError("Incomplete IRDAI row.")
            values = {key: cells[index].text() or None for key, index in headers.items()}
            links = [node.attrs.get("href") for node in cells[headers["url"]].nodes("a") if node.attrs.get("href")]
            if links:
                values["url"] = urljoin(IRDAI_GROS_URL, links[0])
            validated = _validated({**values, "source_url": IRDAI_GROS_URL})
            insurers.append(DirectoryValue(name=validated["name"], email=validated["email"], phone=validated["phone"], url=validated["url"]))
            table_count += 1
        if headers is not None and not table_count:
            raise _EmptySource()
    if recognised and recognised != 2:
        raise ValueError("An IRDAI insurer table is missing.")
    return insurers


@dataclass(frozen=True)
class _Candidate:
    kind: str
    ref_key: str
    values: dict[str, str | None]


def _candidate(kind: str, ref_key: str, value: DirectoryValue, source_url: str) -> _Candidate:
    return _Candidate(kind, ref_key, _validated({"name": value.name, "email": value.email, "phone": value.phone, "url": value.url, "source_url": source_url}))


async def build_drafts(
    db: Session, *, now: datetime, client: httpx.AsyncClient | None = None,
    sleep: Callable[[int], Awaitable[object]] = asyncio.sleep,
) -> BuildOutcome:
    requested = False

    async def request(
        session: httpx.AsyncClient, method: Literal["get", "post"], url: str, *, data: dict[str, str] | None = None,
    ) -> httpx.Response:
        nonlocal requested
        if requested:
            await sleep(REQUEST_GAP_SECONDS)
        requested = True
        response = await session.get(url) if method == "get" else await session.post(url, data=data)
        response.raise_for_status()
        return response

    async def fetch(source: str, session: httpx.AsyncClient) -> list[_Candidate]:
        if source == "irdai_gro_list":
            response = await request(session, "get", IRDAI_GROS_URL)
            return [_candidate("insurer", row.name, row, IRDAI_GROS_URL) for row in parse_irdai_gros(response.text)]
        initial = await request(session, "get", AMFI_MEMBERS_URL)
        action, state, options = _amfi_form(initial.text)
        candidates = []
        for index, (value, name) in enumerate(options):
            if index:
                fresh = await request(session, "get", AMFI_MEMBERS_URL)
                action, state, fresh_options = _amfi_form(fresh.text)
                if (value, name) not in fresh_options:
                    raise ValueError("AMFI fund-house options changed during the fetch.")
            data = {**state, "__EVENTTARGET": _DROPDOWN, "__EVENTARGUMENT": "", "__LASTFOCUS": "", _DROPDOWN: value}
            response = await request(session, "post", action, data=data)
            row = parse_amfi_member(response.text, name=name)
            candidates.append(_candidate("amc", row.name, row, AMFI_MEMBERS_URL))
        return candidates

    batches: list[list[_Candidate]] = []
    failed_sources: list[str] = []
    for source in ("amfi_members_pages", "irdai_gro_list"):
        try:
            if client is not None:
                batch = await fetch(source, client)
            else:
                async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, event_hooks=client_hooks(source)) as owned:
                    batch = await fetch(source, owned)
            if not batch:
                raise _EmptySource()
            batches.append(batch)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            failed_sources.append(source)
            if isinstance(error, _EmptySource):
                print(f"SOURCE_EMPTY_ALERT source={source}")
    registrars = db.query(IntermediaryRegister).filter_by(kind="rta").all()
    if registrars:
        source_url = str(httpx.URL(FIRST_PAGE_URL).copy_set_param("intmId", "10"))
        batches.append([_candidate("rta", row.reg_no, DirectoryValue(row.name, row.email, row.phone), source_url) for row in registrars])
    else:
        failed_sources.append("sebi_rta_register")
        print("SOURCE_EMPTY_ALERT source=sebi_rta_register")

    new_drafts = changed = unchanged = 0
    for batch in batches:
        for candidate in batch:
            row = db.query(EscalationEntry).filter_by(kind=candidate.kind, ref_key=candidate.ref_key).first()
            if row is None:
                row = EscalationEntry(kind=candidate.kind, ref_key=candidate.ref_key, name=candidate.values["name"],
                                      source_url=candidate.values["source_url"], status="draft")
                db.add(row)
                new_drafts += 1
            else:
                baseline = row.fetched_value if row.fetched_value is not None else _snapshot(row)
                if candidate.values == baseline:
                    unchanged += 1
                elif row.verified_on is not None and candidate.values != _snapshot(row):
                    row.status = "changed"
                    changed += 1
                else:
                    if row.verified_on is not None:
                        row.status = "verified"
                    unchanged += 1
            row.fetched_value = candidate.values
            row.fetched_at = now
            db.flush()
    if changed:
        print(f"DIRECTORY_CHANGED_ALERT count={changed}")
    return BuildOutcome(new_drafts, changed, unchanged, failed_sources)
