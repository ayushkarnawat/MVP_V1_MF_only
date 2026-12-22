"""Can a browser on OUR SERVER open each fund house's page and get one November file?

Some fund houses refuse the plain requests our jobs send, but accept a browser. This script
answers that for the address it runs from. It is read-only: no database, no settings, and
downloads are measured and thrown away.

It uses the Chromium already in the backend image (the one that prints PDF reports), under its
own unchanged name. Each site is visited once (Bandhan has two pages), after reading robots.txt.
It stops at a refusal or a human check and never retries.

Two owner decisions of 22 Dec 2026 are built in (decisions.md):
  * Mahindra Manulife: click "I AM NOT A US PERSON/RESIDENT OF CANADA".
  * Bandhan: open its public page like any visitor. The script never reads or sends the site's key.

Run inside the backend container, all houses or only the named ones:
  python - < server_browser_check.py
  python - Bandhan Mahindra < server_browser_check.py
"""
import asyncio
import os
import re
import sys
import urllib.parse
import urllib.robotparser

from playwright.async_api import async_playwright

WALL = re.compile(
    r"captcha|verify you are human|just a moment|access denied|request blocked|could not be satisfied", re.I
)
SMALLEST_FILE = 5000  # bytes; an error page is smaller than any real workbook or PDF


class Refused(Exception):
    pass


async def open_page(page, url):
    robots = await page.context.request.get(urllib.parse.urljoin(url, "/robots.txt"), timeout=15000)
    if robots.status == 200:
        text = await robots.text()
        if "<html" not in text.lower():
            rules = urllib.robotparser.RobotFileParser()
            rules.parse(text.splitlines())
            if not rules.can_fetch("*", url):
                raise Refused("robots.txt does not allow this page")
    answer = await page.goto(url, wait_until="domcontentloaded", timeout=30000)
    await page.wait_for_timeout(6000)
    body = await page.evaluate("document.body ? document.body.innerText : ''")
    wall = WALL.search(await page.title()) or (WALL.search(body) if len(body) < 3000 else None)
    if answer.status >= 400 or wall:
        raise Refused(f"status {answer.status} {wall.group(0) if wall else ''}".strip())
    return body


async def choose(page, label):
    """Pick an option in whichever dropdown offers it."""
    for i in range(await page.locator("select").count()):
        box = page.locator("select").nth(i)
        if label in [t.strip() for t in await box.locator("option").all_text_contents()]:
            await box.select_option(label=label, force=True)
            await page.wait_for_timeout(3500)
            return


async def click(target):
    """Click through the page's own handler: sticky headers cover some of these buttons."""
    await target.evaluate("e => (e.closest('button,a,[role=tab],li') || e).click()", timeout=8000)


async def download(page, target):
    async with page.expect_download(timeout=30000) as waiting:
        await click(target)
    got = await waiting.value
    size = os.path.getsize(await got.path())
    await got.delete()
    return "WORKS" if size > SMALLEST_FILE else "FILE REFUSED", f"{got.suggested_filename}, {size} bytes"


def page_only(url):
    async def run(page):
        return "PAGE OPENS", f"{len(await open_page(page, url))} characters of text"

    return run


def linked_file(url, choices, pattern):
    async def run(page):
        await open_page(page, url)
        for label in choices:
            await choose(page, label)
        links = await page.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.href)")
        files = sorted({x for x in links if re.search(pattern, urllib.parse.unquote(x), re.I)})
        if not files:
            return "PAGE OPENS", "no November file seen"
        got = await page.context.request.get(files[0], timeout=30000)
        size = len(await got.body())
        word = "WORKS" if got.status == 200 and size > SMALLEST_FILE else "FILE REFUSED"
        return word, f"{len(files)} files listed; first: status {got.status}, {size} bytes"

    return run


async def bandhan_debt(page):
    await open_page(page, "https://bandhanmutual.com/downloads/portfolio-summary/monthly")
    row = page.locator(
        "xpath=//*[contains(normalize-space(text()),'Portfolio as on 30-11-2026')]"
        "/ancestor::div[contains(@class,'border-b')][1]//*[name()='svg' or self::button or self::a]"
    )
    if not await row.count():
        return "PAGE OPENS", "no November file seen"
    async with page.expect_download(timeout=30000) as waiting:
        await row.last.click(timeout=8000)
    got = await waiting.value
    size = os.path.getsize(await got.path())
    await got.delete()
    return "WORKS" if size > SMALLEST_FILE else "FILE REFUSED", f"{got.suggested_filename}, {size} bytes"


async def bandhan_schemes(page):
    await open_page(page, "https://bandhanmutual.com/statutory-disclosures/scheme-portfolios")
    await click(page.get_by_role("button", name="Monthly and Half Yearly"))
    await page.wait_for_timeout(4000)
    names = await page.evaluate(
        "[...document.querySelectorAll('p,span,div,h3,h4')]"
        ".filter(e => !e.children.length && /^Bandhan .* 20\\d\\d$/.test(e.innerText.trim()))"
        ".map(e => e.innerText.trim())"
    )
    return "PAGE OPENS", "monthly tab lists: " + ("; ".join(names[:3]) or "nothing yet")


async def mahindra(page):
    await open_page(page, "https://www.mahindramanulife.com/downloads")
    await click(page.get_by_role("button", name="I AM NOT A US PERSON/RESIDENT OF CANADA"))
    await page.wait_for_timeout(2500)
    await click(page.get_by_text("Mandatory Disclosures", exact=True).first)
    await page.wait_for_timeout(2500)
    await click(page.locator("button[aria-controls='disclosures-portfolio-disclosure-panel']"))
    await page.wait_for_timeout(2500)
    await click(page.get_by_role("tab", name="Monthly Portfolio Disclosure"))
    await page.wait_for_timeout(2500)
    await choose(page, "2026")
    await choose(page, "November")
    files = page.locator("button[aria-label^='Download']")
    names = [await files.nth(i).get_attribute("aria-label") for i in range(await files.count())]
    wanted = [i for i, name in enumerate(names) if re.search(r"portfolio.*november.*2026", name, re.I)]
    if not wanted:
        return "PAGE OPENS", f"no November file seen; listed: {names[:3]}"
    return await download(page, files.nth(wanted[0]))


HOUSES = {
    "HDFC factsheets": linked_file(
        "https://www.hdfcfund.com/mutual-funds/factsheets", [], r"Factsheet.*November.*2026.*\.pdf"
    ),
    "JM holdings": linked_file(
        "https://www.jmfinancialmf.com/downloads/Portfolio-Disclosure",
        ["Monthly Portfolio of Schemes"],
        r"Nov.*2026.*\.xlsx",
    ),
    "JM factsheet": linked_file(
        "https://www.jmfinancialmf.com/downloads/Factsheet/Factsheet", [], r"Factsheet.*November.*2026.*\.pdf"
    ),
    "Angel One holdings": linked_file(
        "https://www.angelonemf.com/downloads", [], r"Monthly-Portfolio-November-2026.*\.xlsx"
    ),
    "Bajaj holdings": linked_file(
        "https://www.bajajamc.com/downloads?portfolio=",
        ["2026-27", "November"],
        r"Monthly-Portfolio.*Nov.*2026.*\.xls",
    ),
    "Bandhan debt holdings": bandhan_debt,
    "Bandhan scheme holdings": bandhan_schemes,
    "Mahindra holdings": mahindra,
    "Trust": page_only("https://www.trustmf.com/downloads/?activeTab=factsheets"),
    "ICICI": page_only("https://www.icicipruamc.com/media-center/downloads"),
    "Axis": page_only("https://www.axismf.com/downloads"),
    "HSBC holdings": page_only(
        "https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources/information-library"
    ),
}


async def check(browser, run):
    page = await (await browser.new_context(accept_downloads=True)).new_page()
    try:
        return await asyncio.wait_for(run(page), timeout=90)
    except Refused as reason:
        return "REFUSED", str(reason)
    except Exception as error:
        return "ERROR", f"{type(error).__name__}: {(str(error).splitlines() or [''])[0][:120]}"


async def main():
    only = [a.lower() for a in sys.argv[1:] if a != "-"]
    async with async_playwright() as playwright:
        # One site at a time, each in a fresh browser: some of these pages are heavy.
        for name, run in HOUSES.items():
            if only and not any(name.lower().startswith(a) for a in only):
                continue
            browser = await playwright.chromium.launch()
            try:
                print(" | ".join((name, *await check(browser, run))), flush=True)
            finally:
                try:
                    await browser.close()
                except Exception:
                    pass  # a crashed page must not stop the remaining houses


if __name__ == "__main__":
    asyncio.run(main())
