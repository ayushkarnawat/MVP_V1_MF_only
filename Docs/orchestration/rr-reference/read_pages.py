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


WORDS = re.compile(r"mutual fund|\bAMC|asset management|scheme|nominat|nominee|KYC|know your client|systematic|\bSIP|\bSWP|folio|registrar|\bRTA|investment advis|research analyst|advertis|stamp|risk-o-meter|net settlement|registered name|price data|past risk|PaRRVA|transmission|ease of doing invest|investor|gold|specialized investment|digital accessib|persons with disabilities", re.I)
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
