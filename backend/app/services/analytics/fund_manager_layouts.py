# backend/app/services/analytics/fund_manager_layouts.py
"""Fund-manager extraction, one function per factsheet layout (attribute 04).

AMCs don't share a layout: the 9 Oct catalogue of every AMC's factsheet
(Docs/analytics/2026-10-09-attribute-04-factsheet-layouts.md) found six families, and a
single "generic" regex matched 5 AMCs of 22. Readers take one page of pypdfium2 text
and optionally its word boxes, returning one SchemePage, several SchemePages, or
no schemes. The registry (fund_manager_resolvers.py) selects each AMC's layout."""
from __future__ import annotations

import inspect
import re
from dataclasses import dataclass, field
from typing import Callable

Word = tuple[float, float, float, float, str]  # PDF coordinates, never financial values

# "Mrs" before "Mr", and a word boundary, so "Mrs. A" loses all of "Mrs." and "Mrinal" keeps its "Mr".
_TITLE = re.compile(r"^(?:Mrs|Mr|Ms|Dr)\b\.?\s*")
_ISIN = re.compile(r"\bINF[0-9A-Z]{9}\b")
_CATEGORY = re.compile(r"Category(?: of (?:the )?Scheme)?\s*:?\s*([A-Za-z&/ -]{3,40}?Fund)\b")
_MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
_DATE = rf"{_MONTH}\s*\d{{1,2}},?\s*\d{{4}}"
# Lines that end a heading: the scheme-type sentence and running headers.
_HEADING_STOP = re.compile(
    r"^(an open[- ]ended|open[- ]ended|type of scheme|\(erstwhile|product label|this product|"
    r"past performance|data as on|additional disclosure|an? (?:interval|close))", re.I)
_RUNNING_HEADER = re.compile(r"^(\d+|\d+ \| \w+ \d{4}|For Product label.*|\.{3,}Contd.*)$")


@dataclass(frozen=True)
class SchemePage:
    heading: str
    managers: list[dict]
    isins: list[str] = field(default_factory=list)
    category: str | None = None


def _clean_name(raw: str) -> str:
    return " ".join(_TITLE.sub("", raw.strip()).split())


def _first_line_heading(page: str, max_lines: int = 3) -> str:
    """HDFC, Edelweiss: the first line that isn't a running header, joined with its wrapped
    continuation, stopping at the scheme-type sentence."""
    out: list[str] = []
    for line in (l.strip() for l in page.splitlines()):
        if not line or _RUNNING_HEADER.match(line):
            if out:
                break
            continue
        if _HEADING_STOP.match(line):
            break
        out.append(line)
        if len(out) == max_lines:
            break
    # HDFC prints "[(Erstwhile …)" / "[An open ended …" right after the name.
    return _TYPE_CUT.split(" ".join(out))[0]


def _brand_line_heading(page: str, prefix: str) -> str:
    """Nippon, ABSL, Kotak: return tables and notes come first on the page, so the name is
    the first line starting with the AMC's brand ("Nippon India …"), cut at any scheme-type
    text on the same line and joined with the next line when the name wraps."""
    lines = [l.strip() for l in page.splitlines() if l.strip()]
    for i, line in enumerate(lines):
        if line.lower().startswith(prefix.lower()):
            name = _TYPE_CUT.split(line)[0]
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if name.endswith(("&", "-")) or (line.isupper() and nxt.isupper() and len(nxt) < 40
                                              and not nxt.startswith("(") and not _HEADING_STOP.match(nxt)):
                name = f"{name} {_TYPE_CUT.split(nxt)[0]}"
            return name
    return ""


_TYPE_CUT = re.compile(r"\s+(?:-\s+An open|NSE Symbol|BSE Scrip|\(|\[)|\s+-?\d+(?:\.\d+)?%")


def _page(heading: str, managers: list[dict], page: str) -> SchemePage | None:
    if not heading or not managers:
        return None
    category = _CATEGORY.search(page)
    return SchemePage(heading, managers, sorted(set(_ISIN.findall(page))), category.group(1).strip() if category else None)


def bullets_slash(page: str) -> list[dict] | None:
    """Nippon, Edelweiss: "Name of Fund Managers • Mr. A • Mr. B (Assistant Fund Manager)
    Total Experience 30 / 14  Managing Since: August 2007 / August 2024"."""
    names = re.search(r"Name of Fund Managers?\s*:?(.*?)Total\s*Experience", page, re.S)
    if not names:
        return None
    managers = []
    for raw in (n for n in re.split(r"•", names.group(1)) if n.strip()):
        role = re.search(r"\(([^)]*)\)", raw)
        managers.append({"name": _clean_name(re.sub(r"\([^)]*\)", "", raw)),
                         "role": role.group(1).strip() if role else None, "since_raw": None})
    since = re.search(r"Managing\s*[Ss]ince\s*:?(.*?)(?:Minimum (?:Additional )?Investment|Load Structure|Benchmark|$)", page, re.S)
    dates = [d.strip() for d in " ".join(since.group(1).split()).split("/")] if since else []
    for manager, date_raw in zip(managers, dates):
        manager["since_raw"] = date_raw or None
    return managers


def hdfc_table(page: str) -> list[dict] | None:
    """HDFC: "FUND MANAGER ¥ / Name Since Total Exp / Rahul Baijal July 29, 2022 Over 25 years /
    Bhagyesh Kagalkar (Gold/Silver Instruments) August 26,2026 …" -- no Mr., dates wrap.

    Nov 2026: the header reads "Name Managing Since Total Exp" (left glued to the first name,
    "Name Managing Since Total Exp Rahul Baijal", until both headers were stripped) and the
    block can run straight into "MINIMUM INVESTMENT" with no allotment/NAV/AUM line between."""
    block = re.search(r"FUND MANAGER(?: DETAILS)?\s*¥?(.*?)(?:DATE OF ALLOTMENT|NAV\s*\(|ASSETS UNDER|MINIMUM INVESTMENT)", page, re.S)
    if not block:
        return None
    text = re.sub(r"Name\s+(?:Managing\s+)?Since\s+Total\s+Exp", " ", " ".join(block.group(1).split()))
    managers = [
        # A bracketed "(Ashish Shah w.e.f September 11, 2026)" announces a handover, not a role:
        # the file describes the fund at its month-end, so the listed manager stays.
        {"name": _clean_name(m.group("name")), "since_raw": m.group("since"),
         "role": None if m.group("role") and re.search(r"w\.e\.f", m.group("role")) else m.group("role")}
        for m in re.finditer(rf"(?P<name>[A-Z][A-Za-z.' ]+?)\s*(?:\((?P<role>[^)]*)\))?\s*(?P<since>{_DATE})\s*Over\s*\d+\s*years", text)
    ]
    # "¥ Fund Manager for Overseas Investments: Mr. Dhruv Muchhal (since June 22, 2023) …
    # Mr. Gopal Agrawal w.e.f. September 01, 2026" -- co-managers for the fund's overseas
    # sleeve, printed as a footnote under the table (A04 Run 1 ruling: they're managers too).
    footnote = re.search(r"Fund Manager for Overseas Investments\s*:(.*?)(?:€|Please refer|$)", " ".join(page.split()))
    if footnote:
        for m in re.finditer(rf"((?:Mrs|Mr|Ms|Dr)\.?\s*[A-Z][A-Za-z.' ]+?)\s*(?:\(since\s*({_DATE})\)|w\.e\.f\.?\s*({_DATE}))", footnote.group(1)):
            managers.append({"name": _clean_name(m.group(1)), "role": "Overseas Investments", "since_raw": m.group(2) or m.group(3)})
    return managers


def kotak_line(page: str) -> list[dict] | None:
    """Kotak: "Fund Manager*: Mr. Harsha Upadhyaya" (names joined by & / , / and; a new
    manager can carry "(w.e.f. June 01, 2026)"). No managing-since dates otherwise."""
    line = re.search(r"Fund Manager\*:\s*(.+?)(?:\n\s*\n|AAUM|AUM|Benchmark|Allotment|$)", page, re.S)
    if not line:
        return None
    managers = []
    # Names are joined by "&", ",", "and" -- or just a line break before the next "Mr.".
    for raw in re.split(r"&|,(?![^()]*\))|\band\b|(?=\b(?:Mr|Ms|Mrs|Dr)\.)", " ".join(line.group(1).split())):
        since = re.search(rf"\((?:w\.e\.f\.?|effective)\s*({_DATE})\)", raw)
        name = _clean_name(re.sub(r"\(.*", "", raw))
        if re.fullmatch(r"[A-Z][a-z]+(?: [A-Z][A-Za-z.]+)+", name):
            managers.append({"name": name, "role": None, "since_raw": since.group(1) if since else None})
    return managers


def absl_line(page: str) -> list[dict] | None:
    """ABSL: "Fund Manager - Mr. Harish Krishnan  Managing the Fund Since: January 07, 2026"
    (one or more). Replaces the plan's earlier comma-line guess, which the real file doesn't use."""
    managers = [
        {"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
        for m in re.finditer(rf"Fund Manager\s*[-:]\s*((?:(?:Mr|Ms|Dr)\.?\s*)?[A-Z][A-Za-z.' ]+?)\s+Managing the Fund Since\s*:?\s*({_DATE})", " ".join(page.split()))
    ]
    return managers


def abakkus_bullets(page: str) -> list[dict] | None:
    """September 2026: bullet names with sleeve roles; since dates labelled by name.

    The name block prints 'Abhishek K S', while the date block sometimes prints
    'Abhishek KS'. Compare whitespace-free names, never pair by column/text order.
    """
    text = " ".join(page.split())
    block = re.search(r"Name of Fund Managers[:;](.*?)(?:Total Experience|Minimum SIP|Performance of scheme)", text)
    if not block:
        return None
    dates = {
        re.sub(r"\s", "", _clean_name(m.group(1))): m.group(2).strip()
        for m in re.finditer(r"((?:Mr|Ms|Mrs|Dr)\.?\s+[A-Za-z. ]+?)\s*\((\d{1,2}(?:st|nd|rd|th)? [A-Za-z]+ \d{4})\)", text)
    }
    return [
        {"name": _clean_name(m.group(1)), "role": m.group(2).strip(),
         "since_raw": dates.get(re.sub(r"\s", "", _clean_name(m.group(1))))}
        for m in re.finditer(r"•\s*((?:Mr|Ms|Mrs|Dr)\.?\s+[A-Za-z. ]+?)\s*\(([^)]+)\)", block.group(1))
    ]


def _absl_scheme_heading(page: str) -> str:
    """The scheme title immediately precedes Type of Scheme, after metrics.

    Earlier brand lines name creation units or underlying holdings, not this fund.
    """
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if line.startswith("Type of Scheme:"):
            for j in range(i - 1, max(-1, i - 4), -1):
                if lines[j].startswith("Aditya Birla Sun Life"):
                    return " ".join(lines[j:i])
    return ""


def canara_scheme_managers(page: str) -> list[dict] | None:
    """Use individual scheme pages, never the flattened multi-fund snapshots."""
    block = re.search(r"FUND MANAGER:\s*(.*?)DATE OF ALLOTMENT:", page, re.S)
    if not block:
        return None
    text = " ".join(block.group(1).split())
    names = list(re.finditer(r"(?:Mr|Ms|Mrs|Dr)\.\s*([A-Za-z. ]+?)\s*\(", text))
    managers = []
    for i, name in enumerate(names):
        detail = text[name.end():names[i + 1].start() if i + 1 < len(names) else len(text)]
        since = re.search(r"Managing fund since\s*([^&()]+?)\s*&\s*Overall", detail)
        role = re.search(r"(?:^|\()(For [^)]+|Dedicated Fund Manager [^)]+)\)", detail)
        # A name without a parseable date is still a manager; dropping it would leave a
        # partial list that looks complete (Run 3 review).
        managers.append({"name": _clean_name(name.group(1)), "role": role.group(1).strip() if role else None,
                         "since_raw": since.group(1).strip() if since else None})
    return managers


def _canara_heading(page: str) -> str:
    heading = _brand_line_heading(page, "CANARA ROBECO ").split("(", 1)[0].strip()
    return re.sub(r"[*#^$~@&]+$", "", heading).strip()


def _hsbc_heading(page: str) -> str:
    for line in page.splitlines():
        if line.strip().startswith("HSBC "):
            return re.sub(r"\s+(?:ID\s+)?HSBC Mutual Fund.*$", "", line.strip())
    return ""


def helios_experience(page: str) -> list[dict] | None:
    block = re.search(r"Name of Fund Managers:(.*?)Minimum Investment", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": m.group(2), "since_raw": m.group(3)}
            for m in re.finditer(rf"((?:Mr|Ms|Mrs|Dr)\.\s*[A-Za-z. ]+?)\s*(?:\(([^)]+)\))?\s+Total Experience:\s*\d+ years\s+Managing Since:\s*(Inception|{_DATE})", " ".join(block.group(1).split()))]


def _groww_heading(page: str) -> str:
    # Scheme titles print GROWW; portfolio holdings print Groww.
    return _brand_line_heading("\n".join(line for line in page.splitlines()
                                        if not line.lstrip().startswith("Groww ")), "GROWW ")


def groww_scheme_managers(page: str) -> list[dict] | None:
    """Manager details on individual scheme pages; summary tables are excluded."""
    if not re.search(r"^GROWW ", page, re.M) or "FUND MANAGER" not in page:
        return None
    text = " ".join(page.split())
    names = list(re.finditer(r"(?:Mr|Ms|Mrs|Dr)\.\s*([A-Z][A-Za-z. ]+?)(?=\s*\(|\s+-|\s+Total experience)", text))
    managers = []
    for i, name in enumerate(names):
        detail = text[name.end():names[i + 1].start() if i + 1 < len(names) else len(text)].strip()
        if re.search(r"ceased to be (?:a )?(?:FM|fund manager)", detail, re.I):
            continue  # "(Ceased to be FM Sep 10, 2026)": a departed manager, not a current one
        since = re.search(r"\(Managing (?:Fund )?Since\s+([^()]+)\)", detail, re.I)
        role = re.match(r"\(((?:[^()]|\([^()]*\))+)\)", detail)
        role_raw = role.group(1).strip() if role and not role.group(1).lower().startswith("managing") else None
        if detail.startswith("-"):
            role_raw = detail[1:].split("(", 1)[0].strip()
        managers.append({"name": _clean_name(name.group(1)), "role": role_raw,
                         "since_raw": since.group(1).strip() if since else None})
    return managers


def _dsp_heading(page: str) -> str:
    # Overseas holdings captions also start with DSP but carry an 'as of' date.
    return _brand_line_heading("\n".join(line for line in page.splitlines() if " as of " not in line), "DSP ")


def dsp_experience(page: str) -> list[dict] | None:
    """Individual DSP scheme pages: each name precedes its experience and since."""
    block = re.search(r"FUND MANAGER\s+(.*?)(?:NAV AS ON|BSE & NSE SCRIP CODE)", page, re.S)
    if not block:
        return None
    return [
        {"name": _clean_name(m.group(1)), "role": m.group(2), "since_raw": m.group(3)}
        for m in re.finditer(
            rf"([A-Z][A-Za-z. ]+?)\s*(?:\(([^)]+)\))?\s+Total work experience of (?:over )?\d+ years\.\s*Managing (?:this|the) (?:Scheme|scheme|fund) since\s+({_MONTH}\s+(?:\d{{1,2}},\s*)?\d{{4}})",
            " ".join(block.group(1).split()))
    ]


def capitalmind_table(page: str) -> list[dict] | None:
    """August 2026 scheme pages: name / experience / since in separate rows."""
    block = re.search(r"Fund Manager Details\s*Name\s*Experience\s*Managing\s*Since(.*?)Minimum Investment", page, re.S)
    if not block:
        return None
    return [
        {"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
        for m in re.finditer(rf"([A-Z][A-Za-z. ]+?)\s+\d+(?:\.\d+)?\+?\s*yrs\s+(Inception|{_MONTH}\s+\d{{4}})", " ".join(block.group(1).split()))
    ]


def sundaram_managers(page: str) -> list[dict] | None:
    block_names = re.search(r"Name of Fund Managers:(.*?)Total Experience", page, re.S)
    if not block_names:
        return None
    managers = []
    by_ordinal = {}
    # The September 2026 file prints "I. Clyton Richard Fernandes; II. Bharath S" with a bullet (a private-use or
    # replacement character once extracted) before each line: split on those and on ";" and ",", and drop the
    # printed ordinal ("I.", "II.", "IV.") so the stored name is the person's own.
    for raw in re.split(r"[•�;,]", block_names.group(1)):
        if not raw.strip():
            continue
        role = re.search(r"\(([^)]+)\)", raw)
        ordinal = re.match(r"\s*([IVX]+)\.", raw)
        name = _clean_name(re.sub(r"^\s*[IVX]+\.\s*", "", re.sub(r"\([^)]*\)", "", raw)))
        if not name or any(m["name"] == name for m in managers):
            continue
        managers.append({"name": name, "role": role.group(1) if role else None, "since_raw": None})
        if ordinal:
            by_ordinal[ordinal.group(1)] = managers[-1]
    block = re.search(r"Managing Since:(.*?)Minimum Investment", page, re.S)
    if block:
        for match in re.finditer(rf"(\d{{1,2}} {_MONTH} \d{{4}})\s*\(([^)]+)\)", " ".join(block.group(1).split())):
            for label in re.split(r"\s*&\s*", match.group(2)):
                # The file labels dates with printed first names ("Madan" for Madanagopal).
                named = [m for m in managers if m["name"].split()[0].startswith(label)]
                if len(named) == 1:
                    named[0]["since_raw"] = match.group(1)
        # The November 2026 file turns it round: "(I) 04 Oct 2024; (II, III) 01-Jan-2022", keyed by
        # the ordinal printed beside each name. An ordinal with no name (a misprint) is left undated.
        for match in re.finditer(rf"\(([IVX]+(?:\s*[,&]\s*[IVX]+)*)\)\s*:?\s*(\d{{1,2}}[ -]{_MONTH}[ -]\d{{4}})",
                                 " ".join(block.group(1).split())):
            for label in re.split(r"\s*[,&]\s*", match.group(1)):
                if label in by_ordinal:
                    by_ordinal[label]["since_raw"] = match.group(2).replace("-", " ")
    return managers


def _sundaram_heading(page: str) -> str:
    # A renamed scheme's title carries "(Formerly ...)" and wraps: without this the old name's
    # tail line was taken as the heading, and six debt and hybrid funds were missed.
    renamed = re.search(r"(Sundaram [^\r\n(]+?)\s*\(\s*Formerly[^()]*\)\s*Type Of Scheme:", page)
    if renamed:
        return renamed.group(1)
    match = re.search(r"(Sundaram [^\r\n]+)(?:\s*(Fund - Series [IVX]+))?\s*Type Of Scheme:", page)
    return " ".join(part.strip() for part in match.groups() if part) if match else ""


def zerodha_managers(page: str) -> list[dict] | None:
    block = re.search(r"Name of Fund Managers(.*?)Minimum Investment", " ".join(page.split()))
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": m.group(2), "since_raw": m.group(3)}
            for m in re.finditer(rf"((?:Mr|Ms)\. [A-Za-z ]+?)\s*(?:\(([^)]+)\)\s*)?Total Experience: \d+ years Managing Since: ({_MONTH} \d{{4}})", block.group(1))]


def unifi_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager\s*\(Managing since inception\)(.*?)Tier [I1] Benchmark", page, re.S)
    if not block:
        return None
    return [{"name": m.group(1).strip(), "role": m.group(2).strip(), "since_raw": "inception"}
            for m in re.finditer(r"^([A-Za-z ]+) – ([^\r\n]+)", block.group(1), re.M)]


def _unifi_heading(page: str) -> str:
    match = re.search(r"Name of the Fund (Unifi [^\r\n]+)", page)
    return match.group(1).strip() if match else ""


def quantum_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Managers? Experience Managing Fund Since(.*)", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": m.group(2) or m.group(3), "since_raw": m.group(4)}
            for m in re.finditer(rf"((?:Mrs|Mr|Ms)\. [A-Za-z]+ [A-Za-z]+)\s*(?:\(([^)]+)\)\s*| - (Fund Manager)\s*)?\d+ years ({_DATE})", " ".join(block.group(1).split()))]


def _quantum_heading(page: str) -> str:
    found = re.search(r"(Quantum [^\r\n]+)\s*An [Oo]pen", page)
    return found.group(1).strip() if found else ""


# November 2026: most scheme pages draw names, dates or the whole manager block as outlines, so
# the text layer loses them ("• Mr." with no name). Read the "Fund Manager wise Performance" pages
# instead, which print every scheme's managers and since dates as text. Flexi Cap (under a year
# old) is not listed there and is not read.
_QUANTUM_SINCE = re.compile(
    rf"(?:Mr|Ms|Mrs)\. ([A-Z][A-Za-z]+(?: [A-Z][A-Za-z.]+)+) is managing the scheme since ({_DATE})\.")
_QUANTUM_COUNT = re.compile(r"(?:Mr|Ms|Mrs)\. ([A-Z][A-Za-z]+(?: [A-Z][A-Za-z.]+)+) manages \d+")
# The "ti", "fi" and "ft" ligatures extract as a space on these pages. Exact fragments only.
_QUANTUM_LIGATURES = (("Diversi ed", "Diversified"), ("Ac ve", "Active"), ("Mul Asset", "Multi Asset"),
                      ("Alloca on", "Allocation"), ("Ni y", "Nifty"))


def quantum_performance(page: str) -> list[SchemePage]:
    """One block per scheme: title, one "is managing the scheme since" line each, "Period",
    returns, then a footnote counting every manager's schemes. A block whose two manager
    lists differ is skipped, so a name missing from the text never leaves a partial list."""
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    result = []
    for i in range(1, len(lines)):
        if not _QUANTUM_SINCE.fullmatch(lines[i]) or _QUANTUM_SINCE.fullmatch(lines[i - 1]):
            continue
        managers, j = [], i
        while j < len(lines) and (found := _QUANTUM_SINCE.fullmatch(lines[j])):
            managers.append({"name": found.group(1), "role": None, "role_not_printed": True, "since_raw": found.group(2)})
            j += 1
        heading = lines[i - 1]
        footnote = " ".join(lines[j:]).partition("Quantum Mutual Fund.")
        if (not heading.startswith("Quantum ") or j == len(lines) or lines[j] != "Period" or not footnote[1]
                or "is managing the scheme" in footnote[0]
                or set(_QUANTUM_COUNT.findall(footnote[0])) != {m["name"] for m in managers}):
            continue
        for broken, printed in _QUANTUM_LIGATURES:
            heading = heading.replace(broken, printed)
        result.append(SchemePage(heading, managers))
    return result


def quantum_pages(page: str) -> SchemePage | list[SchemePage] | None:
    if "Fund Manager wise Performance" in page:
        return quantum_performance(page)
    return _reader(quantum_managers, _quantum_heading)(page)


def quant_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager Details(.*?)Minimum Investment", page, re.S)
    if not block:
        return None
    return [{"name": m.group(1).strip(), "role": None, "since_raw": m.group(2)}
            for m in re.finditer(rf"Name of Fund Manager: ([A-Za-z ]+?) Total Experience: \d+ (?:Years|Months) Managing Since: (\d{{1,2}} {_MONTH} \d{{4}})", " ".join(block.group(1).split()))]


def ppfas_managers(page: str) -> list[dict] | None:
    block = re.search(r"Name of the Fund Managers:(.*?)Minimum Investment", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": m.group(2).strip(), "since_raw": m.group(3)}
            for m in re.finditer(rf"((?:Mr|Ms)\. [A-Za-z]+ [A-Za-z]+)\s*(?::| -)\s*(.*?) Total Experience: \d+ Years Managing Since: (Since Inception|{_DATE})", " ".join(block.group(1).split()))]


def nj_managers(page: str) -> list[dict] | None:
    names = re.search(r"Name of the Fund Managers?:(.*?)Work Experience:", page, re.S)
    since = re.search(r"Managing (?:the Scheme )?Since:(.*?)(?:Total Expense Ratio|QUANTITATIVE|\*Please|$)", page, re.S)
    if not names:
        return None
    printed = re.findall(r"Mr\.\s*([A-Za-z]+\s+[A-Za-z]+)", " ".join(names.group(1).split()))
    dates = {}
    if since:
        note = " ".join(since.group(1).split())
        for clause in re.finditer(rf"((?:Mr\.\s*[A-Za-z]+\s+[A-Za-z]+(?:\s+and\s+)?)+)\s+(?:(?:is|are)\s+)?managing\s+(?:the\s+)?scheme\s+(?:since|from)\s+(?:since\s+)?(inception|{_DATE})", note):
            for name in re.findall(r"Mr\.\s*([A-Za-z]+\s+[A-Za-z]+)", clause.group(1)):
                dates[name] = clause.group(2)
    return [{"name": name, "role": None, "since_raw": dates.get(name)} for name in printed]


def lic_summary(page: str, words: list[Word]) -> list[SchemePage]:
    """LIC's printed summary: associate cells by position, never PDF text order.

    Individual scheme titles are artwork in this file; only the text-labelled
    summary with its verified three manager/since column pairs is supported.
    """
    if "Fund Manager Details" not in page or "Fund Manager 3" not in page or not words:
        return []
    def mid(word):
        return (word[1] + word[3]) / 2
    def lines(cell):
        grouped = []
        for word in sorted(cell, key=lambda w: (-mid(w), w[0])):
            if not grouped or abs(mid(word) - mid(grouped[-1][0])) > 4:
                grouped.append([word])
            else:
                grouped[-1].append(word)
        return [(sum(mid(w) for w in row) / len(row), " ".join(w[4] for w in sorted(row, key=lambda w: w[0]))) for row in grouped]
    anchors = sorted((w for w in words if w[4] == "LIC" and w[0] < 40), key=mid, reverse=True)
    roles = [w for w in words if w[4] in {"Equity", "Debt", "Commodity", "Equity/Arbitrage"} and w[0] >= 160]
    result = []
    for index, anchor in enumerate(anchors):
        y = mid(anchor)
        upper = (mid(anchors[index - 1]) + y) / 2 if index else y + 8
        lower = (mid(anchors[index + 1]) + y) / 2 if index + 1 < len(anchors) else y - 11
        heading = " ".join(w[4] for w in sorted(words, key=lambda w: w[0]) if w[0] < 160 and abs(mid(w) - y) < 4)
        managers = []
        for name_left, date_left, date_right in [(160, 240, 295), (295, 355, 410), (410, 480, 540)]:
            names = lines([w for w in words if name_left <= w[0] < date_left and lower < mid(w) < upper])
            dates = lines([w for w in words if date_left <= w[0] < date_right and lower < mid(w) < upper])
            header = sorted((w for w in roles if name_left <= w[0] < date_left and mid(w) > y + 5), key=mid)
            role = header[0][4] if header else None
            for name_y, name in names:
                nearby = [(abs(date_y - name_y), raw) for date_y, raw in dates if abs(date_y - name_y) < 4]
                if not nearby or not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)+", name):
                    continue
                since = min(nearby)[1]
                if not re.fullmatch(_DATE, since):
                    continue
                managers.append({"name": name, "role": role, "since_raw": since})
        if heading.startswith("LIC MF ") and managers:
            result.append(SchemePage(heading, managers))
    return result


def _mirae_heading(page: str) -> str:
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if line.startswith("MIRAE ASSET"):
            title = [line]
            for following in lines[i + 1:]:
                if not following.replace("FoF", "FOF").isupper() or following.startswith(("NSE Symbol", "BSE Code", "(")):
                    break
                title.append(following)
            return " ".join(title)
    return ""


def mirae_managers(page: str) -> list[dict] | None:
    if not _mirae_heading(page):
        return None  # summary columns and performance tables aren't scheme pages
    names = re.search(r"Name of Fund Managers:(.*?)(?:Lump sum Amount|Minimum Investment)", page, re.S)
    if names:
        return [{"name": _clean_name(m.group(1)), "role": None,
                 "since_raw": re.sub(r"(\d)\s+(st|nd|rd|th)\b", r"\1\2", " ".join(m.group(2).split()))}
                for m in re.finditer(r"((?:Mr|Ms)\.\s*.*?)\s*Total Experience:.*?Managing Since:\s*(.*?)(?=(?:Mr|Ms)\.|$)", names.group(1), re.S)]
    # Passive pages repeat names with their start dates in the performance caption.
    info = re.search(r"Fund Managers[@*]?\s*:\s*(.*?)Allotment Date", page, re.S)
    if info:
        dates = {_clean_name(m.group(1).rstrip("@* ")): " ".join(m.group(2).split())
                 for m in re.finditer(r"((?:Mr|Ms)\.\s*[^()\r\n]+?)\s*\(since\s+([^)]*)\)", page)}
        out = []
        for m in re.finditer(r"((?:Mr|Ms)\.\s*[^()\r\n]+)(?:\s*\(([^)]*)\))?", info.group(1)):
            name = _clean_name(m.group(1).rstrip("@* "))
            out.append({"name": name, "role": m.group(2), "since_raw": dates.get(name)})
        return out or None
    return None


def _uti_heading(page: str) -> str:
    for line in page.splitlines():
        title = line.strip().split("(")[0].strip()
        if title.startswith("UTI ") and title.isupper():
            return title
    return ""


def uti_managers(page: str) -> list[dict] | None:
    if "Date of inception/allotment" not in page or "Investment Objective" not in page:
        return None  # reject biographies and repeated performance-only pages
    block = re.split(r"(?:\r?\n)Investment Objective\s*(?:\r?\n)", page, maxsplit=1)[0]
    out = []
    for m in re.finditer(r"((?:Mr|Ms)\.?\s+[^,()\r\n]+?)(?=\s*[,(-]).*?Managing\s+(?:the|this)\s+scheme\s+Since\s+(.*?)\s*Total Exp:", block, re.S | re.I):
        role = re.search(r"(Assistant Fund Manager|Asst\. Fund Manager|Equity Portion|Debt Portion)", m.group(0))
        out.append({"name": _clean_name(m.group(1)), "role": role.group(1) if role else None,
                    "since_raw": " ".join(m.group(2).split()).rstrip(".")})
    return out or None


def choice_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager\(s\)(.*?)Fund Size", page, re.S)
    if not block:
        return None
    # Names can carry dots, hyphens and apostrophes ("Ajay Kr. Sharma", "D'Souza-Mehta").
    return [{"name": _clean_name(" ".join(m.group(1).split())), "role": None, "since_raw": " ".join(m.group(2).split())}
            for m in re.finditer(r"((?:(?:Mr|Ms|Mrs|Dr)\.\s*)?[A-Z][A-Za-z.'\- ]+?)\s*\(Managing Since ([^)]*)\)", block.group(1))] or None


def _choice_heading(page: str) -> str:
    return next((line.strip() for line in page.splitlines()
                 if re.fullmatch(r"Choice [A-Za-z0-9 &-]+(?:Fund|ETF)", line.strip())), "")


def pgim_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager:(.*?)Benchmark:", page, re.S)
    if not block:
        return None
    out = []
    # The role parenthetical never starts with "w.e.f." -- that opens the next manager.
    for m in re.finditer(r"\(w\.e\.f\.\s*([^)]*)\)\s*((?:Mr|Ms)\.?\s*[^()]+)(?:\((?!w\.e\.f)([^)]*)\))?", block.group(1)):
        role = " ".join(m.group(3).split()) if m.group(3) else None
        if role and role.startswith("Over "):
            role = None  # experience is not a role
        # A name with no parenthetical runs up to the next "(w.e.f." -- drop the separator it carries.
        name = re.sub(r"(?:\s*(?:[;,&]|\band\b))+\s*$", "", _clean_name(m.group(2)))
        out.append({"name": name, "role": role, "since_raw": " ".join(m.group(1).split())})
    return out or None


def _pgim_heading(page: str) -> str:
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if line == "PGIM INDIA" and i:
            title = [lines[i - 1]]
            j = i - 2
            while j >= 0 and lines[j].isupper() and not lines[j].startswith(("RISKOMETER", "AMFI")):
                title.insert(0, lines[j])
                j -= 1
            return "PGIM INDIA " + " ".join(title)
    return ""


def _axis_heading(page: str) -> str:
    found = re.search(r"(?m)^(AXIS [A-Z0-9 &'’:/.-]+?)(?: FACTSHEET| Portfolio Snapshot)?\s*$", page)
    return found.group(1).strip() if found else ""


def axis_managers(page: str) -> list[dict] | None:
    if not _axis_heading(page) or "FUND MANAGER" not in page:
        return None
    text = " ".join(page.split())
    found = [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
             for m in re.finditer(r"([A-Z][A-Za-z'’.-]*(?:\s+[A-Z][A-Za-z'’.-]*)*) is managing the scheme since (.*?) and (?:he|she) manages", text)]
    if not found:
        # One labelled scheme per page; keep its printed names without pairing
        # the separate experience/date columns by text order.
        block = re.search(r"((?:Mr|Ms)\..*?)Work experience", text)
        if block:
            found = [{"name": _clean_name(m.group(1)), "role": None, "since_raw": None}
                     for m in re.finditer(r"((?:Mr|Ms)\.\s*.*?)(?=(?:Mr|Ms)\.|\(|$)", block.group(1))]
    for manager in found:
        role = re.search(r"(?:Mr|Ms)\.\s*" + re.escape(manager["name"]) + r"\s*\(([^)]+)\)", text)
        if role:
            manager["role"] = role.group(1)
    return found or None


def axis_pages(page: str, words: list[Word] | None = None) -> SchemePage | None:
    found = _reader(axis_managers, _axis_heading)(page)
    if found is None or not words:
        return found
    def mid(word):
        return (word[1] + word[3]) / 2
    anchors = [w for w in words if w[4] in {"Mr.", "Ms."}]
    for manager in found.managers:
        if manager["since_raw"] is not None:
            continue
        for anchor in anchors:
            neighbors = sorted((w for w in anchors if abs(mid(w)-mid(anchor)) < 3), key=lambda w: w[0])
            i = neighbors.index(anchor)
            right = neighbors[i+1][0] if i+1 < len(neighbors) else anchor[0]+100
            name_line = " ".join(w[4] for w in sorted(words, key=lambda w: w[0])
                                 if anchor[0] <= w[0] < right and abs(mid(w)-mid(anchor)) < 3)
            if manager["name"] not in name_line:
                continue
            # Experience cards are wider than their centred name labels. Use
            # the printed Work headings to bound the date columns, so a word
            # from the neighboring manager's sentence cannot enter this one.
            works = [w for w in words if w[4] == "Work" and mid(anchor)-30 < mid(w) < mid(anchor)]
            if not works:
                continue
            work = min(works, key=lambda w: abs(w[0]-anchor[0]))
            columns = sorted((w for w in works if abs(mid(w)-mid(work)) < 3), key=lambda w:w[0])
            column = columns.index(work)
            width = (columns[column+1][0] - work[0] if column+1 < len(columns)
                     else work[0] - columns[column-1][0] if column else 100)
            left = work[0] - width * 0.18
            right = left + width
            cell = [w for w in words if left <= w[0] < right and mid(anchor)-100 < mid(w) < mid(anchor)-3]
            lines = []
            for word in sorted(cell, key=lambda w: (-mid(w),w[0])):
                if not lines or abs(mid(word)-mid(lines[-1][0])) > 2:
                    lines.append([word])
                else:
                    lines[-1].append(word)
            text = " ".join(w[4] for line in lines for w in sorted(line,key=lambda w:w[0]))
            since = re.search(r"managing this fund since\s+(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+\d{4})", text)
            if since:
                manager["since_raw"] = since.group(1)
            break
    return found


def _icici_heading(page: str) -> str:
    title = re.search(r"performance details provided herein are of\s+(ICICI Prudential [^.]+)\.", page)
    if title:
        return " ".join(title.group(1).split())
    return ""


def icici_managers(page: str) -> list[dict] | None:
    if not _icici_heading(page):
        return None
    return [{"name": _clean_name(m.group(1)), "role": None, "since_raw": " ".join(m.group(2).split())}
            for m in re.finditer(r"((?:Mr|Ms)\.\s*[^.]+?) has been managing this fund since\s*([^.]+)\.", page)] or None


def icici_pages(page: str, words: list[Word] | None = None) -> SchemePage | list[SchemePage] | None:
    if "Fund Manager Details" not in page:
        return _reader(icici_managers, _icici_heading)(page)
    if not words:
        return []
    def mid(word):
        return (word[1] + word[3]) / 2
    def lines(cell):
        grouped = []
        for word in sorted(cell, key=lambda w: (-mid(w), w[0])):
            if not grouped or abs(mid(word) - mid(grouped[-1][0])) > 2:
                grouped.append([word])
            else:
                grouped[-1].append(word)
        return [(sum(mid(w) for w in row) / len(row), " ".join(w[4] for w in sorted(row, key=lambda w: w[0]))) for row in grouped]
    anchors = sorted((w for w in words if w[0] < 50 and w[4].strip('"').lower() in {"icici", "bharat"}), key=mid, reverse=True)
    result = []
    for i, anchor in enumerate(anchors):
        upper = mid(anchor) + 4
        lower = mid(anchors[i + 1]) + 4 if i + 1 < len(anchors) else 25
        row = [w for w in words if lower < mid(w) <= upper]
        heading = " ".join(text for _, text in lines([w for w in row if w[0] < 199])).strip('" ')
        managers = []
        # Columns by each word's centre: a name can start a fraction left of its column
        # ("Masoomi" at x=474.94 against 475, Sep 2026) and split from its surname.
        for left, date_left, right in [(199, 257, 289), (289, 349, 381), (381, 441, 475), (475, 534, 576)]:
            dates = lines([w for w in row if date_left <= (w[0] + w[2]) / 2 < right])
            for y, name in lines([w for w in row if left <= (w[0] + w[2]) / 2 < date_left]):
                since = next((raw.rstrip("/ ") for dy, raw in dates if abs(dy-y) < 2), None)
                clean = name.rstrip("/ ")
                # This table lowercases the surname in one row; the same fund's
                # scheme page prints "Ritesh Lunawat". Keep one manager identity.
                if clean == "Ritesh lunawat":
                    clean = "Ritesh Lunawat"
                managers.append({"name": clean, "role": None, "since_raw": since})
        if heading and managers:
            result.append(SchemePage(heading, managers))
    return result


def iti_managers(page: str) -> list[dict] | None:
    if "SCHEME DETAILS" not in page and "QUANTITATIVE DATA" not in page:
        return None  # never pair the ready-reckoner's summary columns by text order
    block = re.search(r"FUND MANAGER\s*(.*?)(?:PORTFOLIO DETAILS|AUM \(in)", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2).strip()}
            for m in re.finditer(r"((?:Mr|Ms)\.\s*[^()]+)\s*\(Since ([^)]+)\)", block.group(1))] or None


def trust_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager/s \(Managing scheme since\)(.*?)Benchmark", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(re.sub(r"\s+since$", "", m.group(1).strip())), "role": None,
             "since_raw": m.group(2).strip()}
            for m in re.finditer(r"([^\r\n]+)\s*\(([^)]+)\)\s*Total Experience", block.group(1))] or None


def _whiteoak_heading(page: str) -> str:
    title = re.search(r"(?:^|\n)(WhiteOak Capital [^\n]+(?:\nFund)?)(?:\n|$)", page)
    if title:
        return " ".join(title.group(1).split())
    title = re.search(r"Why to Invest in (WhiteOak Capital [^?]+)\s*\?", page)
    return " ".join(title.group(1).split()) if title else ""


def whiteoak_managers(page: str) -> list[dict] | None:
    if not _whiteoak_heading(page):
        return None
    return [{"name": _clean_name(m.group(1)), "role": m.group(2), "since_raw": " ".join(m.group(3).split())}
            for m in re.finditer(r"((?:Mr|Ms)\.\s*[^()\n]+)(?:\s*\(+([^)]+)\))?\s*Managing this [Ss]cheme (?:from|since)\s+(.*?)\s*Total Work Experience", page, re.S)] or None


def _run7_heading(page: str, prefix: str) -> str:
    """These files print the scheme title on one or two lines before its type caption."""
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            title = line
            if not re.search(r"\b(?:Fund|ETF)\b", title, re.I) and i + 1 < len(lines):
                title += " " + lines[i + 1]
            if prefix == "Bank of India " and re.search(r"\d", title):
                continue  # a portfolio holding followed by its allocation
            found = re.match(r"(.+?\b(?:Fund(?: of Funds?)?|ETF(?: Fund of Funds?| FOF)?)\b)", title, re.I)
            if found:
                return found.group(1)
    return ""


def _bandhan_heading(page: str) -> str:
    # Holdings can include other Bandhan funds; only the title preceding the
    # scheme-type sentence identifies this page's fund.
    title = re.search(r"(?m)^(Bandhan[^\n]+(?:\n[^\n]+)?)[\n]Type of Scheme:", page)
    return re.sub(r"[£¥§&@^$¢ß]+$", "", " ".join(title.group(1).split()).split(" (")[0]) if title else ""


def _invesco_heading(page: str) -> str:
    title = _brand_line_heading(page, "Invesco")
    # These two artwork titles lose all word spaces in the actual text layer.
    return {"InvescoIndiaGoldETFFundofFund": "Invesco India Gold ETF Fund of Fund",
            "InvescoIndiaIncomePlusArbitrageActiveFundofFund": "Invesco India Income Plus Arbitrage Active Fund of Fund"}.get(title, title)


def invesco_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager & Experience(.*?)(?:Asset Allocation|$)", page, re.S)
    if not block:
        return None
    return [dict(name=_clean_name(m.group(1)), role=m.group(2), since_raw=m.group(3))
            for m in re.finditer(r"([A-Za-z. ]+)(?: \(([^)]+)\))?\s*Total Experience \d+ Years\s*Experience in managing this fund:\s*Since ([A-Za-z]+ \d{2}, \d{4})", block.group(1))] or None


def _jm_heading(page: str) -> str:
    title = re.search(r"(?m)^(JM[^\n]+(?:\n[^\n]+)?)[\n]An open[- ]ended", page)
    if title:
        return " ".join(title.group(1).split())
    # Debt pages begin with their own title above the portfolio table.
    return _brand_line_heading(page, "JM ") if page.lstrip().startswith("JM ") else ""


def jm_managers(page: str) -> list[dict] | None:
    block = re.search(r"FUND MANAGER DETAILS(.*?)(?:NAV DETAILS|$)", page, re.S)
    if not block:
        return None
    role, managers = None, []
    for m in re.finditer(r"(?P<role>Co Fund Managers|Debt Fund Manager|Advisor for-Asset Allocation)|(?P<name>[A-Za-z. ]+)\s*\(Managing this Scheme since (?P<since>[A-Za-z]+,?\s*(?:\d{1,2},\s*)?\d{4})", block.group(1)):
        if m.group("role"):
            role = "Co Fund Manager" if m.group("role") == "Co Fund Managers" else m.group("role")
        else:
            managers.append(dict(name=_clean_name(m.group("name")).rstrip("."), role=role, since_raw=" ".join(m.group("since").split())))
    return managers or None


def ask_managers(page: str) -> list[dict] | None:
    if "Fund Manager" not in page:
        return None
    return [dict(name=m.group(1).strip(), role=None, since_raw=m.group(2))
            for m in re.finditer(r"([A-Za-z ]+) \(Managing Fund Since ([^)]+)\)", page)] or None


def _sbi_heading(page: str) -> str:
    lines = page.splitlines()
    # Active titles are uppercase; portfolio holdings are mixed case.
    for line in lines:
        if line.startswith("SBI ") and line == line.upper() and re.search(r"\b(?:FUND|FOF)\b", line):
            return {"SBI BANKING AND PSU DEBT FUND": "SBI BANKING & PSU DEBT FUND"}.get(line.strip(), line.strip())
    # Passive artwork titles omit the brand. Preserve the printed title and
    # let the page's ISIN identify the family; never manufacture a scheme name.
    for i, line in enumerate(lines):
        if re.search(r"\b(?:ETF|FUND)\b", line) and i + 1 < len(lines) and lines[i + 1].startswith(("An open", "An Open")):
            title = line.strip().removeprefix("INDEX FUNDS ETFs FOFs ")
            if i and not lines[i - 1].startswith("INDEX FUNDS") and re.match(r"^(?:CRISIL[- ]|NIFTY )", lines[i - 1]):
                title = lines[i - 1].strip() + " " + title
            return title
    for i, line in enumerate(lines):
        if not line.startswith("SBI "):
            continue
        title = " ".join(lines[i:i + 4])
        found = re.match(r"(SBI .+?\b(?:Fund|ETF)\b)", title)
        if found:
            return found.group(1)
    return ""


def sbi_managers(page: str) -> list[dict] | None:
    text = " ".join(page.split())
    block = re.search(r"Name of Fund Managers? Total Experience Managing Since(.*?)(?:TER BER|Date of Inception|Minimum Investment|$)", text)
    name = r"((?:Mr|Ms)\.? [A-Za-z. ]+?)"
    date_text = r"([A-Za-z]+\s*-?\s*\d{4}|\d{1,2}(?:st|nd|rd|th) [A-Za-z]+ \d{4}|[A-Za-z]+ \d{1,2}(?:st|nd|rd|th)\ufffe\d{4})"
    if block:
        role = r"(?: \(([^)]+)\)| -\s*(Equity|Debt|Arbitrage|Commodities)| - \((Co Fund Manager Debt))?"
        pattern = name + r"[*#]?" + role + r"[#]? \d+ years (?:\(?w\.e\.f\.? )?" + date_text
        managers = []
        for m in re.finditer(pattern, block.group(1)):
            managers.append(dict(name=_clean_name(m.group(1)), role=(m.group(2) or m.group(3) or m.group(4) or "").strip() or None, since_raw=m.group(5)))
        return managers or None
    # September 2026 passive file: "Name of Fund Managers Mr. X Total Experience Over 19 Years
    # Managing Since March 2026 AUM as on ..." (names and values now follow the caption directly,
    # no longer under a "Total Experience Managing Since" column header).
    passive = re.search(r"Name of Fund Managers?\s+((?:(?:Mr|Ms)\.? .*?)?)\s*AUM as on", text)
    if passive:
        pattern = r"((?:Mr|Ms)\.? [A-Za-z. ]+?)\s+Total Experience (?:Over )?\d+ [Yy]ears?\s+Managing Since\s+([A-Za-z]+ \d{4})"
        managers = [dict(name=_clean_name(m.group(1)), role=None, since_raw=m.group(2))
                    for m in re.finditer(pattern, passive.group(1))]
        if managers:
            return managers
    if "Fund Managers" in page or "Fund Manager" in page:
        # One scheme per page. Explicit name/Managing captions identify each
        # manager; the co-manager caption supplies the role, never text order.
        person = r"((?:Mr|Ms)\.? [A-Z][A-Za-z.]*(?: [A-Z][A-Za-z.]*)+)"
        load = r"(?: (?:date of allotment – Nil|allotment: Nil|the date of allotment: Nil|allotment))?"
        since = r"([A-Za-z]+ (?:\d{1,2}(?:st|nd|rd|th)? ?[,] ?)?\d{4}|\d{1,2}(?:st|nd|rd|th) [A-Za-z]+, \d{4})"
        pattern = person + r"[:]?" + load + r" Managing this [Ff]und(?:[:]| -)? (?:(?:Since|since|w\.e\.f) )?" + since
        co_start = text.find("Co-Fund Managers")
        managers = []
        for m in re.finditer(pattern, text):
            managers.append(dict(name=_clean_name(m.group(1)), role="Co-Fund Manager" if co_start >= 0 and m.start() > co_start else None, since_raw=m.group(2)))
        return managers or None
    return None


def _mahindra_heading(page: str) -> str:
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if not line.startswith("Mahindra Manulife"):
            continue
        title = line.replace(" FACTSHEET", "")
        for nxt in lines[i + 1:i + 3]:
            if re.search(r"\b(?:Fund|FOF)\b", title):
                return title
            title += " " + nxt.replace(" FACTSHEET", "")
        if re.search(r"\b(?:Fund|FOF)\b", title):
            return title
    return ""


def mahindra_managers(page: str) -> list[dict] | None:
    old = [dict(name=_clean_name(m.group(2)), role=m.group(1), since_raw=m.group(3))
           for m in re.finditer(r"Fund Manager(?: \((Equity|Debt)\))?\s*:\s*((?:Mr|Ms)\.?\s*[A-Za-z. ]+?)\s*Total Experience:[^()]*\([Mm]anaging since ([A-Za-z]+ \d{1,2}, \d{4})\.?\)", page)]
    if old:
        return old
    # September 2026 layout: "Fund Manager: Mr. X Total Experience: 20 years Managing Since: 25-Sep-26 Mr. Y ..."
    # (a second block can read "Name of Fund Manager:"; some pages kern it as "M anaging Since"). Every person
    # in a block takes that block's "(Equity)" or "(Debt)" role, if it has one.
    text = " ".join(page.split())
    person = re.compile(r"((?:Mr|Ms)\.? [A-Za-z. ]+?)\s+Total Experience:\s*\d+ years\s+M ?anaging Since:\s*(\d{1,2}-[A-Za-z]{3}-\d{2,4})")
    managers = []
    for block in re.split(r"(?=Fund Manager(?: \((?:Equity|Debt)\))?\s*:|Name of Fund Managers?\s*:)", text):
        head = re.match(r"Fund Manager(?: \((Equity|Debt)\))?\s*:|Name of Fund Managers?\s*:", block)
        if not head:
            continue
        block = block.split("Fund Manager Details")[0]
        managers += [dict(name=_clean_name(m.group(1)), role=head.group(1), since_raw=m.group(2)) for m in person.finditer(block)]
    return managers or None


def _motilal_name(raw: str) -> str:
    # Active PDF kerning introduces spaces inside each word. Capital word
    # initials remain intact; passive pages and same-page captions print the
    # identical names normally, including the 'tt' glyph in Rakesh Shetty.
    compact = re.sub(r"\s", "", raw)
    compact = re.sub(r"^M[rs]\.", "", compact).replace("SheƩy", "Shetty")
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", compact)


def _motilal_heading(page: str) -> str:
    title = re.search(r"(?m)^(?:@ )?(Motilal Oswal [^\n]+)\n\((?:An |Formerly)", page)
    return title.group(1).strip() if title else _brand_line_heading(page, "Motilal Oswal ")


def motilal_managers(page: str) -> list[dict] | None:
    lines = page.splitlines()
    role, managers = None, []
    for i, line in enumerate(lines):
        if line.strip().lower() in {"for equity component", "for debt component", "for foreign securities"}:
            role = line.strip()[4:].title()
        elif line.strip() == "Fund Manager":
            role = None
        elif line.strip() == "Associate Fund Manager":
            role = line.strip()
        if not re.match(r"M\s*[rs]\.", line.strip()):
            continue
        body = " ".join(lines[i + 1:i + 5])
        since = re.match(r"Managing this fund since (\d{1,2}-[A-Za-z]+-\d{4}|\d{1,2}(?:st|nd|rd|th) [A-Za-z]+, \d{4})", body)
        if not since and role == "Foreign Securities":
            since = re.search(r"Foreign securities w\.e\.f\. ([A-Za-z]+ \d{1,2}, \d{4})", body)
        if since:
            managers.append(dict(name=_motilal_name(line.strip()), role=role, since_raw=since.group(1)))
    return managers or None


def _one360_dates(page: str, managers: list[dict]) -> None:
    text = " ".join(page.split())
    day = r"(\d{1,2} [A-Za-z]+,? \d{4})"
    primary = set(re.findall(r"Managed by the fund manager (?:since|with effect from) " + day, text, re.I))
    co = set(re.findall(r"co[-\ufffe]fund manager(?: of equity(?: and Commodity)?)? (?:since|with effect from) " + day, text, re.I))
    by_role = {role: [m for m in managers if m["role"] == role] for role in [None, "Co-Fund Manager"]}
    # A footnote mentioning two roles with only one printed manager, or several
    # primary managers on a hybrid page, cannot be safely attributed by order.
    if len(primary) != 1 or len(by_role[None]) != 1 or (co and (len(co) != 1 or len(by_role["Co-Fund Manager"]) != 1)):
        return
    by_role[None][0]["since_raw"] = next(iter(primary))
    if co:
        by_role["Co-Fund Manager"][0]["since_raw"] = next(iter(co))


def one360_page(page: str, words: list[Word] | None = None) -> SchemePage | None:
    """Manager labels and names share a baseline; biographies below are not rows."""
    if words is None:
        return None
    managers = []
    labels = sorted((w for w in words if w[4] == "Manager" and w[0] < 80), key=lambda w: -w[1])
    for label in labels:
        baseline = [w for w in words if abs(w[1] - label[1]) < 3]
        if not any(w[4] == "Fund" and w[0] < label[0] for w in baseline):
            continue
        name_words = []
        for word in sorted((w for w in baseline if label[2] < w[0] < 190), key=lambda w: w[0]):
            if name_words and word[0] - name_words[-1][2] > 8:
                break  # the adjacent portfolio column is a separate text run
            name_words.append(word)
        name = " ".join(w[4] for w in name_words)
        found = re.match(r"(?:Mr|Ms)\.\s+([A-Za-z.]+(?:\s+[A-Za-z.]+)+)", name)
        if found:
            managers.append({"name": found.group(1), "role": "Co-Fund Manager" if any(w[4] == "Co-" for w in baseline) else None, "since_raw": None})
    _one360_dates(page, managers)
    return _page(_run7_heading(page, "360 ONE "), managers, page) if managers else None


def angel_managers(page: str) -> list[dict] | None:
    if "Fund Manager Details" not in page:
        return None
    return [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
            for m in re.finditer(r"((?:Mr|Ms)\.\s+[A-Za-z. ]+)\s+Overall Experience:\s*\d+ years\s*\(managing scheme since ([^)]+)\)", page)] or None


def boi_managers(page: str) -> list[dict] | None:
    block = re.search(r"FUND MANAGER(.*?)(?:AVERAGE AUM|$)", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2).strip() if m.group(2) else None}
            for m in re.finditer(r"((?:Mr|Ms)\.\s+[A-Za-z. ]+?)\s*(?:\(w\.e\.f\.?\s*([^)]+)\))?\s*:", block.group(1))] or None


def baroda_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager And Experience(.*?)(?:Scheme Riskometer|Fund Performance|Major Risk Factors|Quantitative|Portfolio|$)", page, re.S)
    if not block:
        return None
    managers, role = [], None
    for match in re.finditer(r"(?P<role>Equity Category|Fixed Income)|(?P<name>(?:Mr|Ms)\.\s+[A-Za-z.\s]+?)\s+\d+\s+[Yy]ears\s+(?P<since>\d{2}-[A-Za-z]+-\d{2})", block.group(1)):
        if match.group("role"):
            role = match.group("role")
        else:
            managers.append(dict(name=_clean_name(match.group("name")), role=role, since_raw=match.group("since")))
    return managers or None


def jio_managers(page: str) -> list[dict] | None:
    if "SCHEME DETAILS" not in page:
        return None
    return [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
            for m in re.finditer(r"((?:Mr|Ms)\.\s+[A-Za-z. ]+)\s+Total Experience\s+\d+ Years\s+Managing this fund since\s+([A-Za-z]+ \d{4})", page)] or None


def jio_nov2026(page: str) -> list[dict] | None:
    """Jio BlackRock Nov 2026: the manager column extracts as every "Managing Since" line, then every
    bulleted name, both top to bottom. Unequal counts mean someone was missed: read nothing."""
    if "Name of Fund Managers:" not in page:
        return None
    names = re.findall(r"(?m)^\W*((?:Mr|Ms|Mrs)\. [A-Za-z][A-Za-z. ]+?)\s*$", page)
    since = re.findall(r"(?m)^\s*Managing Since:\s*([A-Za-z]+ \d{4})\s*$", page)
    if not names or len(names) != len(since) or len(since) != page.count("Managing Since"):
        return None
    return [{"name": _clean_name(n), "role": None, "since_raw": d} for n, d in zip(names, since)]


def _jio_nov2026_heading(page: str) -> str:
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if line.startswith("Past Performance is not") and i and lines[i - 1].startswith("JioBlackRock "):
            return lines[i - 1]
    return ""


def _position_lines(words: list[Word]) -> list[list[Word]]:
    """Group by vertical centre, then sort horizontally; input order is irrelevant."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda w: -(w[1] + w[3]) / 2):
        centre = (word[1] + word[3]) / 2
        if lines and abs(centre - (lines[-1][0][1] + lines[-1][0][3]) / 2) < 2.5:
            lines[-1].append(word)
        else:
            lines.append([word])
    return [sorted(line, key=lambda w: w[0]) for line in lines]


# A person's name: capitalised words or initials; hyphenated and apostrophe surnames
# ("Padwal-Desai", "D'Souza") are names too, not a reason to drop the manager.
_FRANKLIN_NAME = r"(?:[A-Z]'[A-Z][a-z]+|[A-Z][a-z]+(?:['-][A-Z][a-z]+)*|[A-Z]\.)(?: (?:[A-Z]'[A-Z][a-z]+|[A-Z][a-z]+(?:['-][A-Z][a-z]+)*|[A-Z]\.))+"

def franklin_pages(page: str, words: list[Word] | None = None) -> SchemePage | list[SchemePage] | None:
    if words is None:
        return None  # prose extraction loses the scheme/manager column relationship
    titles = []
    lines = _position_lines(words)
    for i, line in enumerate(lines):
        text = " ".join(w[4] for w in line)
        if not any(w[4] in {"Franklin", "Templeton"} and w[0] < 100 for w in line):
            continue  # titles begin in the left margin; holdings occupy the next column
        title = re.match(r"^(?:\$+ )?((?:Franklin|Templeton) (?:India|Asian|Build|U\.S\.) .+)", text)
        if not title:
            continue
        text = title.group(1)
        if not re.search(r"\b(?:Fund|Plan)\b", text) or text.endswith(" of"):
            if i + 1 < len(lines):
                text += " " + " ".join(w[4] for w in lines[i + 1])
        name = re.match(r"(.+?\b(?:Fund(?: of Funds?)?|Plan)\b)", text)
        if name:
            titles.append(((line[0][1] + line[0][3]) / 2, name.group(1)))
    result, seen = [], set()
    for label in sorted((w for w in words if w[4] in {"MANAGER(S)", "MANAGER"} and w[0] < 100), key=lambda w: -w[1]):
        y = (label[1] + label[3]) / 2
        above = [(ty, title) for ty, title in titles if ty > y]
        if not above:
            continue
        _, heading = min(above, key=lambda pair: pair[0] - y)
        if heading in seen:
            continue  # the second labelled block on the US FoF belongs to the underlying fund
        seen.add(heading)
        fund = next((w for w in words if w[4] == "FUND" and abs((w[1] + w[3]) / 2 - y) < 3 and w[0] < label[0]), None)
        if fund is None:
            continue
        left = fund[0] - 2
        column = [w for w in words if left <= (w[0] + w[2]) / 2 < left + 132 and y - 100 < (w[1] + w[3]) / 2 < y - 3]
        rows = []
        for line in _position_lines(column):
            text = " ".join(w[4] for w in line)
            if re.match(r"(?:BENCHMARK|FUND ?SIZE|FUND MANAGER|NAV|DATE ?OF ?ALLOTMENT|TYPE OF|VOLATILITY|MATURITY|LOAD|MINIMUM|BASE)", text):
                break
            if text.isupper():
                continue  # first block's '(FOR …)' caption wraps below its label
            if rows and (text.startswith("(") or rows[-1].count("(") > rows[-1].count(")")):
                rows[-1] += " " + text
            else:
                rows.append(text)
        managers = []
        for row in rows:
            collective = re.search(r"\(w\.e\.f\.?\s*([^)]+)\)$", row) if "&" in row else None
            for raw in re.split(r",(?![^()]*\))|&", row):
                raw = raw.strip()
                since = re.search(r"\(w\.e\.f\.?\s*([^)]+)\)", raw)
                role = re.search(r"\((dedicated[^)]+)\)", raw)
                name = re.sub(r"\s*\(.*", "", raw).strip()
                if re.fullmatch(_FRANKLIN_NAME, name):
                    managers.append(dict(name=name, role=role.group(1) if role else None, since_raw=since.group(1) if since else collective.group(1) if collective else None))
        if managers:
            result.append(SchemePage(heading, managers))
    return result[0] if len(result) == 1 else result or None


def hsbc_managers(page: str) -> list[dict] | None:
    managers = bullets_slash(page)
    if not managers:
        return None
    # Names printed one per line with no slash between them come back joined
    # ("Mahesh Chhabria Mr. Shriram Ramanathan"); a second title starts a new manager.
    managers = [dict(manager, name=part.strip()) for manager in managers
                for part in re.split(r"\s+(?:Mr|Ms|Mrs|Dr)\.\s*", manager["name"]) if part.strip()]
    # Performance tables can precede Minimum Investment. Never let their dates
    # enter the tenure column. A comma joining two full dates is ambiguous:
    # the printed slash groups do not identify which manager owns either date.
    block = re.search(r"Managing\s*[Ss]ince\s*:?(.*?)(?:Minimum Investment|Fund Performance|Load Structure|Benchmark|$)", page, re.S)
    groups = " ".join(block.group(1).split()).split("/") if block else []
    for index, manager in enumerate(managers):
        dates = re.findall(_DATE, groups[index]) if index < len(groups) else []
        manager["since_raw"] = dates[0] if len(dates) == 1 else None
    return managers


def _run9_heading(page: str, brand: str) -> str:
    lines = [line.strip().lstrip("# ") for line in page.splitlines() if line.strip()]
    for index, line in enumerate(lines):
        if line.startswith("MUTUAL FUND "):
            line = line.removeprefix("MUTUAL FUND ")
        if not line.lower().startswith(brand.lower()):
            continue
        # A holding named Gold ETF with a percentage isn't the scheme title.
        if re.search(r"\d+(?:\.\d+)?%|\b(?:Direct|Regular)\b", line):
            continue
        heading = line
        for continuation in lines[index + 1:index + 3]:
            if re.search(r"\b(?:Fund|FOF|ETF(?: FOF)?)$", heading, re.I):
                break
            if continuation.lower().startswith(brand.lower()) or _HEADING_STOP.match(continuation):
                break
            heading += " " + continuation
        if re.search(r"\b(?:Fund|FOF|ETF(?: FOF)?)$", heading, re.I):
            return heading
    return ""


def oldbridge_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager:\s*(.*?)Data as on", page, re.S)
    if not block:
        return None
    text = " ".join(block.group(1).split())
    return [dict(name=m.group(1), role=None, since_raw=m.group(2).strip()) for m in re.finditer(
        r"([A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)+) \(Managing since ([^,]+),?\s*total experience \d+ years\)", text)] or None


def union_managers(page: str) -> list[dict] | None:
    text = " ".join(page.split())
    block = re.search(r"Name of Fund Managers?:\s*(.*?)(?:Managing Since|Total Experience|To t a l|Weekly|The risk|Minimum Investment|$)", text)
    if not block:
        return None
    managers = []
    for match in re.finditer(r"\bMr\.?\s+([A-Z][a-z]+ [A-Z][a-z]+)\b(?:\s*\(([^)]+)\))?", block.group(1)):
        name = match.group(1)
        # Dates repeat the manager's name explicitly, so assign by name.
        since = re.search(r"Managing Since:(.*?)(?:The risk|Performance|Minimum Investment|$)", text)
        date_match = re.search(r"Mr\.?\s+" + re.escape(name) + rf":\s*({_DATE}|Since inception)", since.group(1)) if since else None
        managers.append(dict(name=name, role=match.group(2), since_raw=date_match.group(1) if date_match else None))
    return managers or None


def wealth_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager:\s*(.*?)Entry Load", page, re.S)
    if not block:
        return None
    text = " ".join(block.group(1).split())
    return [dict(name=m.group("name"), role=m.group("role"), since_raw=m.group("since")) for m in re.finditer(
        rf"(?:Ms|Mr)\.\s+(?P<name>[A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)+)\s*(?:\((?P<role>Equity|Debt|Commodity)\))?,?\s*(?:Over )?\d+ Years of [Ee]xperience,\s*Managing since (?P<since>{_MONTH} \d{{4}})", text)] or None


def taurus_managers(page: str) -> list[dict] | None:
    # Appointment lines end in Total work experience; prose about earlier
    # managers is deliberately excluded, including "was Fund Manager" notes.
    managers = []
    for match in re.finditer(rf"^Mr\. ([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)+)\s*\(w\.e\.f\.?\s+({_DATE})\)\s*Total work experience:", page, re.M):
        name = " ".join(match.group(1).split())
        co = re.search(r"Mr\.\s+" + re.escape(name) + r"\s+has been appointed as the Co-Fund Manager", " ".join(page.split()))
        managers.append(dict(name=name, role="Co-Fund Manager" if co else None, since_raw=match.group(2)))
    return managers or None


def taurus_page(page: str, words: list[Word] | None = None) -> SchemePage | None:
    managers = taurus_managers(page)
    if not managers and words:
        # The Banking page interleaves the right column's commentary into the
        # left column's appointment line. Reconstruct that printed column by
        # position, keeping the strict appointment rule intact.
        column = [w for w in words if (w[0] + w[2]) / 2 < 200]
        text = "\n".join(" ".join(w[4] for w in line) for line in _position_lines(column))
        text = re.sub(r"\bMr\s+\.", "Mr.", text)
        managers = taurus_managers(text)
    return _page(_run9_heading(page, "TAURUS "), managers, page) if managers else None


def samco_managers(page: str) -> list[dict] | None:
    block = re.search(r"Fund Manager Details(.*?)Lumpsum Amount", page, re.S)
    if not block:
        return None
    text = " ".join(block.group(1).split())
    return [dict(name=m.group("name"), role=m.group("role"), since_raw=m.group("since")) for m in re.finditer(
        rf"(?:Mr|Ms)\. (?P<name>{_FRANKLIN_NAME})(?:,\s*|\s+)(?P<role>Director, CIO & Fund Manager|Fund Manager)\s+Total Experience:\s*Over \d+ years\s+Managing since:\s*(?P<since>Inception|\d{{2}}-[A-Za-z]{{3}}-\d{{4}})", text)] or None


def _reader(managers: Callable[[str], list[dict] | None], heading: Callable[[str], str]) -> Callable[[str], SchemePage | None]:
    def read(page: str) -> SchemePage | None:
        found = managers(page)
        if found:
            current = []
            for manager in found:
                name_pattern = r"\s+".join(re.escape(word) for word in manager["name"].split())
                if re.search(name_pattern + r"\s*\([^)]*\bceased\b", page, re.I):
                    continue
                role = manager.get("role")
                if role and re.search(r"w\.e\.f\.?", role, re.I):
                    manager = {**manager, "role": None}
                current.append(manager)
            found = current
        return _page(heading(page), found, page) if found else None
    return read


# --- November 2026 templates -------------------------------------------------------------
# Found 21 Dec 2026 on the 30 Nov 2026 factsheets: Trust, Invesco, Kotak, JM, WhiteOak and Axis
# moved to SEBI-style "Name of Fund Manager(s) / Total Experience / Managing Since" blocks and the
# old readers read 0 scheme pages, so the monthly import rejected the files as 'not_a_factsheet'.
# Each new reader is a fallback tried only when the AMC's old reader reads nothing from a page
# (the older layouts' fixtures keep passing unchanged), except ITI, whose new reader goes first
# because the old one reads a partial manager list from the new pages (Balanced Advantage lost
# Nilay Dalal, Arbitrage lost Animesh Singh).

_HONORIFIC = r"(?:Mr|Ms|Mrs|Dr)\."


def _joined(page: str) -> str:
    return " ".join(page.split())


def _role(raw: str | None) -> str | None:
    return " ".join(raw.split()) if raw else None


def _sebi_people(text: str, since_label: str, date_pattern: str) -> list[dict]:
    """"Mr. X [(role)] Total Experience: N years <since_label> <date>", one match per person."""
    return [{"name": _clean_name(m.group(1)), "role": _role(m.group(2)), "since_raw": " ".join(m.group(3).split())}
            for m in re.finditer(rf"({_HONORIFIC}\s*[A-Za-z.' ]+?)\s*(?:\(([^)]+)\))?\s*Total Experience\s*:?\s*\d+\s*[Yy]ears?\s*"
                                 rf"{since_label}\s*({date_pattern})", text)]


def iti_nov2026(page: str) -> list[dict] | None:
    """ITI Nov 2026: "FUND MANAGER Mr. Rohan Korde Total Experience: 18 years Managing Since 04-Nov-24"
    (some pages print "Managing\\nSince (08-May-26)"; U+FFFE can stand in for the hyphens)."""
    if "SCHEME DETAILS" not in page and "QUANTITATIVE DATA" not in page:
        return None
    block = re.search(r"FUND MANAGER\s*(.*?)(?:PORTFOLIO DETAILS|AUM \(in|NAV as on|FUND PERFORMANCE|LOAD STRUCTURE|$)", page, re.S)
    if not block:
        return None
    return _sebi_people(_joined(block.group(1)), r"Managing Since\s*:?\s*\(?",
                        r"\d{1,2}[-\ufffe][A-Za-z]{3}[-\ufffe]\d{2,4}|" + _DATE) or None


def trust_nov2026(page: str) -> list[dict] | None:
    """Trust Nov 2026: "Name of Fund Managers Mr. X Total Experience: N years Managing Since: 1st February, 2024"
    or "... Managing Since: Inception" (kept as printed; the date parser leaves it unparsed)."""
    block = re.search(r"Name of Fund Managers?(.*?)(?:Lump sum Amount|Minimum Investment|Entry Load|$)", page, re.S)
    if not block:
        return None
    return _sebi_people(_joined(block.group(1)), r"Managing Since\s*:?\s*\(?",
                        r"\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+,?\s+\d{4}|Inception") or None


def invesco_nov2026(page: str) -> list[dict] | None:
    """Invesco Nov 2026: "Name of Fund Managers: Mr. X Total Experience 20 Years Experience in managing this
    fund: Since March 01, 2025"."""
    block = re.search(r"Name of Fund Managers?\s*:(.*?)(?:Lumpsum Amount|NAV/Unit|Minimum Investment|$)", page, re.S)
    if not block:
        return None
    return _sebi_people(_joined(block.group(1)), r"Experience in managing this fund\s*:\s*Since", r"[A-Za-z]+ \d{1,2}, \d{4}") or None


def kotak_nov2026(page: str) -> list[dict] | None:
    """Kotak Nov 2026: "Name of Fund Manager: Mr. X Managing Since: 01-Jan-24 Total Experience: 20 years".
    "Total Experience" and "Managing Since" come in either order. A handover prints
    "Ceased as Fund Manager w.e.f.: 09-Nov-26" in the outgoing manager's segment: that manager is
    skipped (the file describes the fund at its month-end)."""
    block = re.search(r"Name of Fund Managers?\s*:(.*?)(?:NAV/Unit|Fund Manager And Experience|Minimum Investment|$)", page, re.S)
    if not block:
        return None
    managers = []
    for segment in re.split(rf"(?={_HONORIFIC})", _joined(block.group(1))):
        name = re.match(rf"({_HONORIFIC}\s*[A-Za-z.' ]+?)\s*(?:\(([^)]+)\))?\s*(?:Total Experience|Managing Since|Ceased)", segment)
        if not name or re.search(r"\bCeased\b", segment, re.I):
            continue
        since = re.search(r"Managing Since\s*:?\s*(\d{1,2}-[A-Za-z]{3,9}-\d{2,4}|\d{1,2}(?:st|nd|rd|th)? [A-Za-z]+,? \d{4}|" + _DATE + ")", segment)
        managers.append({"name": _clean_name(name.group(1)), "role": _role(name.group(2)), "since_raw": since.group(1) if since else None})
    return managers or None


def _kotak_nov2026_heading(page: str) -> str:
    # The Nov 2026 page prints its top-10 holdings (often other Kotak funds) above the title, so
    # the first "KOTAK " line can be a holding. The title is the upper-case KOTAK line(s) directly
    # above the scheme-type sentence ("An open-ended ..." or "Large cap fund - An open-ended ...").
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if not line.startswith("KOTAK ") or re.search(r"\d+\.\d+$", line):
            continue
        title, j = line, i + 1
        # A wrapped title line may carry the start of an "(Erstwhile known as ...)" note:
        # "KOTAK GLOBAL EMERGING MARKET OVERSEAS / EQUITY ACTIVE FOF (Erstwhile known as Kotak Global /
        # Emerging Market Overseas Equity Omni FOF) / An open-ended ...".
        while (j < len(lines) and j - i < 3 and "(" not in title
               and lines[j].split("(")[0].strip().isupper() and not re.search(r"\d+\.\d+$", lines[j])):
            title, j = f"{title} {lines[j]}", j + 1
        if "(" in title and ")" not in title.split("(", 1)[1]:
            while j < len(lines) and j - i < 5 and ")" not in lines[j]:
                j += 1
            j += 1  # the line that closes the note
        if j < len(lines) and re.search(r"\ban open[- ]ended\b", lines[j], re.I):
            return " ".join(title.split(" (")[0].split())
    # Otherwise the first KOTAK line that is neither a holding (ends in a weight) nor a company.
    kept = "\n".join(line for line in page.splitlines()
                     if not re.search(r"\d+\.\d+\s*$", line.strip()) and not re.search(r"\b(?:LTD|LIMITED)\b", line, re.I))
    return _brand_line_heading(kept, "KOTAK ")


def jm_nov2026(page: str) -> list[dict] | None:
    """JM Nov 2026: a table "Name of the Fund Managers Total Experience Managing Since / Mr. X 20 years Dec 2024"."""
    block = re.search(r"Name of the Fund\s+Managers\s+Total\s+Experience\s+Managing\s+Since(.*?)(?:Fund Details|Fund Manager Details|$)", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": _role(m.group(2)), "since_raw": m.group(3)}
            for m in re.finditer(rf"({_HONORIFIC}\s*[A-Za-z.' ]+?)\s*(?:\(([^)]+)\))?\s*\d+\s*years\s+([A-Za-z]{{3,9}}\.? \d{{4}})",
                                 _joined(block.group(1)))] or None


def _jm_nov2026_heading(page: str) -> str:
    old = _jm_heading(page)
    if old:
        return old
    # Nov 2026: the title sits right above "Additional Information pertaining to Portfolio".
    title = re.search(r"(?m)^(JM [^\n]+?)\s*\n\s*Additional Information pertaining", page)
    return " ".join(title.group(1).split()) if title else ""


def whiteoak_nov2026(page: str) -> list[dict] | None:
    """WhiteOak Nov 2026: "Fund Manager Details / Mr. X (Equity) 22 Years Sep 1, 2022 ... *Brief inference"."""
    if not _whiteoak_heading(page):
        return None
    block = re.search(r"Fund Manager Details(.*?)(?:\*Brief inference|$)", page, re.S)
    if not block:
        return None
    return [{"name": _clean_name(m.group(1)), "role": _role(m.group(2)), "since_raw": m.group(3)}
            for m in re.finditer(rf"({_HONORIFIC}\s*[A-Za-z.' ]+?)\s*(?:\(([^)]+)\))?\s*\d+\s*Years\s+({_DATE})", _joined(block.group(1)))] or None


def _axis_nov2026_heading(page: str) -> str:
    old = _axis_heading(page)
    if old:
        return old
    # Nov 2026: a mixed-case "Axis ..." title. Equity pages open with it, directly above the
    # "Past Performance is not an indicator" running line; debt pages print it mid-page, at most
    # three lines above "Type of Scheme:".
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    for i, line in enumerate(lines[:-1]):
        if line.startswith("Axis ") and lines[i + 1].startswith("Past Performance is not an indicator"):
            return line
    for i, line in enumerate(lines):
        if line.startswith("Type of Scheme:"):
            for prev in reversed(lines[max(0, i - 3):i]):
                if prev.startswith("Axis ") and not prev.endswith((",", ".")):
                    return prev
    return ""


def axis_nov2026(page: str) -> list[dict] | None:
    """Axis Nov 2026: "Name of Fund Managers Total Experience Managing Since / Mr. X 20 Years 01.06.24"."""
    if not _axis_nov2026_heading(page):
        return None
    block = re.search(r"Name of Fund\s+Managers\s+Total\s+Experience\s+Managing\s+Since(.*?)(?:Minimum Investment|$)", page, re.S)
    if not block:
        return None
    # dd.mm.yy is written as dd-mm-20yy so _parse_managing_since's "%d-%m-%Y" reads it day-first
    # (Indian files never print month-first).
    return [{"name": _clean_name(m.group(1)), "role": _role(m.group(2)), "since_raw": f"{m.group(3)}-{m.group(4)}-20{m.group(5)}"}
            for m in re.finditer(rf"({_HONORIFIC}\s*[A-Za-z.' ]+?)\s*(?:\(([^)]+)\))?\s*\d+\s*Years\s+(\d{{2}})\.(\d{{2}})\.(\d{{2}})",
                                 _joined(block.group(1)))] or None

# --- November 2026 templates (group B). Each sits behind the older reader of the same house. ---

def motilal_nov2026(page: str) -> list[dict] | None:
    """Motilal Nov 2026: "Mr. X / Total Experience: N Years / Managing Since: 06 February, 2024", under
    "For Equity Component" style headings."""
    lines = [line.strip() for line in page.splitlines()]
    role, managers = None, []
    for i, line in enumerate(lines):
        if re.fullmatch(r"For [A-Za-z ]+(?:Component|Securities)", line):
            role = line[4:].title()
        elif line == "Fund Manager":
            role = None
        elif line == "Associate Fund Manager":
            role = line
        name = re.fullmatch(r"(?:Mr|Ms)\.\s*([A-Z][A-Za-z.' ]+?)", line)
        if not name:
            continue
        since = re.search(r"^Managing Since:\s*(\d{1,2} [A-Za-z]+, \d{4})", "\n".join(lines[i + 1:i + 3]), re.M)
        if since:
            managers.append({"name": _clean_name(name.group(1)), "role": role, "since_raw": since.group(1)})
    # One "Managing Since" per manager: a row this cannot read must not leave a partial list.
    dated = sum(line.startswith("Managing Since:") for line in lines)
    return managers if managers and len(managers) == dated else None


def _motilal_nov2026_heading(page: str) -> str:
    # The title is the first line that opens with the brand. Holdings of a fund of funds also
    # do, but end in their weight ("Motilal Oswal Gold ETF 16.8") and come after the title.
    for line in page.splitlines():
        line = line.strip().removeprefix("@ ")
        if not line.startswith("Motilal Oswal ") or re.search(r"\d\.\d+%?$|%$", line):
            continue
        title = line.split("(", 1)[0].strip(" @$#^*~")
        if re.search(r"(?:Fund(?: of Funds?)?|ETF|FOF)$", title):
            return title
    return ""


def unifi_nov2026(page: str) -> list[dict] | None:
    """Unifi Nov 2026: a "Name of the Fund Manager / Total Experience / Managing Since" table whose
    names wrap over two lines. Rows are read only as an unbroken run straight after the header."""
    text = _joined(page)
    header = re.search(r"Name of the Fund Manager Total Experience Managing Since ", text)
    if not header:
        return None
    row = re.compile(r"([A-Z][A-Za-z]*(?: [A-Z][A-Za-z]*)+) \d+ years (\d{1,2}(?:st|nd|rd|th)? [A-Za-z]{3,9} \d{4})"
                     r"(?: \(Inception\))? ?")
    managers, position = [], header.end()
    while found := row.match(text, position):
        managers.append({"name": found.group(1), "role": None, "since_raw": found.group(2)})
        position = found.end()
    # Every "N years <date>" row on the page must be in the run, or the list is partial.
    return managers if managers and len(managers) == len(re.findall(r"\d+ years \d{1,2}", text)) else None


def _unifi_nov2026_heading(page: str) -> str:
    title = re.search(r"(?m)^(Unifi [A-Za-z ]+ Fund)\s*\n\s*\(", page.replace("\r", ""))
    return title.group(1).strip() if title else ""


def wealth_nov2026(page: str) -> list[dict] | None:
    """The Wealth Company Nov 2026: "Ms. X (Equity) / Total Experience 32 Years / Managing Since
    October 2025" rows next to a "Fund Manager Details" caption."""
    if "Fund Manager Details" not in page:
        return None
    text = _joined(page)
    managers = [{"name": _clean_name(m.group(1)), "role": m.group(2), "since_raw": m.group(3)}
                for m in re.finditer(rf"((?:Mr|Ms)\. [A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)+)(?: \((Equity|Debt|Commodity)\))?"
                                     rf" Total Experience \d+ Years Managing Since ({_MONTH} \d{{4}})", text)]
    # One "Managing Since" per manager: a row this cannot read must not leave a partial list.
    return managers if managers and len(managers) == text.count("Managing Since") else None


def oldbridge_nov2026(page: str) -> list[dict] | None:
    """Old Bridge Nov 2026: "Mr. X / Total Experience: 34+ years / Managing Since: w.e.f March 02, 2026"."""
    text = _joined(page)
    if not re.search(r"Name of Fund Managers?:", text):
        return None
    managers = [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
                for m in re.finditer(rf"((?:Mr|Ms)\. [A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)+) Total Experience: \d+\+? years "
                                     rf"Managing Since: (?:w\.e\.f\.? )?({_DATE})", text)]
    return managers if managers and len(managers) == text.count("Managing Since") else None


def edelweiss_nov2026(page: str) -> list[dict] | None:
    """Edelweiss Nov 2026: repeated "Name of Fund Manager: Mr. X / Total Experience / Managing Since"."""
    if "Fund Manager Details" not in page:
        return None
    text = _joined(page)
    managers = [{"name": _clean_name(m.group(1)), "role": None, "since_raw": m.group(2)}
                for m in re.finditer(r"Name of Fund Manager: ((?:Mr|Ms|Mrs|Dr)\. [A-Za-z.' ]+?) Total Experience: (?:\d+ Years?|-) "
                                     r"Managing Since: (\d{1,2} [A-Za-z]+,? \d{4})", text)]
    return managers if managers and len(managers) == text.count("Name of Fund Manager:") else None


def _edelweiss_nov2026_heading(page: str) -> str:
    # The full title is printed once on one line, directly above the printed page number.
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    if len(lines) > 1 and lines[-1].isdigit() and lines[-2].startswith(("Edelweiss ", "BHARAT ", "Bharat ")):
        return lines[-2]
    return ""


def pgim_nov2026(page: str, words: list[Word] | None = None) -> SchemePage | None:
    """PGIM Nov 2026: the manager column reads "Mr. X (Equity Portion) / Total Experience / Managing
    Since: date" top to bottom, but the extracted text scrambles it (both experience lines before the
    first name), so only the word positions can pair a name with its date."""
    if not words:
        return None
    lines = [" ".join(w[4] for w in line) for line in _position_lines(words)]
    title = re.fullmatch(r"PGIM INDIA [A-Z0-9 &-]+ FUND(?: OF FUND)?", lines[0])
    column = [" ".join(w[4] for w in line)
              for line in _position_lines([w for w in words if w[0] < 180])]
    start = next((i for i, line in enumerate(column) if "Name of Fund Managers:" in line), None)
    if not title or start is None:
        return None
    text = " ".join(column[start + 1:])
    text = re.split(r"Lump sum|Minimum Investment|Income Distribution", text)[0]
    # One name is printed without "Mr." (Aggressive Hybrid, November 2026); it must not be dropped.
    text = re.sub(r"^\s*(?=[A-Z][a-z]+(?: [A-Z][a-z]+)+ \((?:Equity|Debt) [Pp]ortion\))", "Mr. ", text)
    managers = []
    for chunk in re.split(r"(?=\b(?:Mr|Ms)\.)", text)[1:]:
        name = re.match(r"(?:Mr|Ms)\. ?([A-Z][A-Za-z.]*(?: [A-Z][A-Za-z.]*)+)", chunk)
        # A stray footnote mark from the next column can sit between the name and its role.
        role = re.search(r"\(((?:Equity|Debt) [Pp]ortion)\)", chunk.split("Total Experience")[0])
        since = re.findall(rf"Managing:? Since: ({_DATE})", chunk)
        if not name or len(since) != 1:
            return None
        managers.append({"name": name.group(1), "role": role.group(1) if role else None, "since_raw": since[0]})
    # Every "Managing Since" belongs to a manager; a count mismatch means someone was missed.
    if len(managers) != len(re.findall(r"Managing:? Since", text)):
        return None
    return _page(title.group(0), managers, page)


# Group A, also the 30 Nov 2026 factsheets (ASK, Bank of India, Choice, HSBC, 360 ONE, Franklin).
# These refuse the whole page (None) unless every person in the manager block parses: a partial
# manager list looks complete once stored.

_PERSON = rf"(?P<name>{_HONORIFIC}\s*[A-Za-z.'\- ]+?)"


def _every_person(block: str, pattern: str) -> list[re.Match]:
    """One match per printed honorific, or nothing."""
    found = list(re.finditer(pattern, block))
    return found if len(found) == len(re.findall(_HONORIFIC, block)) else []


def _since_block(page: str, start: str, end: str, pattern: str) -> list[dict] | None:
    """Managers between two captions. The page's own "Managing Since" count must agree, so a
    manager printed outside the block (column reordering) refuses the page."""
    text = _joined(page)
    block = re.search(rf"{start}(.*?)(?:{end})", text)
    if not block:
        return None
    found = _every_person(block.group(1), pattern)
    if len(found) != len(re.findall(r"Managing Since", text)):
        return None
    return [{"name": _clean_name(m.group("name")), "role": None, "since_raw": m.group("since")} for m in found] or None


def ask_nov2026(page: str) -> list[dict] | None:
    return _since_block(page, "Fund Manager Details", "Name of Fund Managers|Minimum Investment",
                        _PERSON + r"\s*Total Experience:\s*\d+\+?\s*years?\s*Managing Since:\s*"
                        r"(?P<since>\d{1,2}(?:st|nd|rd|th)? [A-Za-z]+,? \d{4})")


def boi_nov2026(page: str) -> list[dict] | None:
    return _since_block(page, "Name of Fund Managers?:", "Exit Load|Minimum Investment|Fund Manager Details|Load Structure",
                        _PERSON + r"\s*Total Experience:\s*\d+\+?\s*years?\s*Managing Since:\s*"
                        r"w\.e\.f\.?\s*(?P<since>[A-Z][a-z]+ \d{1,2}, ?\d{4})")


def choice_nov2026(page: str) -> list[dict] | None:
    return _since_block(page, r"Name of Fund Manager\(s\):", "Minimum Investment",
                        _PERSON + r"\s*Total Experience:\s*(?:More than )?\d+\+?\s*years?\s*Managing Since:\s*"
                        r"(?P<since>\d{1,2}-[A-Za-z]{3}-\d{4})")


def hsbc_nov2026(page: str) -> list[dict] | None:
    """A "Name / Total Experience / Managing Since" table: "Mr. X (role) 31 yrs May-2013"."""
    text = _joined(page)
    block = re.search(r"Name of Fund Managers Total Experience Managing Since(.*?)Minimum Investment", text)
    if not block:
        return None
    found = _every_person(block.group(1), _PERSON + r"\s*(?:\((?P<role>[^)]*)\))?\s*\d+\s*yrs?\s+(?P<since>[A-Z][a-z]{2}-\d{4})")
    if len(found) != len(re.findall(r"\d+\s*yrs?\s+[A-Z][a-z]{2}-\d{4}", text)):
        return None
    return [{"name": _clean_name(m.group("name")), "role": _role(m.group("role")), "since_raw": m.group("since")}
            for m in found] or None


def one360_nov2026(page: str) -> list[dict] | None:
    """"Name of [Co - / Debt / Commodity] Fund Manager: Mr. X Total Experience: N years Managing
    Since: 11-Nov-19". A second person under one caption carries only a "(Debt)" of their own."""
    text = _joined(page)
    found = _every_person(
        "".join(re.findall(r"Name of (?:(?!Name of ).)*?Fund Manager.*?(?=Lumpsum|Systematic|Minimum|Exit Load|$)", text)),
        r"(?:Name of (?P<label>[^:]*?Fund Manager[^:]*?):\s*)?" + _PERSON +
        r"\s*(?:\((?P<paren>[^)]*)\))?\s*Total Experience:\s*\d+ years?\s*Managing Since:\s*(?P<since>\d{2}-[A-Za-z]{3}-\d{2})")
    if len(found) != len(re.findall(r"Managing Since", text)):
        return None
    managers = []
    for m in found:
        label = m.group("label") or ""
        if re.match(r"Co\s*-", label):
            role = "Co-Fund Manager"
        else:
            role = m.group("paren") or (label if label not in ("", "Fund Manager") else None)
        managers.append({"name": _clean_name(m.group("name")), "role": role, "since_raw": m.group("since")})
    return managers or None


def franklin_nov2026(page: str) -> list[dict] | None:
    """One scheme per page, a bulleted list: "Name [\u2013 Debt] (21 Years | Since Oct 18, 2021)".
    The US fund-of-funds page also lists the underlying fund's staff under a second caption;
    only the "FUND OF FUNDS" caption's section is this scheme's."""
    block = re.search(r"Name of Fund Managers;(.*?)(?:Lump sum|Benchmark Name|SIP Amount|\*[A-Z][a-z]+ [A-Z][a-z]+ was the)", page, re.S)
    if not block:
        return None
    text = _joined(block.group(1))
    captions = re.split(r"FUND MANAGER\(S\)\s*\(([^)]*)\)", text)
    if len(captions) > 1:
        own = [body for caption, body in zip(captions[1::2], captions[2::2]) if "FUND OF" in caption]
        if len(own) != 1:
            return None
        text = own[0]
    before, *entries = text.split("\u2022")
    if before.strip():
        return None
    managers = []
    for entry in entries:
        m = re.fullmatch(
            rf"\s*(?:(?:Mr|Ms|Mrs|Dr)\.\s*)?(?P<name>{_FRANKLIN_NAME})\*?\s*"
            r"(?:[\u2013-]\s*(?P<sleeve>Debt|Equity|Foreign Sec\.)|\((?P<role>dedicated[^)]*)\))?\s*"
            r"\((?:\d+\s*(?:Years|Yrs)\s*\|\s*Since|w\.e\.f\.?)\s*(?P<since>[A-Z][a-z]+ \d{1,2}, \d{4})\)\s*", entry)
        if not m:
            return None
        managers.append({"name": m.group("name"), "role": m.group("sleeve") or m.group("role"), "since_raw": m.group("since")})
    return managers or None


def _franklin_nov2026_heading(page: str) -> str:
    """The title is followed by "(Erstwhile ...)" or "An open ...": portfolio holdings lines,
    which also start with "Franklin India", are not."""
    lines = [line.strip() for line in page.splitlines()]
    for i, line in enumerate(lines):
        title = re.fullmatch(r"((?:Franklin|Templeton) (?:India|Asian|Build|U\.S\.)[^()]*?Fund(?: of Funds)?)(?:\s*\(Erstwhile.*)?", line)
        if title and any(after.lower().startswith(("an open", "(erstwhile")) for after in lines[i + 1:i + 3]):
            return title.group(1)
    return ""


def _first_reading(*readers: Callable[..., SchemePage | list[SchemePage] | None]) -> Callable[..., SchemePage | list[SchemePage] | None]:
    """The first reader that reads a scheme from the page wins (page-level, so a new template's
    reader never mixes its managers with an old reader's heading)."""
    def takes_words(reader) -> bool:
        try:
            inspect.signature(reader).bind("", None)
            return True
        except TypeError:
            return False
    word_readers = {id(reader) for reader in readers if takes_words(reader)}

    def read(page: str, words: list[Word] | None = None):
        found = None
        for reader in readers:
            found = reader(page, words) if id(reader) in word_readers else reader(page)
            if found:
                return found
        return found
    return read


# One reader per AMC: a manager layout plus where that AMC prints the scheme name.
# Task 8 adds an entry per onboarded AMC (reusing a layout where the shape matches).
LAYOUTS: dict[str, Callable[..., SchemePage | list[SchemePage] | None]] = {
    "navi": _reader(lambda p: bullets_slash(p.replace("Name Of Fund", "Name of Fund")), lambda p: _run9_heading(p, "Navi ")),
    "oldbridge": _first_reading(_reader(oldbridge_managers, lambda p: _run9_heading(p, "OLD BRIDGE ")),
                                _reader(oldbridge_nov2026, lambda p: _run9_heading(p, "OLD BRIDGE "))),
    "union": _reader(union_managers, lambda p: _run9_heading(p, "Union ")),
    "wealth": _first_reading(_reader(wealth_managers, lambda p: _run9_heading(p, "The Wealth Company ")),
                             _reader(wealth_nov2026, lambda p: _run9_heading(p, "The Wealth Company "))),
    "taurus": taurus_page,
    "samco": _reader(samco_managers, lambda p: _run9_heading(p, "Samco ")),
    "sbi": _reader(sbi_managers, _sbi_heading),
    "tata": _reader(bullets_slash, lambda p: _brand_line_heading(p, "Tata ")),
    "mahindra": _reader(mahindra_managers, _mahindra_heading),
    "motilal": _first_reading(_reader(motilal_managers, _motilal_heading),
                              _reader(motilal_nov2026, _motilal_nov2026_heading)),
    "ask": _first_reading(_reader(ask_managers, lambda p: _brand_line_heading(p, "ASK Liquid Fund")),
                          _reader(ask_nov2026, lambda p: _brand_line_heading(p, "ASK Liquid Fund"))),
    "bandhan": _reader(bullets_slash, _bandhan_heading),
    "invesco": _first_reading(_reader(invesco_managers, _invesco_heading), _reader(invesco_nov2026, _invesco_heading)),
    "jm": _first_reading(_reader(jm_managers, _jm_heading), _reader(jm_nov2026, _jm_nov2026_heading)),
    "360": _first_reading(one360_page, _reader(one360_nov2026, lambda p: _run7_heading(p, "360 ONE "))),
    "angel": _reader(angel_managers, lambda p: _run7_heading(p, "Angel One ")),
    "boi": _first_reading(_reader(boi_managers, lambda p: _run7_heading(p, "Bank of India ")),
                          _reader(boi_nov2026, lambda p: _run7_heading(p, "Bank of India "))),
    "baroda": _reader(baroda_managers, lambda p: _run7_heading(p, "Baroda BNP Paribas ")),
    "franklin": _first_reading(franklin_pages, _reader(franklin_nov2026, _franklin_nov2026_heading)),
    "jio": _first_reading(_reader(jio_managers, lambda p: _run7_heading(p, "JioBlackRock ")),
                          _reader(jio_nov2026, _jio_nov2026_heading)),
    "axis": _first_reading(axis_pages, _reader(axis_nov2026, _axis_nov2026_heading)),
    "icici": icici_pages,
    "iti": _first_reading(_reader(iti_nov2026, lambda p: _brand_line_heading(p, "ITI ")),
                          _reader(iti_managers, lambda p: _brand_line_heading(p, "ITI "))),
    "trust": _first_reading(_reader(trust_managers, lambda p: _brand_line_heading(p, "TRUSTMF ")),
                            _reader(trust_nov2026, lambda p: _brand_line_heading(p, "TRUSTMF "))),
    "whiteoak": _first_reading(_reader(whiteoak_managers, _whiteoak_heading), _reader(whiteoak_nov2026, _whiteoak_heading)),
    "choice": _first_reading(_reader(choice_managers, _choice_heading), _reader(choice_nov2026, _choice_heading)),
    "pgim": _first_reading(_reader(pgim_managers, _pgim_heading), pgim_nov2026),
    "uti": _reader(uti_managers, _uti_heading),
    "mirae": _reader(mirae_managers, _mirae_heading),
    "sundaram": _reader(sundaram_managers, _sundaram_heading),
    "zerodha": _reader(zerodha_managers, lambda p: _brand_line_heading(p, "Zerodha ")),
    "unifi": _first_reading(_reader(unifi_managers, _unifi_heading), _reader(unifi_nov2026, _unifi_nov2026_heading)),
    "shriram": _reader(bullets_slash, lambda p: _brand_line_heading(p, "Shriram ")),
    "quantum": quantum_pages,
    "quant": _reader(quant_managers, lambda p: _brand_line_heading(p, "quant ")),
    "ppfas": _reader(ppfas_managers, lambda p: _brand_line_heading(p, "Parag Parikh ")),
    "nj": _reader(nj_managers, lambda p: _brand_line_heading(p, "NJ ")),
    "lic": lic_summary,
    "hsbc": _first_reading(_reader(hsbc_managers, _hsbc_heading), _reader(hsbc_nov2026, _hsbc_heading)),
    "helios": _reader(helios_experience, lambda p: _brand_line_heading(p, "Helios ")),
    "groww": _reader(groww_scheme_managers, _groww_heading),
    "dsp": _reader(dsp_experience, _dsp_heading),
    "capitalmind": _reader(capitalmind_table, lambda p: _brand_line_heading(p, "Capitalmind ")),
    "canara": _reader(canara_scheme_managers, _canara_heading),
    "abakkus": _reader(abakkus_bullets, lambda p: _brand_line_heading(p, "Abakkus ")),
    "absl_september": _reader(bullets_slash, _absl_scheme_heading),
    "nippon": _reader(bullets_slash, lambda p: _brand_line_heading(p, "Nippon India")),
    "edelweiss": _first_reading(_reader(bullets_slash, _first_line_heading),
                                _reader(edelweiss_nov2026, _edelweiss_nov2026_heading)),
    "hdfc": _reader(hdfc_table, _first_line_heading),
    "kotak": _first_reading(_reader(kotak_line, lambda p: _brand_line_heading(p, "KOTAK ")), _reader(kotak_nov2026, _kotak_nov2026_heading)),
    "absl": _reader(absl_line, lambda p: _brand_line_heading(p, "Aditya Birla Sun Life")),
}
