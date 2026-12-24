"""Same words and numbers on every page: today's build on today's server (55490) against all fixes on both sides (55491)."""
import asyncio, re, sys
from playwright.async_api import async_playwright
import lab_pairs as L
T = "/portfolio/mutual-funds"; PAGES = ["/home", "/portfolio", T] + [f"{T}/{x}" for x in ("performance", "allocation", "holdings", "transactions", "overlap", "analytics", "history", "tax-and-gains", "holdings/x-ray", "journal")] + ["/explore", "/portfolio/gold"]
async def text(b, v, u, theme="light"):
    c, pg, s = await L.page(b, theme=theme)
    if v == "now":
        async def m(r):
            try: x = await r.fetch(url=r.request.url.replace("55491", "55490"), timeout=60000)
            except Exception: return
            await r.fulfill(response=x)
        await c.route("http://127.0.0.1:55491/**", m)
    busy = set(); pg.on("request", lambda r: busy.add(r)); pg.on("requestfinished", lambda r: busy.discard(r)); pg.on("requestfailed", lambda r: busy.discard(r))
    await pg.goto(f"{L.ORIGIN}{L.PORT[v]}{u}"); last = ""; still = 0
    for _ in range(160):
        await pg.wait_for_timeout(400); t = await pg.inner_text("body"); still = still + 1 if t == last else 0; last = t
        if still >= 8 and not busy and len(t) > 400: break
    end = pg.url; await c.close(); return re.sub(r"\b\d{1,2}:\d{2}( ?[ap]m)?\b", "TIME", last), end
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--ignore-certificate-errors"])
        for u in (sys.argv[1:] if sys.argv[1].startswith("/") else PAGES[int(sys.argv[1])::int(sys.argv[2])]):
            (x, ux), (y, uy) = await asyncio.gather(text(b, "now", u), text(b, "all", u))
            d = [(p, q) for p, q in zip(x.split("\n"), y.split("\n")) if p != q]; print(u, "->", ux.split(":", 2)[2][5:], len(x), "characters, same", x == y, d[:3] if d else "" if x == y else (len(x), len(y)), flush=True)
        await b.close()
asyncio.run(main())
