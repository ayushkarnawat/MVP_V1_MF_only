"""Front-end timings in turns: python lab_pairs.py login split|logos|webp|all   /  explore 1|4  /  gold"""
import asyncio, json, os, sys, time, re
sys.path.insert(0, os.path.expanduser("~/lt-harness/be/scripts")); from measure_pages import faster
from playwright.async_api import async_playwright
import cap2
H = os.path.expanduser("~/lt-harness/"); ORIGIN = "https://127.0.0.1:"; PORT = {"now": 55501, "split": 55502, "logos": 55503, "webp": 55504, "all": 55505, "lt9": 55508, "lt11": 55509}
cap2.SRC = H + "base/frontend/src/"; N = int(os.environ.get("N", 10))
async def page(b, token=True, cpu=1, mbit=0, theme="light"):
    c = await b.new_context(viewport={"width": 1440, "height": 900}, color_scheme=theme, ignore_https_errors=True)
    await c.add_init_script(("localStorage.setItem('unifolio_session_token','harness-token');" if token else "") + f"localStorage.setItem('unifolio_theme','{theme}')")
    async def ext(r): await (r.continue_() if "127.0.0.1" in r.request.url or r.request.url.startswith("data:") else r.abort())
    await c.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), ext)
    pg = await c.new_page(); s = await c.new_cdp_session(pg); await s.send("Network.enable")
    if cpu > 1: await s.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
    if mbit: await s.send("Network.emulateNetworkConditions", {"offline": False, "latency": 40, "downloadThroughput": mbit * 1e6 / 8, "uploadThroughput": 5e6 / 8})
    return c, pg, s
BTN = "new MutationObserver(()=>{if(!window.__btn&&document.querySelector('button'))window.__btn=performance.now()}).observe(document,{subtree:true,childList:true})"
async def login(b, v):
    for _ in range(4):  # the slowed-down browser sometimes hangs before the page starts; such a visit is taken again
        n = len(b.contexts)
        try: return await login1(b, v)
        except Exception as e:
            if "Timeout" not in str(e): raise
            print("   visit taken again", v)
            for c in b.contexts[n:]: await c.close()
async def login1(b, v):
    c, pg, s = await page(b, token=False, mbit=10, theme=os.environ.get("THEME", "light")); await c.add_init_script(BTN); B = [0]; s.on("Network.loadingFinished", lambda e: B.__setitem__(0, B[0] + e["encodedDataLength"]))
    t = time.perf_counter(); await pg.goto(f"{ORIGIN}{PORT[v]}/login", wait_until="networkidle", timeout=8000)
    usable = await pg.evaluate("window.__btn") / 1000; done = await pg.evaluate("Math.max(...performance.getEntriesByType('resource').map(r=>r.responseEnd))") / 1000; await c.close(); return usable, done, B[0] // 1024
WATCH = "window.__last=0;let __t='';new MutationObserver(()=>{const e=document.querySelector('%s');const x=e?e.innerText:'';if(x!==__t){__t=x;window.__last=performance.now()}}).observe(document,{subtree:true,childList:true,characterData:true})"
async def explore(b, v, cpu, keep=None):
    c, pg, s = await page(b, cpu=cpu); await c.add_init_script(WATCH % "#ex-fund-panel-overview"); R = []; J = {k: cap2.fx(f"features/explore/fixtures/{f}.json") for k, f in cap2.EXM.items() if os.path.exists(cap2.SRC + f"features/explore/fixtures/{f}.json")}; held = cap2.fx("features/explore/fixtures/summary_held.json")
    async def m(r):
        u = r.request.url.split("?")[0]; k = u.rstrip("/").split("/")[-1]
        if r.request.method == "OPTIONS": return await cap2.through(r)
        if "/explore/" in u or "/fund-page/" in u:
            R.append(k); await asyncio.sleep(.15); j = held if "/fund-page/" in u and k == "summary" else J.get(k)
            return await (r.fulfill(status=200, headers=cap2.CORS, json=j) if j is not None else r.fulfill(status=404, headers=cap2.CORS, json={"detail": "x"}))
        await cap2.through(r)
    await c.route("http://127.0.0.1:55491/**", m)
    await pg.goto(f"{ORIGIN}{PORT[v]}/explore/funds/33333333-1111-4111-8111-111111111111"); await pg.wait_for_selector("#ex-fund-panel-overview"); await pg.wait_for_timeout(2500 * (1 if cpu == 1 else 2))
    last = await pg.evaluate("window.__last") / 1000; n = len(R); txt = await pg.locator("#ex-fund-panel-overview").inner_text(); await c.close(); return last, n, txt
async def fund(b, v, cpu):
    """a page with real answers from the lab server: the held fund, or URL and BOX; done = no text has changed for 2 seconds"""
    box = os.environ.get("BOX", "#ex-fund-panel-overview"); url = os.environ.get("URL") or "/explore/funds/" + os.environ["FUND"]
    for _ in range(4):
        c, pg, s = await page(b, cpu=cpu, mbit=int(os.environ.get("MBIT", 0))); await c.add_init_script(WATCH % box); R = []; pg.on("request", lambda r: R.append(r.url) if "55491" in r.url and r.method == "GET" else None)
        try:
            await pg.goto(f"{ORIGIN}{PORT[v]}{url}", wait_until="commit", timeout=3000)
            await pg.wait_for_function(f"window.__last>0&&performance.now()-window.__last>2000&&(document.querySelector('{box}')?.innerText||'').length>300", timeout=8000, polling=100)
            last = await pg.evaluate("window.__last") / 1000; txt = await pg.locator(box).inner_text(); return last, len(R), txt
        except Exception as e:
            if "Timeout" not in str(e): raise
            print("   visit taken again", v)
        finally: await c.close()
async def gold(b, v):
    c, pg, s = await page(b); N = []
    async def m(r):
        u = r.request.url; j = None
        if r.request.method == "OPTIONS": return await cap2.through(r)
        if u.endswith("/auth/me"):
            x = await r.fetch(); j = await x.json(); j["flags"] = dict(j.get("flags") or {}, gold=True, real_estate=True); return await r.fulfill(status=200, headers=cap2.CORS, json=j)
        if "/assets/consent" in u: j = {"accepted": True, "version": "1", "text": "x", "accepted_at": "2026-12-01T00:00:00Z"}; N.append(1)
        elif "/gold/dashboard" in u: j = cap2.fx("features/gold/fixtures/gold_dashboard_family.json")
        elif "/gold/benchmark" in u: j = cap2.fx("features/gold/fixtures/gold_benchmark.json")
        elif "/gold/" in u or "/metals/" in u or "/real-estate" in u: return await r.fulfill(status=200, headers=cap2.CORS, json=[])
        if j is None: return await cap2.through(r)
        await asyncio.sleep(.1); await r.fulfill(status=200, headers=cap2.CORS, json=j)
    await c.route("http://127.0.0.1:55491/**", m); go = "(u)=>{history.pushState({},'',u);dispatchEvent(new PopStateEvent('popstate'))}"
    await pg.goto(f"{ORIGIN}{PORT[v]}/portfolio/gold"); await pg.wait_for_function("/₹/.test(document.querySelector('main')?.innerText||'')", timeout=20000); first = await pg.inner_text("main")
    await pg.evaluate(go, "/explore"); await pg.wait_for_function("!/₹/.test(document.querySelector('main')?.innerText||'')||location.pathname=='/explore'"); await pg.wait_for_timeout(1200)
    t = time.perf_counter(); await pg.evaluate(go, "/portfolio/gold"); await pg.wait_for_function("location.pathname=='/portfolio/gold'&&/₹/.test(document.querySelector('main')?.innerText||'')", polling=20, timeout=20000); d = time.perf_counter() - t
    await c.close(); return d, len(N), first
async def main():
    what, arg = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""; mid = lambda x: (sorted(x)[(len(x) - 1) // 2] + sorted(x)[len(x) // 2]) / 2
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--ignore-certificate-errors", "--host-resolver-rules=MAP fonts.googleapis.com 127.0.0.1:9"]); new = os.environ.get("NEW") or (arg if what == "login" else {"explore": "lt9", "fund": "lt9", "gold": "lt11"}[what]); f = {"login": lambda v: login(b, v), "explore": lambda v: explore(b, v, int(arg or 1)), "fund": lambda v: fund(b, v, int(arg or 1)), "gold": lambda v: gold(b, v)}[what]
        A, B = [], []
        await f("now"); await f(new)
        for i in range(N): A.append(await f("now")); B.append(await f(new))
        for k in range(2 if what == "login" else 1): print(what, arg, ["usable" if what == "login" else "complete", "all loaded"][k], f"{mid([x[k] for x in A]):.2f} s -> {mid([x[k] for x in B]):.2f} s faster {faster([x[k] for x in A], [x[k] for x in B])} wins {sum(y[k] < x[k] for x, y in zip(A, B))}/{N}")
        print("   ", "KB" if what == "login" else "requests", A[-1][2 if what == "login" else 1], "->", B[-1][2 if what == "login" else 1], *([] if what == "login" else ["same text", A[-1][2] == B[-1][2]]))
        await b.close()
if __name__ == "__main__": asyncio.run(main())
