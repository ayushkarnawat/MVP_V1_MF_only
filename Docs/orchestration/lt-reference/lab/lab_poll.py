"""LT-10 with a fake clock: when does a rebuild of T seconds appear, how often is the server asked, does an endless one stop?"""
import asyncio, sys
from playwright.async_api import async_playwright
import lab_pairs as L
async def one(b, v, T):
    c, pg, s = await L.page(b); clock = [0]; N = [0]; served = [None]
    async def m(r):
        if "/analytics/" in r.request.url and r.request.method == "GET":
            N[0] += 1
            if clock[0] < T: return await r.fulfill(status=200, headers=L.cap2.CORS, json={"scope": "combined", "recomputing": True, "sections": {}})
            served[0] = clock[0] if served[0] is None else served[0]
        await L.cap2.through(r)
    await c.route("http://127.0.0.1:55491/**", m); await pg.clock.install()
    await pg.goto(f"{L.ORIGIN}{L.PORT[v]}/portfolio/mutual-funds/performance"); await pg.wait_for_timeout(1500)
    end = min(T + 40, 700); step = 1 if T < 200 else 5
    while clock[0] < end and served[0] is None:
        clock[0] += step; await pg.clock.run_for(step * 1000); await pg.wait_for_timeout(25)
    txt = await pg.inner_text("main"); await c.close(); return served[0], N[0], "Retry" in txt or "Try again" in txt
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--ignore-certificate-errors"])
        for T in (4, 8, 12, 25, 40, 60):
            r = await asyncio.gather(one(b, "now", T), one(b, "all", T)); print(f"rebuild takes {T} s: shown after {r[0][0]} s -> {r[1][0]} s, questions {r[0][1]} -> {r[1][1]}", flush=True)
        r = await asyncio.gather(one(b, "now", 9999), one(b, "all", 9999)); print(f"never finishes, after 700 s: questions {r[0][1]} -> {r[1][1]}, Retry shown {r[0][2]} -> {r[1][2]}"); await b.close()
asyncio.run(main())
