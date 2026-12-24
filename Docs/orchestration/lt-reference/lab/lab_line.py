"""LT-7 on a 10 Mbit line, in turns: compressed replies (A 55490 plain, B 55491 with switch 7), then files kept for a year (55501 no, 55506 yes)."""
import asyncio, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.expanduser("~/lt-harness/be/scripts")); from measure_pages import faster
from playwright.async_api import async_playwright
mid = lambda x: (sorted(x)[4] + sorted(x)[5]) / 2
NET = {"offline": False, "latency": int(os.environ.get("LAT", 40)), "downloadThroughput": 10e6 / 8, "uploadThroughput": 5e6 / 8}
ASK = """async([p,u])=>{const t=performance.now();const r=await fetch(`http://127.0.0.1:${p}${u}`,{headers:{Authorization:'Bearer harness-token'},cache:'no-store'});const x=await r.text();return [performance.now()-t,x.length,x]}"""
BTN = "new MutationObserver(()=>{if(!window.__btn&&document.querySelector('button'))window.__btn=performance.now()}).observe(document,{subtree:true,childList:true})"
async def slow(pg): s = await pg.context.new_cdp_session(pg); await s.send("Network.enable"); await s.send("Network.emulateNetworkConditions", NET)
async def compressed(b):
    c = await b.new_context(ignore_https_errors=True); pg = await c.new_page(); await pg.goto("https://127.0.0.1:55501/login"); await slow(pg)
    for u in ("/analytics/combined", "/household/aggregate/holdings"):
        for q in (55490, 55491): await pg.evaluate(ASK, [q, u])
        A, B, same = [], [], True
        for _ in range(10):
            a = await pg.evaluate(ASK, [55490, u]); c2 = await pg.evaluate(ASK, [55491, u]); A.append(a[0]); B.append(c2[0]); same &= a[1] == c2[1]
        print("compressed", u, a[1] // 1024, f"KB of text, {mid(A):.0f} ms -> {mid(B):.0f} ms faster {faster(A, B)} same length {same}")
FILES = {}
async def kept(b):
    # two visits with the browser closed in between, like coming back the next day
    async def visit(port):
        for _ in range(5):
            try: return await once(port)
            except Exception as e:
                if "Timeout" not in str(e): raise
                FILES["hung"] = FILES.get("hung", 0) + 1      # the throttled test browser sometimes hangs; that visit is taken again
    async def once(port):
        with tempfile.TemporaryDirectory() as d:
            for _ in range(2):
                c = await b.launch_persistent_context(d, args=ARGS, viewport={"width": 1440, "height": 900}); await c.add_init_script(BTN); pg = await c.new_page(); await slow(pg)
                await pg.goto(f"https://127.0.0.1:{port}/login", wait_until="networkidle", timeout=6000); t = await pg.evaluate("window.__btn") / 1000; k = await pg.evaluate("performance.getEntriesByType('resource').filter(r=>r.transferSize>0).length"); await pg.wait_for_timeout(300); await c.close()
        FILES[port] = k; return t
    A, B = [], []; await visit(55501); await visit(55506)
    for _ in range(10): A.append(await visit(55501)); B.append(await visit(55506))
    print(f"kept files, second visit: {mid(A):.2f} s -> {mid(B):.2f} s faster {faster(A, B)} wins {sum(y < x for x, y in zip(A, B))}/10, files asked for on the second visit {FILES[55501]} -> {FILES[55506]}, visits taken again {FILES.get('hung', 0)}")
async def main():
    async with async_playwright() as p:
        cert = os.path.expanduser("~/lt-harness/run/cert.pem"); spki = subprocess.run(f"openssl x509 -in {cert} -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64", shell=True, capture_output=True, text=True).stdout.strip()
        # a trusted certificate and no request interception: otherwise the browser keeps nothing
        global ARGS; ARGS = ["--disable-web-security", f"--ignore-certificate-errors-spki-list={spki}", "--host-resolver-rules=MAP fonts.googleapis.com 127.0.0.1:9"]
        if sys.argv[1] == "kept": await kept(p.chromium)
        else: b = await p.chromium.launch(args=ARGS); await compressed(b); await b.close()
asyncio.run(main())
