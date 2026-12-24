"""LT-3: the real 24-section family report from the lab servers. python lab_report.py <variant> [runs]; prints page ready, PDF time, pages, KB."""
import asyncio, base64, json, os, sys, time, urllib.request
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.expanduser("~/lt-harness/py")); PORT = {"fin": 55510, "f5": 55508, "now": 55501, "plogo": 55507, "all": 55505}
IDS = "overview-at-a-glance overview-value-over-time overview-sips overview-mutual-funds overview-amc-allocation overview-family-members overview-quick-insights performance-returns performance-portfolio-history performance-benchmark-comparison allocation-asset-class allocation-market-cap allocation-category-amc allocation-fund-manager holdings-top-by-fund holdings-all-stocks holdings-xray tax-and-gains-summary transactions-cash-flow transactions-ledger overlap-common-holdings overlap-heatmap overlap-top-pairs overlap-impact".split()
API = "http://127.0.0.1:55491"; TOK = os.environ.get("MEASURE_TOKEN", "harness-token")
def get(p): return json.loads(urllib.request.urlopen(urllib.request.Request(API + p, headers={"Authorization": "Bearer " + TOK})).read())
async def main():
    kind, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    M = [dict(id=m["id"], name=m.get("name") or m.get("display_name") or f"Invented {i}") for i, m in enumerate(get("/household-members"))]
    o = dict(scope="family", sectionIds=IDS, cover=True, dataDates=True, showFolios="full", jobId="lab", members=M, meta=dict(holderName=M[0]["name"], scopeName="Family", memberCount=len(M)))
    url = f"https://127.0.0.1:{PORT[kind]}/print/report#pass={TOK}&opts=" + base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--ignore-certificate-errors"])
        for _ in range(n):
            pg = await b.new_page(ignore_https_errors=True, viewport={"width": 680, "height": 1000}); bad = []; pg.on("response", lambda r: bad.append(f"{r.status} {r.url[21:80]}") if r.status >= 400 else None)
            t = time.perf_counter(); await pg.goto(url); await pg.wait_for_function("()=>document.documentElement.dataset.printReady||document.documentElement.dataset.printError", timeout=90000); ready = time.perf_counter() - t
            err = await pg.evaluate("document.documentElement.dataset.printError||''"); await pg.emulate_media(media="print")
            t = time.perf_counter(); d = await pg.pdf(format="A4", print_background=True, prefer_css_page_size=True); s = time.perf_counter() - t; f = f"/tmp/report_{kind}.pdf"; open(f, "wb").write(d)
            print(f"{kind} ready {ready:.1f} s, pdf {s:.1f} s, {d.count(b'/Type /Page') - d.count(b'/Type /Pages')} pages, {len(d) // 1024} KB", err, sorted(set(bad))[:4], flush=True); await pg.close()
        await b.close()
asyncio.run(main())
