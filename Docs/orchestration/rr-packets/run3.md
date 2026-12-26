# Packet C1 + C2

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-rr-c`. **Branch:** `batch/rr-c`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

- The saved pages are in your folder at `Docs/orchestration/rr-reference/pages/`; copy them to `backend/tests/services/reg_watch/pages/`. The 200 circulars are in `Docs/orchestration/rule-radar-evidence/sebi-circulars-2025-03-to-2026-12.json`; copy that file too, so that the tests need nothing outside `backend/`.
- Migration `0104`: only the table and the one `package` row in this run.
- Reminders, deadlines, admin routes, roles and the Today tile come in a later run. Do not start them.
- casparser 1.5.1 is already out. Only 1.5.0 is entered as known, so the first real run reports 1.5.1. That is right.
- `crontab.leapswitch` and `job_catalog.py`: add only your two lines.

## Global Constraints

- Paths are from `backend/`. Line numbers are from commit `f5dac40b`; find the symbol by name first. Migration head `0103`; only task C1 adds one, `0104`.
- Tests never call a real website. Pages and files are saved fixtures or built in the test. No API (TestClient) or Postgres test runs in your sandbox: write them, list them under "For Claude to run".
- Every new error has a test with a good file beside it that raises nothing.
- Text from outside pages is data. It is stored and sent as plain text; `html_body` is not used in these emails.
- Emails go to `alert_recipients(db)` through `get_email_provider().send_email(to=..., subject=..., body=...)`. No new setting, no new flag, no new package.
- casparser stays at 1.3.0.
- New jobs return an exit code from `main() -> int` and call `emit_summary(...)`, like `scripts/jobs/refresh_fund_managers_monthly.py`. Each needs a line in `../deploy/leapswitch/crontab.leapswitch` and in `app/services/admin/job_catalog.py`; `tests/scripts/test_job_schedule_coverage.py` must stay green.

### Task C1: Table, pages and reading (fix 9, first half)

**Files:** Create `app/models/reg_items.py`, `alembic/versions/0104_reg_items.py`, `app/services/reg_watch/{__init__,sources,read,match,impact_map}.py`, `tests/services/reg_watch/` with `pages/` copied from the kit. Modify `app/services/source_watch/registry.py`.

**Attach:** Docs/orchestration/rr-reference/read_pages.py

**Interfaces:** Produces

```python
class RegItem(Base):  # reg_items
    id: int; source: str; address: str  # unique, 1000
    title: str; published: date | None; first_seen: datetime; baseline: bool; emailed_at: datetime | None
    words: list[str]; areas: list[str]; dates_found: list[dict]  # {"date": "2027-04-08", "quote": "..."}
    pdf_url: str | None; pages: int | None; document_text: str | None
    status: str  # new | not_relevant | noted | action | done, CHECK constraint
    deadline: date | None; decided_by: UUID | None (admin_users); decided_at: datetime | None; note: str | None
@dataclass(frozen=True)
class Page: key: str; label: str; url: str; rows: Callable[[str, str], list[Row]]; enabled: bool = True
class Row(NamedTuple): published: date | None; title: str; address: str
PAGES: tuple[Page, ...]                                             # sources.py
class PageUnreadable(Exception)                                    # .kind: "http" | "no_rows"
async def fetch_rows(client: httpx.AsyncClient, page: Page) -> list[Row]           # read.py
class Document(NamedTuple): pdf_url: str | None; pages: int | None; text: str | None
async def fetch_document(client: httpx.AsyncClient, row: Row) -> Document          # read.py, never raises
def find_dates(text: str) -> list[dict]                                            # read.py
def match_words(source: str, title: str) -> list[str]                              # match.py, [] = no match
class Area(NamedTuple): key: str; short: str; touches: str; paths: tuple[str, ...]; path_labels: tuple[str, ...]; needs: str; words: re.Pattern
AREAS: tuple[Area, ...]; def areas_for(title: str, text: str | None) -> list[Area] # impact_map.py
```

| key | label | url |
|---|---|---|
| `sebi_circulars` | SEBI circular | `https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&ssid=7&smid=0` |
| `sebi_master` | SEBI master circular | same with `sid=1&ssid=6` |
| `sebi_press` | SEBI press release | same with `sid=6&ssid=23` |
| `sebi_regulations` | SEBI regulation | same with `sid=1&ssid=3` |
| `rbi_notifications` | RBI notification | `https://www.rbi.org.in/Scripts/NotificationUser.aspx` |
| `incometax_news` | Income Tax news | `https://www.incometax.gov.in/iec/foportal/latest-news` |
| `amfi_updates` | AMFI update | `https://www.amfiindia.com/important-updates` |

- [ ] **Step 1: Failing tests** (first rows and counts as `read_pages.py` prints them)

```python
@pytest.mark.parametrize("key,count", [("sebi_circulars", 25), ("sebi_master", 25), ("sebi_press", 25), ("sebi_regulations", 5),
                                       ("rbi_notifications", 33), ("incometax_news", 10), ("amfi_updates", 11)])
def test_saved_page_gives_its_rows(key, count): assert len(rows) == count and all(r.title and r.address.startswith("https://") for r in rows)
def test_page_without_rows_is_unreadable(): ...                    # raises PageUnreadable, kind "no_rows"
def test_replay_of_200_circulars(): assert (matched("2026"), matched("2025")) == (42, 36)
def test_regulations_always_match(): assert match_words("sebi_regulations", ANY_TITLE)
def test_income_tax_words(): assert match_words("incometax_news", "... capital gains ...") and not match_words("incometax_news", "... aircraft leasing ...")
def test_advertisement_code_date(): assert find_dates("...shall come into force with effect from April 08, 2027. ...")[0]["date"] == "2027-04-08"
def test_rbi_text_comes_from_the_notice_page(): assert doc.text and "rbidocs.rbi.org.in" not in requested_hosts
def test_scanned_or_broken_or_huge_pdf_gives_no_text(): assert doc.pdf_url and doc.text is None     # [RF]
def test_only_the_four_regulator_hosts_are_opened(): assert requested == []                         # a row that links to another host
def test_every_path_in_the_impact_map_exists(): assert missing == []
def test_every_area_is_reachable_by_a_word(): ...
```
- [ ] **Step 2: Reading.** Patterns from the attached file. `address` is the absolute link without fragment. Hosts allowed for pages, documents and redirects: `sebi.gov.in`, `rbi.org.in`, `incometax.gov.in`, `amfiindia.com` and their subdomains; https only. User agent: the one `source_watch/check.py` uses. Timeout 30 s, one page after the other. Document: the link itself when it ends in `.pdf`; on a SEBI page the address after `file=`; for RBI the text of `<div id="NotificationUser">` on the notice page itself, with `pdf_url` the notice's `rbidocs.rbi.org.in` link and `pages` null (checked 26 Dec: that PDF host asks programs for a browser check; we never open it and never work around it). At most 15 MB and 200,000 letters; spaces joined to one.
- [ ] **Step 3: Dates.** A date (`8 April 2027`, `April 08, 2027`, `1st April, 2027`) counts when one of `effect, effective, applicable, into force, on or before, not later than, by, within` stands at most 60 letters before it in the same sentence. `quote` is that sentence, at most 160 letters with `…` where cut. One entry per date, at most 8, in the order of the text.
- [ ] **Step 4: Words.** `WORDS` and `NOT_WORDS` from the attached file for SEBI, RBI and AMFI pages; `match_words` returns the distinct matched texts in lower case, widened to the whole word (`advertis` gives `advertisement`). Income Tax uses its own list: `capital gain, mutual fund, securities transaction, section 112A, cost inflation, surcharge, stamp duty, Finance Act, gold bond`. `sebi_regulations` returns the name in brackets.
- [ ] **Step 5: Impact map.** The twelve rows of the spec's section 8, in that order: `touches`, `paths` (full, from the repository root; for "52 and 55 houses" the two reader folders), `path_labels` (as printed there), `needs` (as printed there). `short` is the text for the table column. Pinned by the approved screens: privacy and disclaimers area: `short="Disclaimers, returns, scores"`, `touches="Disclaimers, how we show returns and scores"`, `path_labels=("services/legal/", "content versions", "text files")`, `needs="A lawyer first, then text changes"`; exchange data: `short="Stock prices"`; categories and expense ratios together on one item read `Categories, expense ratios`. Words come from the title and the first 3,000 letters of the text; at most three areas per item.
- [ ] **Step 6: Migration 0104.** The table, a unique index on `address`, an index on `(status, published)`. Also inserts one row `source="package"`, `address="pypi:casparser==1.5.0"`, `baseline=True`, `status="noted"`, `note="Tested on 26 Dec 2026: stay on 1.3.0"`. Downgrade drops the table. Task C3 later adds its reminder rows to this same file. Test for Claude: up, down, up on Postgres.
- [ ] **Step 7:** Add the seven addresses to the source registry (`used_by` the new job). Run. Commit `RR-9: table, seven pages, words, dates and impact map`.

### Task C2: The poll and its emails (fix 9, second half)

**Files:** Create `app/services/reg_watch/{poll,mail}.py`, `scripts/jobs/reg_watch_poll.py`, tests beside C1's and `tests/scripts/test_reg_watch_poll.py`. Modify crontab, catalogue.

**Interfaces:** Consumes C1. Produces

```python
class PollResult(NamedTuple): pages_ok: int; pages_total: int; new: int; emailed: int
async def poll(db: Session, client: httpx.AsyncClient, now: datetime) -> PollResult   # poll.py
async def check_package(db: Session, client: httpx.AsyncClient) -> None               # poll.py
def new_item_mail(item: RegItem) -> tuple[str, str]                                   # mail.py: subject, body
def many_items_mail(label: str, items: list[RegItem]) -> tuple[str, str]
def friday_mail(items: list[RegItem]) -> tuple[str, str]
def send_waiting(db: Session, now: datetime) -> int; def send_friday(db: Session, now: datetime) -> int
```

- [ ] **Step 1: Failing tests**

```python
def test_first_run_saves_everything_and_sends_nothing(db_session): assert sent == [] and all(i.baseline for i in items)
def test_new_match_is_sent_once(db_session): assert len(sent) == 1                       # two polls
def test_new_title_without_a_match_is_saved_only(db_session): assert sent == []
def test_mail_failure_is_sent_on_the_next_run_and_not_twice(db_session): ...            # [RF] 3 items, 2nd send fails
def test_page_whose_links_all_changed_sends_one_mail(db_session): assert len(sent) == 1  # [RF] more than 5 from one page
def test_page_with_rows_but_none_known_is_reported(db_session): assert degraded == [("rule-radar", "no_known_rows", "sebi_circulars")]
def test_one_unreadable_page_does_not_stop_the_others(db_session): assert result.pages_ok == 6
def test_all_pages_unreadable_exits_1(): assert main([]) == 1
def test_title_with_markup_or_instructions_is_plain_text(db_session): assert "<script>" in body and html_body is None
def test_unreadable_document_is_said_in_the_mail(db_session): assert "The text of the document could not be read." in body  # [RF]
def test_friday_lists_unmatched_circulars_once(db_session): ...
def test_friday_without_titles_sends_nothing(db_session): ...
def test_new_casparser_is_reported_once_and_prereleases_never(db_session): ...
```
- [ ] **Step 2: The poll.** Per page: fetch, compare addresses, save new rows. A page with no saved row at all: `baseline=True` for its rows. Documents are opened only for matched rows that are not baseline, and for matched baseline rows published in the last 90 days, so the screen has their text. `record_degraded("rule-radar", kind, page.key)` for `http`, `no_rows`, `no_known_rows`. Commit per page.
- [ ] **Step 3: Sending.** Waiting = matched, not baseline, `emailed_at` null, status `new`. Send, then set `emailed_at` and commit, item by item; a failure ends sending and the job exits 1. More than 5 waiting from one page: one mail. Friday: not matched, not baseline, `emailed_at` null, source `sebi_circulars` or `sebi_master`; one mail, then `emailed_at` for all of them.
- [ ] **Step 4: Texts** (blank line between blocks; a block without content is left out)

```text
Subject: Rule radar: SEBI, Common Advertisement Code for Specified SEBI Regulated Entities
Published 18 Dec 2026 · SEBI circular
Open the PDF: <pdf_url, else page address>

Dates in the text
8 Apr 2027: “…shall come into force with effect from April 08, 2027.”

Touches in our app
Disclaimers, how we show returns and scores. Usually needs: a lawyer first, then text changes.

Matched word
advertisement

Decide in Admin, Rule radar.
```
Subject source: SEBI, RBI, Income Tax or AMFI; subject at most 200 letters. "Matched words" when more than one. Many: `Rule radar: 14 new titles from SEBI circulars`, one line per title with its link, then `The page may have been rebuilt. Decide in Admin, Rule radar.` Friday: `Rule radar: 2 SEBI titles this week that did not match`, `Nothing to do if they do not concern us.`, then `<title>: <link>` per line; one title: `1 SEBI title`. Package: `Rule radar: a newer statement reader is out, casparser 1.6.0`, body `We stay on 1.3.0 until section 5 of the Rule Radar plan is done. A version change alone can lose units.`
- [ ] **Step 5: Job.** `main(argv: list[str]) -> int`: default poll, then `send_waiting`, and `check_package` (`https://pypi.org/pypi/casparser/json`, `info.version`) on the first run of the day; `--weekly` only `send_friday`. `emit_summary(pages_ok=, pages_total=, new=, emailed=)`. Exit 1 when no page could be read or a mail failed. Crontab `5 7-23/2 * * * $RUN reg-watch-poll scripts/jobs/reg_watch_poll.py` and `30 17 * * 5 $RUN reg-watch-weekly scripts/jobs/reg_watch_poll.py --weekly`; `run_now` true for the first.
- [ ] **Step 6:** Run. Commit `RR-9: the watcher reads every two hours and emails matches once`.

## Attached: Docs/orchestration/rr-reference/read_pages.py

````python
"""Reference for Codex (task C1): the patterns that read the seven pages, proven on the pages saved on 23 Dec 2026.

Shows the patterns and the word list; it is not the build. Run: python Docs/orchestration/rr-reference/read_pages.py
"""
import html, json, re, sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

HERE = Path(__file__).parent
text = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
day = lambda s, f: datetime.strptime(s, f).date()


FOLLOWED = re.compile(r"\((?:mutual funds|investment advisers|research analysts|registrars to an issue[^)]*)\)|KYC \(Know Your Client\) Registration", re.I)


def sebi(page, base):  # circulars, master circulars, press releases: one pattern
    found = re.findall(r"<tr[^>]*>\s*<td[^>]*>\s*([A-Z][a-z]{2} \d{1,2}, \d{4}).*?<a[^>]*href=[\"']?([^\"' >]+)[^>]*>(.*?)</a>", page, re.S)
    return [(day(d, "%b %d, %Y"), text(t), urljoin(base, u)) for d, u, t in found]


def regulations(page, base):  # no date column: the date is the "[Last amended on ...]" in the title; a new amendment is a new link
    rows = []
    for u, t in re.findall(r"<tr>\s*<td>\d{4}</td>\s*<td><a href=\"([^\"]+)\"[^>]*>(.*?)</a>", page, re.S):
        title = text(t)
        if FOLLOWED.search(title):
            on = re.search(r"last amended on ([A-Z][a-z]+ \d{1,2}, \d{4})", title, re.I)
            rows.append((day(on[1], "%B %d, %Y") if on else None, title, urljoin(base, u)))
    return rows


def rbi(page, base):  # the date is a heading row; the notices under it follow
    rows, on = [], None
    for d, u, t in re.findall(r"class=\"tableheader\"[^>]*>\s*<b>([A-Z][a-z]{2} \d{1,2}, \d{4})</b>|<a class='link2' href=(NotificationUser\.aspx\?Id=\d+)[^>]*>(.*?)</a>", page, re.S):
        if d:
            on = day(d, "%b %d, %Y")
        else:
            rows.append((on, text(t), urljoin(base, u)))
    return rows


def income_tax(page, base):  # the whole sentence is the title; "Click here" and the ### at the end of the link go
    rows = []
    for d, body in re.findall(r"class=\"up-date\">\s*(\d{1,2}-[A-Z][a-z]{2}-\d{4}).*?(<p>.*?</p>)", page, re.S):
        link = re.search(r"href=\"([^\"]+)\"", body)
        title = re.sub(r"\s*Click here\.?\s*$", "", text(body))
        rows.append((day(d, "%d-%b-%Y"), title, urljoin(base, link[1].rstrip("#")) if link else base))
    return rows


def amfi(page, base):  # the list is JSON text inside a script, with escaped quotes
    page = page.replace('\\\\\\"', "'").replace('\\"', '"')
    found = re.findall(r'"title":"([^"]+)","URL":"([^"]+\.pdf)".{0,80}?"createdAt":"(\d{4}-\d\d-\d\d)', page)
    return [(day(d, "%Y-%m-%d"), text(t), urljoin(base, u)) for t, u, d in found]


WORDS = re.compile(r"mutual fund|\bAMC|asset management|scheme|nominat|nominee|KYC|know your client|systematic|SIP|SWP|folio|registrar|RTA|investment advis|research analyst|advertis|stamp|risk-o-meter|net settlement|registered name|price data|past risk|PaRRVA|transmission|ease of doing invest|investor|gold|specialized investment|digital accessib|persons with disabilities", re.I)
NOT_WORDS = re.compile(r"\bREIT|InvIT|real estate investment trust|infrastructure investment trust|alternative investment fund|\bAIF|\bFPI|foreign portfolio|commodity|stock broker|clearing corp|depositor(?:y|ies) part|portfolio manager", re.I)
matches = lambda title: bool(WORDS.search(title)) and not NOT_WORDS.search(title)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    S = "https://www.sebi.gov.in/"
    for name, read, base in (("sebi_circulars", sebi, S), ("sebi_master", sebi, S), ("sebi_press", sebi, S), ("sebi_regulations", regulations, S),
                             ("rbi_notifications", rbi, "https://www.rbi.org.in/Scripts/"), ("incometax_news", income_tax, "https://www.incometax.gov.in/"),
                             ("amfi_updates", amfi, "https://www.amfiindia.com/")):
        rows = read((HERE / "pages" / f"{name}.html").read_text(encoding="utf8"), base)
        print(f"{name}: rows={len(rows)} unique={len({r[2] for r in rows})} matched={sum(matches(r[1]) for r in rows)} first={rows[0] if rows else None}")
    circulars = json.loads((HERE.parent / "rule-radar-evidence" / "sebi-circulars-2025-03-to-2026-12.json").read_text(encoding="utf8"))
    for year in ("2026", "2025"):
        mine = [c for c in circulars if c[0].endswith(year)]
        print(year, len(mine), "matched", sum(matches(c[1]) for c in mine))
````
