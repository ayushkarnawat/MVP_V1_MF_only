"""Rule Radar, step 0: do the seven regulator pages open from our server? Reads public pages only.

Self-contained so that it can be piped into the backend container. No database, no settings, nothing saved, nothing sent.
Prints one line per address and one RESULT line.
"""
import io
import re
import time

import httpx

AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
SEBI = "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid={}&ssid={}&smid=0"
DATED = r"<tr[^>]*>\s*<td[^>]*>\s*[A-Z][a-z]{2} \d{1,2}, \d{4}.*?<a[^>]*href=[\"']?([^\"' >]+)"
PAGES = [  # name, address, pattern of one row, fewest rows expected
    ("sebi_circulars", SEBI.format(1, 7), DATED, 10),
    ("sebi_master", SEBI.format(1, 6), DATED, 10),
    ("sebi_press", SEBI.format(6, 23), DATED, 10),
    ("sebi_regulations", SEBI.format(1, 3), r"<tr>\s*<td>\d{4}</td>\s*<td><a href=\"([^\"]+)\"", 10),
    ("rbi_notifications", "https://www.rbi.org.in/Scripts/NotificationUser.aspx", r"href=(NotificationUser\.aspx\?Id=\d+)", 5),
    ("incometax_news", "https://www.incometax.gov.in/iec/foportal/latest-news", r"class=\"up-date\">\s*(\d{1,2}-[A-Z][a-z]{2}-\d{4})", 5),
    ("amfi_updates", "https://www.amfiindia.com/important-updates", r"\\\"URL\\\":\\\"([^\"\\]+\.pdf)", 5),
]


def get(client, url):
    began = time.monotonic()
    try:
        reply = client.get(url)
        return reply, f"status={reply.status_code} bytes={len(reply.content)} seconds={time.monotonic() - began:.1f} final={reply.url.host}"
    except Exception as error:
        return None, f"error={type(error).__name__} seconds={time.monotonic() - began:.1f}"


def main():
    opened, first_circular, rbi_notice = 0, None, None
    headers = {"User-Agent": AGENT, "Accept": "text/html,application/json,*/*", "Accept-Language": "en-US,en;q=0.9"}
    with httpx.Client(timeout=30, follow_redirects=True, headers=headers) as client:
        for name, url, pattern, least in PAGES:
            reply, line = get(client, url)
            rows = re.findall(pattern, reply.text, re.S) if reply is not None else []
            good = reply is not None and reply.status_code == 200 and len(rows) >= least
            opened += good
            print(f"{'OK  ' if good else 'FAIL'} {name}: {line} rows={len(rows)}", flush=True)
            if name == "sebi_circulars" and rows:
                first_circular = str(httpx.URL(url).join(rows[0]))
            if name == "rbi_notifications" and rows:
                rbi_notice = str(httpx.URL(url).join(rows[0]))
            time.sleep(1)
        documents = 0
        sebi_pdf = None
        if first_circular:
            reply, line = get(client, first_circular)
            found = re.search(r"file=(https://[^\"' ]+\.pdf)", reply.text) if reply is not None else None
            sebi_pdf = found[1] if found else None
            print(f"{'OK  ' if sebi_pdf else 'FAIL'} sebi_circular_page: {line}", flush=True)
        for name, url in (("sebi_pdf", sebi_pdf), ("rbi_notice_page", rbi_notice)):
            if not url:
                print(f"FAIL {name}: no address found")
                continue
            reply, line = get(client, url)
            letters = 0
            if reply is not None and reply.content[:5] == b"%PDF-":
                from pypdf import PdfReader
                letters = sum(len(page.extract_text() or "") for page in PdfReader(io.BytesIO(reply.content)).pages)
            elif reply is not None and name == "rbi_notice_page":  # RBI's PDF host asks for a browser check; the notice page has the text
                body = re.search(r"<div id=\"NotificationUser\".*", reply.text, re.S)
                letters = len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body[0]))) if body else 0
            documents += letters > 200
            print(f"{'OK  ' if letters > 200 else 'FAIL'} {name}: {line} letters={letters}", flush=True)
        reply, line = get(client, "https://pypi.org/pypi/casparser/json")
        package = reply is not None and reply.status_code == 200 and reply.json()["info"]["version"]
        print(f"{'OK  ' if package else 'FAIL'} package_list: {line} newest={package or 'unknown'}")
    print(f"RESULT pages={opened}/7 documents={documents}/2 package_list={'yes' if package else 'no'}")


main()
