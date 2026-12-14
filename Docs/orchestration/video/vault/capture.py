"""Captures the real CAMS and KFintech request forms step by step (nothing is submitted).

Run: python capture.py <dir>. Invented values only; Submit is never pressed.
"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
CAMS = "https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement"
KFIN = "https://mfs.kfintech.com/investor/General/AccountStatement"

def run(page, key, url, width):
    meta = {"states": [], "width": width}
    def shot(name, sel=None):
        box = None
        if sel is not None:
            b = page.locator(sel).first.bounding_box()
            if b:
                box = [b["x"], b["y"], b["width"], b["height"]]
        page.screenshot(path=out / f"{key}_{name}.jpg", type="jpeg", quality=88, full_page=False)
        meta["states"].append({"name": name, "box": box})
        print(key, name, [round(v) for v in box] if box else "")
    page.goto(url, timeout=60000); page.wait_for_timeout(8000)
    return meta, shot

def typed(page, sel, text, shot, name):
    page.locator(sel).first.click(); page.evaluate("window.scrollTo(0,0)")
    for i, part in enumerate((text[: len(text) // 3], text[len(text) // 3 : 2 * len(text) // 3], text[2 * len(text) // 3 :])):
        page.keyboard.type(part); page.wait_for_timeout(200); shot(f"{name}{i}", sel)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 1200}, device_scale_factor=2)
    page = ctx.new_page()

    meta, shot = run(page, "cams", CAMS, 1440)
    shot("open", "mat-dialog-container")
    for label in ("close", "×"):
        try:
            page.locator("mat-dialog-container").get_by_text(label, exact=True).first.click(timeout=2000)
        except Exception:
            pass
    page.keyboard.press("Escape"); page.wait_for_timeout(1500)
    sel = lambda n: f"input[formcontrolname='{n}'], input[name='{n}'], input#{n}"
    shot("form", "mat-select:visible")
    page.locator("mat-select:visible").first.click(); page.wait_for_timeout(1200)
    shot("fundlist", "mat-option >> nth=1")
    page.locator("mat-option").nth(1).click(); page.wait_for_timeout(900); shot("fund", "mat-select:visible")
    inputs = page.locator("input[type=text]:visible, input[type=password]:visible")
    typed(page, "input[type=text]:visible >> nth=0", "12345678", shot, "folio")
    typed(page, "input[type=text]:visible >> nth=1", "name@example.com", shot, "email")
    radio = page.locator("mat-radio-button:visible", has_text="Since inception").first
    radio.locator("input").dispatch_event("click"); page.wait_for_timeout(900)
    if "mat-radio-checked" not in (radio.get_attribute("class") or ""):
        raise SystemExit("Since inception was not selected")
    shot("period", "mat-radio-button:has-text('Since inception')")
    page.locator("mat-radio-button:has-text('PDF')").first.click(); page.wait_for_timeout(600)
    shot("pdf", "mat-radio-button:has-text('PDF')")
    typed(page, "input[type=password]:visible >> nth=0", "Example@2026", shot, "password")
    typed(page, "input[type=password]:visible >> nth=1", "Example@2026", shot, "confirm")
    page.locator("button:has-text('Submit')").first.hover(); page.wait_for_timeout(500)
    shot("submit", "button:has-text('Submit')")
    (out / "cams.json").write_text(json.dumps(meta))

    meta, shot = run(page, "kfin", KFIN, 1440)
    shot("form", "text='Folio' >> nth=0")
    page.get_by_text("Folio", exact=True).first.click(); page.wait_for_timeout(2500)
    shot("folio_mode", "text='Folio' >> nth=0")
    page.get_by_text("PDF", exact=True).first.click(); page.wait_for_timeout(700)
    shot("pdf", "text='PDF' >> nth=0")
    for field, value, name in (("#Fromdate", "01/04/2016", "from"), ("#Todate", "02/12/2026", "to")):
        page.locator(field).fill(value); page.keyboard.press("Escape"); page.locator("body").click(position={"x": 5, "y": 5})
        page.wait_for_timeout(400); shot(name, field)
    page.locator("#ddlFund").select_option(index=3); page.wait_for_timeout(900); shot("fund", "#ddlFund")
    typed(page, "#txtFolio", "12345678", shot, "folio")
    typed(page, "#txtPassword", "Example@2026", shot, "password")
    typed(page, "#rpsd", "Example@2026", shot, "confirm")
    shot("captcha", "#CaptchaInput")
    page.locator("#btnsubmit, input#btnsubmit").first.hover(); page.wait_for_timeout(500)
    shot("submit", "#btnsubmit")
    (out / "kfin.json").write_text(json.dumps(meta))
    browser.close()
